"""Expand named recipes into editable, independent layers."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def library():
    return json.loads((ROOT / "references/library.json").read_text())


def score(sheet, style, take=0):
    lib = library()
    profile = lib["styles"][style]
    duration = sheet["seconds"]
    points = sheet["points"]
    tracks = [
        dict(name="Atmosphere", send=0.3, duck=["Body", 3]),
        dict(name="Body", send=0.14, drive=0.55),
        dict(name="Detail", hp=180, send=0.25),
        dict(name="Motion", send=0.2),
    ]
    events = []
    for i in range(0, int(duration) + 1, 6):
        if duration - i < 0.08:
            break
        note = profile["root"] + profile["steps"][(i // 6) % 4]
        events.append(
            dict(
                track="Atmosphere",
                at=i,
                kind="pad",
                duration=min(7, duration - i),
                db=[-15, -11, -18][take],
                note=note + [0, 7, -5][take],
            )
        )
        # A recurring instrumental answer leaves space around locked hits.
        for j, interval in enumerate(profile["phrase"]):
            at = i + 0.32 + j * profile["spacing"] * [1, 1.15, 0.75][take]
            if at >= duration - 0.15 or any(abs(at - p["at"]) < 0.2 for p in points):
                continue
            events.append(
                dict(
                    track="Detail",
                    kind=profile["voice"],
                    at=round(at, 5),
                    duration=min(
                        duration - at, profile["spacing"] * (2 if j == 2 else 1.35)
                    ),
                    db=[-17, -21, -15][take] - (j % 2) * 3,
                    note=note + 12 + interval + [0, 7, 0][take],
                    pan=(-0.24 if j % 2 else 0.24),
                )
            )
    marks = []
    for j, point in enumerate(points):
        t = point["at"]
        if not 0 <= t < duration:
            raise ValueError("Cue point outside timeline")
        kind = point["kind"]
        key = point.get("recipe") or profile[kind][(j + take) % 3]
        marks.append([t, point.get("label", kind + " / " + key)])
        for layer in lib["recipes"][key]:
            event = layer.copy()
            at = t + event.pop("offset")
            if at < 0:
                event["duration"] += at
                at = 0
            if event["duration"] < 0.01 or at >= duration:
                continue
            event["at"] = round(at, 7)
            events.append(event)
    return dict(
        seconds=duration,
        seed=321 + take,
        room=profile["room"],
        fade=min(0.3, duration * 0.1),
        tracks=tracks,
        events=events,
        marks=marks,
    )
