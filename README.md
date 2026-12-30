# Cinematic Audio v2

Create three original takes against a short video, compare them at the same playhead and export the chosen mix as a WAV, MP3 and aligned FLAC stems. Python, NumPy, SciPy and FFmpeg handle rendering locally. No API keys or model downloads are required.

## Listen to Resonance

**[▶ Play the V2 sampler](https://rolandone.github.io/cinematic-audio/sampler.html)** · **[▶ Play the original sampler](https://rolandone.github.io/cinematic-audio/original/sampler.html)**

Each sampler runs for 30 seconds. Each Play link opens a browser player with audio controls and an MP3 link. No installation or sign-in required.

[![Open Resonance V2 to compare three takes of Aphelion](docs/resonance.png)](https://rolandone.github.io/cinematic-audio/)

**[Open the V2 listening room](https://rolandone.github.io/cinematic-audio/)** to compare 15 takes across five scenes. Press **B** during playback to switch takes at the same moment. Solo a stem, drag its waveform or export a revision note. Use **Download selected score** to get the matching JSON.

**[Open the original listening room](https://rolandone.github.io/cinematic-audio/original/)** to compare the Previous and Cinema arrangements of all eight cues. The original *Dead Air* has a sudden loud hit at 23.5 seconds.

| Cue | V2 take 1 | Original Cinema mix |
| --- | --- | --- |
| Aphelion | [▶ Sci-fi](https://rolandone.github.io/cinematic-audio/aphelion.html) · [Compare](https://rolandone.github.io/cinematic-audio/#aphelion) | [▶ Play](https://rolandone.github.io/cinematic-audio/original/aphelion.html) · [Compare](https://rolandone.github.io/cinematic-audio/original/#aphelion) |
| Redline | [▶ Action](https://rolandone.github.io/cinematic-audio/redline.html) · [Compare](https://rolandone.github.io/cinematic-audio/#redline) | [▶ Play](https://rolandone.github.io/cinematic-audio/original/redline.html) · [Compare](https://rolandone.github.io/cinematic-audio/original/#redline) |
| Sun Eater | [▶ Documentary](https://rolandone.github.io/cinematic-audio/sun-eater.html) · [Compare](https://rolandone.github.io/cinematic-audio/#sun-eater) | [▶ Play](https://rolandone.github.io/cinematic-audio/original/sun-eater.html) · [Compare](https://rolandone.github.io/cinematic-audio/original/#sun-eater) |
| Letters Home | [▶ Emotional](https://rolandone.github.io/cinematic-audio/letters-home.html) · [Compare](https://rolandone.github.io/cinematic-audio/#letters-home) | [▶ Play](https://rolandone.github.io/cinematic-audio/original/letters-home.html) · [Compare](https://rolandone.github.io/cinematic-audio/original/#letters-home) |
| Dead Air | [▶ Horror](https://rolandone.github.io/cinematic-audio/dead-air.html) · [Compare](https://rolandone.github.io/cinematic-audio/#dead-air) | [▶ Play](https://rolandone.github.io/cinematic-audio/original/dead-air.html) · [Compare](https://rolandone.github.io/cinematic-audio/original/#dead-air) |
| Skyguard | — | [▶ Play](https://rolandone.github.io/cinematic-audio/original/skyguard.html) · [Compare](https://rolandone.github.io/cinematic-audio/original/#skyguard) |
| Glass Orchard | — | [▶ Play](https://rolandone.github.io/cinematic-audio/original/glass-orchard.html) · [Compare](https://rolandone.github.io/cinematic-audio/original/#glass-orchard) |
| Last Train | — | [▶ Play](https://rolandone.github.io/cinematic-audio/original/last-train.html) · [Compare](https://rolandone.github.io/cinematic-audio/original/#last-train) |


[Recording credits](https://rolandone.github.io/cinematic-audio/Credits.txt) · [V2 video preview](https://rolandone.github.io/cinematic-audio/Resonance-V2.mp4) · [Original video preview](https://rolandone.github.io/cinematic-audio/Resonance-Original.mp4)

## Install

On macOS or Linux, install Python 3.10+ with venv, FFmpeg and FFprobe. For a new installation run

```sh
git clone --single-branch https://github.com/RolandOne/cinematic-audio.git
cd cinematic-audio
sh install.sh
```

The installer creates a local virtual environment, installs the Python dependencies and links this checkout into both Codex and Claude Code skills folders. Use `sh install.sh codex` or `sh install.sh claude` for one client. Existing unrelated installations are preserved. Keep the checkout in place. Open a fresh agent session and request `$cinematic-audio`.

## First listen

```sh
source .venv/bin/activate
python scripts/studio.py score references/points.json local/first --style sci-fi
```

Open `local/first/Listen.html` in Chrome. Play and press **B** to cycle through synchronized takes. Click a marker to replay a transition. Solo **Body** to isolate impacts or mute **Atmosphere** to judge the attack. Drag a waveform horizontally to preview a stem shift. Add a note at the current playhead and export the session before closing.

To build the larger listening room from scratch, run

```sh
python scripts/showcase.py local/showcase
```

Open `local/showcase/Listen.html`. The five Resonance timelines yield 15 new 30-second scores. These examples use synthesis and selected timing markers only. The original recordings and artwork live separately on the demo branch.

## Score a video

```sh
python scripts/studio.py analyze scene.mp4 points.json
python scripts/studio.py score points.json local/scene --style action
```

For a first pass, pass the video directly in place of points.json. Pick `sci-fi`, `horror`, `action`, `documentary` or `emotional`. Use a fresh output directory for each render. The analyzer detects frame changes, motion spikes and brightness rises. Review its guesses in context. A flash can resemble a cut and a quiet reveal may escape detection. The time origin is the first displayed frame. The input soundtrack is excluded.

Edit the [timing sheet](references/points.json) before rendering. Set `at` in seconds, `kind` to cut, reveal or impact and optionally `label` and `recipe`. Keep times increasing and unique. The [library](references/library.json) contains 60 layered recipes and the five style profiles. A negative layer offset starts before its marker. Edit the expanded [score](references/score.md) to customize pitches, envelopes, spatial motion and processing.

## Revise a take

Use **Edit individual events** to adjust the selected take's event times. Waveform shifts apply to all takes. Event-level edits are audible after rendering. Export the session, then use the matching score file.

```sh
python scripts/studio.py revise local/scene/take-2/score.json ~/Downloads/session.json local/revision
```

The revision adds stem offsets to event times and retains notes. Keep event starts inside the cue. Solo and mute are listening controls. A score fingerprint prevents applying edits to a different arrangement. For a hand-edited score use `python scripts/cinema.py references/example.json local/single`.

## Check the result

Each take includes a 48 kHz 24-bit WAV with markers, a 320 kbps MP3, numbered lossless stems, score and measurements. Duration, loudness, decoded true peak and stem reconstruction are checked during export. The default gates are −14 LUFS ±0.55, at most −1.5 dBTP and stem sum error at most 0.000002.

Review stereo correlation, mono loss, energy below 160 Hz, from 160 Hz to 4 kHz and above 4 kHz, quiet spans and the 5th to 95th percentile spread of active 50 ms RMS levels. The spread is a diagnostic, distinct from EBU LRA. Quiet spans at or below −60 dBFS for at least 250 ms can be intentional. Listen in context before delivery. The browser plays compressed stems. Use the WAV for editing.

Run `python -m unittest discover -s tests -v` to exercise signal checks, recipes, variations, video timing and session revisions. Rendering holds stems in memory. Work scene by scene on longer projects.
