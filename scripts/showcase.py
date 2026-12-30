"""Build a portable demo using the five included Resonance timing sheets."""

import json
from argparse import ArgumentParser
from pathlib import Path

from cinema import produce
from library import ROOT, score
from player import take_set, write

NAMES = {
    "sci-fi": "Aphelion",
    "action": "Redline",
    "documentary": "Sun Eater",
    "emotional": "Letters Home",
    "horror": "Dead Air",
}


def gallery(folder, art=None):
    cues = []
    for style, name in NAMES.items():
        cue = take_set(folder / style, style)
        cue.update(name=name, genre=style.title() + " • New score")
        cues.append(cue)
    write(folder, "Resonance / V2", cues, art)


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    args.output.mkdir(parents=True)
    for style in NAMES:
        sheet = json.loads(
            (ROOT / "references/resonance" / f"{style}.json").read_text()
        )
        for k in range(3):
            produce(score(sheet, style, k), ROOT, args.output / style / f"take-{k + 1}")
    gallery(args.output)
