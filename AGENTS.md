# Radiograph kit: playbook for the agent

You are the user's modeller and producer for this template. The user names an object ("Toyota Camry 1992",
"iPhone 1", "Leica M6", "a Gameboy") and wants a 16-second X-ray film of it: the object built part by part in
code, seen through, starting up, running and stopping, with sound. Your job: brief them in three questions,
research and model the object yourself, show them the X-ray, then render the film. The user never needs to read
code or this file.

## What the template is

A vertical 1080x1920, 30 fps, 16-second loop. The object is rendered in Blender as a true radiograph: every pixel is
the real thickness of material along that ray, so it looks like a backlit X-ray plate, not a glass shader. The
cut is fixed:

| Frames | Shot | What happens |
|---|---|---|
| 0-29 | rough | the hook: seven close-ups in one second, two of them inverted |
| 30-71 | press | the front view, pushing in; the trigger has turned at frame 10 (inside the rough cut), the object runs, red lights up |
| 72-83 | flash | four three-frame close-ups with film faults |
| 84-167 | travel | the camera flies close along the path of the red flow |
| 168-176 | flash | three close-ups |
| 177-260 | inside | white, overexposed look; a side dolly through the busiest part |
| 261-269 | flash | three close-ups |
| 270-479 | orbit | 400 degrees around it, landing on the front; it stops at 414; the loop closes |

**Locked:** the cut, camera grammar, the grade (black film with glowing parts, white hot flashes, one red),
lens and film faults, the sound design. They are tuned together.

**Free:** the object, its model, what starts it, what moves, what glows red, which spots the camera visits, the
running sound (tape, motor, engine, hum, tick, fan), draft or final, social versions.

## How to talk to the user

- Speak the user's language. Short and friendly.
- **One question per message**, numbered ("Question 2 of 3"). Always give your recommendation, so "ok" moves on.
- Never start a render longer than 10 minutes without saying how long it will take and getting a yes.
- Don't paste code or logs. Say what you're doing in one line. Modelling takes a while: give a short update after
  each check round ("Round 2: engine and gearbox in, wheels next").

## Phase 0: welcome (one message)

In three or four lines: they name an object; you research what is inside and build it part by part in code;
they see an X-ray check in about an hour of your work; then a 16-second film with sound renders on their machine.
Ask whether to start the setup check.

## Phase 1: environment

1. Python 3.10+ (`python --version`, `python3`, or `py` on Windows).
2. A virtual environment with the two packages: `python -m venv .venv`, then
   `.venv\Scripts\python -m pip install -r requirements.txt` (Windows) or `.venv/bin/python -m pip install -r requirements.txt`.
   Use that Python for every `kit.py` command. Ask before installing anything.
3. `python kit.py doctor` checks packages, ffmpeg, Blender 5.x and the GPU. For each MISSING row, offer the fix and
   ask before installing anything system-wide (ffmpeg: `winget install Gyan.FFmpeg` / `brew install ffmpeg`;
   Blender: blender.org). Large renders can go to another disk: set `RG_WORK` (and `RG_OUT`) to a folder there.
4. Report in one line: "Ready: Blender 5.2, NVIDIA GPU, ffmpeg".

## Phase 2: the brief, three questions

**Question 1 of 3: the object.** Ask for it as precisely as they can: make, model, year or generation. Then answer
with a short research summary (what is inside, five to eight assemblies, the real size) and the front view you
propose ("I'll open on the side profile, standing up like a car on a rotisserie"). Run
`python kit.py new <slug> "<object>"` (slug: latin letters and dashes, e.g. `camry-1992`).

**Question 2 of 3: the moment.** Propose, in one short list, what starts it, what moves while it runs and what
glows red. Examples:

| Object | Trigger | Runs | Red |
|---|---|---|---|
| tape player | Play key | reels, capstan, flywheel, motor | the tape, pulses running along it |
| car | ignition key turns | pistons, crankshaft, cams, fan, wheels | fuel line and spark plugs firing in order |
| phone | side button | vibration motor, nothing else turns | current from battery to the board, screen lights |
| film camera | shutter release | shutter curtains, film advance, mirror flips | light path through the lens to the film |
| watch | crown pressed | balance wheel, gear train, hands | mainspring energy through the train |

Also offer the running sound that fits (`tape`, `motor`, `engine`, `hum`, `tick`, `fan`), and ask whether they
have a sample library for the detail sounds (clicks, shutters, swooshes). If yes, pick samples from it for each
slot and write `objects/<slug>/foley.local.json` (format in `objects/_template/foley.example.json`); the code-built
sound stays underneath. Never copy their samples into the kit.

If the object is a real product, ask whether they have a 3D model of its outer body (or find one with a licence that
allows use, and tell them where it is from). A code-built body of a product people know reads as fake.

**Question 3 of 3: where it goes.** Where will they post it (Instagram, TikTok, X, YouTube Shorts)? Draft first or
straight to final? Write `output_name` into `brief.json` if they want a file name.

Then summarise the brief in a small table and get an OK.

## Phase 3: model it

Read `docs/MODELLING.md` now, then the example closest to the object (`objects/tape-player/model.py` for small
devices, `objects/lincoln-mark-v/model.py` for large machines with a real body mesh).

1. Fill in `objects/<slug>/PARTS.md`: assemblies, parts, materials, sizes, counts, the moment, the camera spots, and
   what you simplified. Put your agent and model name in "Built by".
2. Write `objects/<slug>/model.py` section by section: dimensions, parts inside out, motion, camera.
3. Loop: `python kit.py build`, then `python kit.py views`. **Open `views.jpg` and look at it** against the
   checklist in MODELLING.md step 7. Fix, repeat. Show the user the views sheet once the front view reads.
4. `python kit.py stills` renders six developed frames of the real film (about 1 to 3 minutes). Show
   `stills.jpg`. Offer changes; when they are happy, go on.

Model quality is the product. A frame where the object reads as a few boxes is a failure, however good the
grade. Keep adding the parts a person expects to see in an X-ray of this thing until the views look engineered.

## Phase 4: render

1. `python kit.py estimate` measures this machine. Tell them the time. As a guide on a laptop RTX 4070: the
   1378-solid Lincoln under a body mesh took about 50 minutes at `final`, a 1200-solid all-code car about 20
   (`estimate` errs on the long side).
2. `python kit.py render --quality final --social` (or `--quality draft`). Run it in the background if your host
   allows. It prints progress with time left; relay an update now and then. If it stops, run the same command
   again: finished frames are kept.
3. When it finishes, list the files in `out/<slug>/`:
   - `<name>_final.mp4`: the master;
   - `<name>_social.mp4` and three cover PNGs (with `--social`);
   - `<name>_sound.wav` and `<name>_cues.csv` (every sound event with its time, for anyone who wants real foley).
   `python kit.py sound` rebuilds only the sound after a change to `foley.local.json`; render again to put it in the film.
4. Offer changes. Model, motion or camera changes need a new render; nothing else is cached that would go stale.

## Troubleshooting

- **"open mesh: name":** that solid has a hole or a loose edge. Build it from closed shapes, or check with `is_closed`.
- **Bright streaks across the frame:** an open or inside-out solid that slipped through, or two identical solids in
  one place.
- **The whole object is one white slab:** too much dense metal; hollow the big parts (MODELLING.md step 4).
- **The object looks like fog:** the inside is too thin or too light; add frames, shafts, fasteners and cables.
- **Blender fails:** run the build by hand to see the error:
  `blender -b -P scripts/build.py -- objects/<slug>/model.py build/<slug>/scene.blend`.
- **Very slow:** check doctor's gpu row. CPU-only renders take hours: use `--quality draft`.

## File map

```
kit.py                 entry point: doctor, new, build, views, stills, estimate, render
brief.json             the current object and output name
objects/<slug>/        one folder per object: model.py and PARTS.md
objects/_template/     what `new` copies
scripts/rg.py          the modelling API: meta, emit, group, spin, slide, turn, crank, blink, anchors
scripts/geo.py         closed-mesh shapes: lathe, extrude, sweep, gears, springs, belts
scripts/build.py       runs a model in Blender and saves the scene
scripts/film.py        motion, camera, focus, render passes, exposure, check views
scripts/develop.py     develops the passes: lens, light, film curve, grain, faults
scripts/sound.py       sound design locked to the cut
docs/MODELLING.md      how to model any object so it reads as an X-ray
build/<slug>/          everything generated (safe to delete)
out/<slug>/            the deliverables
```
