import argparse
import json
from pathlib import Path

from analyze import analyze
from cinema import produce
from library import library, score
from player import audition, resonance
from revise import revise


def run():
    cli = argparse.ArgumentParser()
    sub = cli.add_subparsers(dest="command", required=True)
    for name in ["analyze", "score", "resonance", "audition", "revise"]:
        cmd = sub.add_parser(name)
        cmd.add_argument("source", type=Path)
        if name == "revise":
            cmd.add_argument("session", type=Path)
        if name != "audition":
            cmd.add_argument("output", type=Path)
        if name in ["score", "audition"]:
            cmd.add_argument("--style", choices=library()["styles"], default="sci-fi")
    args = cli.parse_args()
    if args.command == "revise":
        return revise(args.source, args.session, args.output)
    if args.command == "resonance":
        return resonance(args.source, args.output)
    if args.command == "audition":
        return audition(args.source, args.style)
    if args.command == "analyze":
        data = analyze(args.source)
        with args.output.open("x") as f:
            json.dump(data, f, indent=2)
        return
    sheet = (
        json.loads(args.source.read_text())
        if args.source.suffix.lower() == ".json"
        else analyze(args.source)
    )
    args.output.mkdir(parents=True)
    (args.output / "points.json").write_text(json.dumps(sheet, indent=2))
    for i in range(3):
        spec = score(sheet, args.style, i)
        produce(spec, args.source.parent, args.output / f"take-{i + 1}")
    audition(args.output, args.style)


if __name__ == "__main__":
    run()
