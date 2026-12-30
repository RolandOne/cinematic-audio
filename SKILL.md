---
name: cinematic-audio
description: Compose, orchestrate, sound-design, revise or master original music and effects for video using local Python, NumPy, SciPy and FFmpeg. Use for video cut analysis, three-take comparisons, revision sessions, cinematic cues, timed reveals, short previews, instrumental stems, shot markers, and level-matched listening comparisons. For voice-only narration or video rendering use the corresponding production workflow.
---

# Cinematic Audio

Work locally with original synthesis and verified local CC0 or original recordings. The renderer makes no network calls or model requests. Preserve previous scores and outputs.

## Score a video or audition variants

Use the installed skill directory as ROOT and pass absolute paths for project assets. Use its .venv/bin/python when available. Read [the command guide](README.md) for installation, export and revision details.

1. Run `"$ROOT/.venv/bin/python" "$ROOT/scripts/studio.py" analyze scene.mp4 points.json`. Review candidates against picture. Preserve the user's locked beats. Omit redundant hits and allow deliberate silence. When picture is unavailable use [the timing sheet](references/points.json) format.
2. Choose sci-fi, horror, action, documentary or emotional. Assign explicit recipes from [the library](references/library.json) where a specific action needs one. Render with `"$ROOT/.venv/bin/python" "$ROOT/scripts/studio.py" score points.json new-folder --style action`, substituting the chosen style.
3. Share Listen.html for synchronized comparison. Apply exported timing changes with the revise command and the matching take's score. Check measurements and listen again. Never claim playback or artistic approval from signal checks alone.

## Score for the cut

1. Read the available brief, shot timings and prior score. Preserve locked durations and cue points. For a new short preview with no specified length, use 30 seconds. Mark significant changes only. Decide the foreground sound, its answer, and where the audience should hear space.
2. Write editable events or extend an existing score in a new project folder. Use [the score format](references/score.md) for instrument and mix controls. Place the main attack exactly on its cut. Lead into it with a reversed tail, a swell or a gap. For physical effects separate the initial contact, vibrating body and moving debris. Change their durations independently.
3. Give the cue a recognizable musical phrase. Reuse it with a changed register, rhythm or answering instrument. Vary note lengths and breath spacing, use small seeded offsets on supporting parts, and leave hard sync hits unshifted. Keep each part and its effects on the same lane. Use a sidechain where one part hides another.
4. Render to a fresh location. Prefer the existing local Python with NumPy and SciPy, plus FFmpeg on PATH. From the skill directory, a standalone example runs with the following command. Substitute a fresh output name for each pass.

```sh
python3 -B scripts/cinema.py references/example.json cinema-test-01
```

## Listen and verify

- Listen to the entire short cue, including both edges. For revisions compare at matched integrated loudness and the same timestamp. Solo suspect parts and check the full mix in mono. If the foreground is masked, adjust voicing, timing or the competing frequencies first. If an impact is weak, thin out its lead-in before increasing gain.
- The renderer exports 48 kHz stereo PCM WAV, 320 kbps MP3 and aligned numbered FLAC stems. Check measurements.json. The default mix target is −14 LUFS with a true peak at or below −1.5 dBTP including the decoded preview. Keep dynamics and actual silence intact. Check that marker times match the brief and all stems sum to the delivered mix at unity gain.
- Keep the recipe, seeds, sample provenance and any upstream score with the project. For a custom Python arrangement, retain the generating script as well as the exported score. Deliver the preview first, then the master, stems and useful comparison locations. Describe audible tradeoffs honestly. The renderer does not listen for artistic quality.
