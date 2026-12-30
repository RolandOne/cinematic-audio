"""Decode a thumbnail per frame and preserve actual presentation timestamps."""

import json
import subprocess

import numpy as np


def analyze(path):
    path = str(path.resolve())
    data = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "frame=best_effort_timestamp_time,duration_time:stream=avg_frame_rate",
                "-of",
                "json",
                path,
            ]
        )
    )
    frames = data["frames"]
    fps = data["streams"][0]["avg_frame_rate"]
    start = float(frames[0]["best_effort_timestamp_time"])
    times = [round(float(f["best_effort_timestamp_time"]) - start, 6) for f in frames]
    a, b = map(int, fps.split("/"))
    duration = times[-1] + float(frames[-1].get("duration_time") or b / a)
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-i",
        path,
        "-map",
        "0:v:0",
        "-vf",
        "scale=96:54,format=rgb24",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-",
    ]
    diff = [0.0]
    light = []
    previous = None
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        while raw := proc.stdout.read(96 * 54 * 3):
            frame = np.frombuffer(raw, "u1").astype("f") / 255
            light.append(float(frame.mean()))
            if previous is not None:
                diff.append(float(abs(frame - previous).mean()))
            previous = frame
        if proc.wait() or len(times) != len(light):
            raise ValueError("Frame timestamps and pixels disagree")
    delta = np.array(diff)
    window = max(1, round(0.32 * a / b))
    candidates = []
    for i, t in enumerate(times):
        if not i:
            continue
        rise = light[i] - light[max(0, i - window)]
        baseline = np.median(delta[max(0, i - window) : i])
        if delta[i] > 0.18 and delta[i] > baseline * 2.4:
            kind = "cut"
        elif rise > 0.19:
            kind = "reveal"
        elif delta[i] > max(0.045, baseline * 3):
            kind = "impact"
        else:
            continue
        candidates.append(
            dict(
                frame=i,
                at=t,
                kind=kind,
                strength=round(float(rise if kind == "reveal" else delta[i]), 4),
            )
        )
    chosen = []
    for row in sorted(
        candidates, key=lambda r: (r["kind"] == "cut", r["strength"]), reverse=True
    ):
        if all(abs(r["at"] - row["at"]) >= 0.36 for r in chosen):
            chosen.append(row)
    return dict(
        seconds=duration,
        fps=fps,
        frames=len(times),
        points=sorted(chosen, key=lambda r: r["at"]),
    )
