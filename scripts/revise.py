"""Apply timing edits to a new score while keeping the source take intact."""

import hashlib
import json

from cinema import produce


def identity(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def revise(path, session, destination):
    spec = json.loads(path.read_text())
    digest = identity(path)
    matches = [
        (cue, t)
        for cue in json.loads(session.read_text())
        for t in cue.get("edits", [])
        if t["id"] == digest
    ]
    if len(matches) != 1:
        raise ValueError(
            "Use the exact generated take's score.json and matching session"
        )
    cue, take = matches[0]
    shift = {r["name"]: r["shift"] for r in cue["tracks"]}
    for event, at in zip(spec["events"], take["times"], strict=True):
        event["at"] = round(at + shift[event["track"]], 6)
        if not 0 <= event["at"] < spec["seconds"]:
            raise ValueError(f"Move {event['track']} inside the cue before rendering")
    spec["notes"] = cue["notes"]
    return produce(spec, path.parent, destination)
