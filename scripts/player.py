import base64
import csv
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from cinema import measure, pcm
from quality import inspect_audio
from revise import identity


def encode(path):
    return base64.b64encode(path.read_bytes()).decode()


def write(folder, title, cues, art=None):
    template = Path(__file__).with_name("player.html").read_text()
    data = json.dumps(dict(title=title, cues=cues, art=art), ensure_ascii=True).replace(
        "<", r"\u003c"
    )
    (folder / "Listen.html").write_text(template.replace("/*SESSION*/", data))


def resonance(root, folder):
    folder.mkdir(parents=True, exist_ok=False)

    def levels(name):
        with (root / name / "Audio checks.csv").open() as f:
            return {r["Cue"]: float(r["Mixer LUFS"]) for r in csv.DictReader(f)}

    old, new = levels("Resonance-Revised"), levels("Resonance-Cinema")
    cues = []
    checks = {}
    for path in sorted((root / "work/cinema").glob("0*/track.json")):
        cue = json.loads(path.read_text())
        key = cue["id"]
        cue.update(seconds=30, versions=[])
        for take, label, level in [
            ("reprise", "Previous", old[key]),
            ("cinema", "Cinema", new[key]),
        ]:
            files = [
                root / "work" / take / key / f"{i}.mp3"
                for i in range(len(cue["parts"]))
            ]
            cue["versions"].append(
                dict(
                    label=label,
                    gain=10 ** ((min(old[key], new[key]) - level) / 20),
                    files=[encode(p) for p in files],
                )
            )
        master = root / "Resonance-Cinema/Masters" / f"{key}.wav"
        audio = pcm(master)
        loud, peak = measure(audio)
        checks[key] = dict(
            **inspect_audio(audio),
            lufs=loud,
            peak_dbtp=peak,
            seconds=len(audio) / 48000,
        )
        cues.append(cue)
    if len(cues) != 8:
        raise ValueError("Expected eight Resonance cues")
    (folder / "QC.json").write_text(json.dumps(checks, indent=2))
    notes = (root / "Resonance-Cinema/Read me.txt").read_text()
    (folder / "Credits.txt").write_text(
        notes[notes.index("These are original") : notes.index("Editing with stems")]
    )
    art = root / "resonance-choir/.sites-checkout/dist"
    images = (
        [encode(art / (name + ".jpg")) for name in ("daybreak", "starfall", "eclipse")]
        if art.is_dir()
        else None
    )
    write(folder, "Resonance", cues, images)


def take_set(folder, style):
    versions = []
    for path in sorted(folder.glob("take-*/score.json")):
        spec = json.loads(path.read_text())
        files = []
        for i in range(len(spec["tracks"])):
            stem = path.parent / f"{i:02}.flac"
            with TemporaryDirectory() as temp:
                target = Path(temp) / "stem.mp3"
                subprocess.run(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-i",
                        str(stem),
                        "-b:a",
                        "192k",
                        str(target),
                    ],
                    check=True,
                )
                files.append(encode(target))
        versions.append(
            dict(
                label=path.parent.name,
                gain=1,
                files=files,
                id=identity(path),
                events=spec["events"],
            )
        )
    if not versions:
        raise ValueError("No completed takes")
    return dict(
        name=style.title(),
        genre="Original score",
        seconds=spec["seconds"],
        parts=[r["name"] for r in spec["tracks"]],
        marks=spec["marks"],
        versions=versions,
    )


def audition(folder, style):
    write(folder, "Cinematic Audio", [take_set(folder, style)])
