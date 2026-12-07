# Radiograph

**Name any object and get a 16-second X-ray film of it.** Your coding agent looks up what is inside, builds it
part by part in code, and renders it as a true radiograph: you see through the body to the engine, the gears, the
springs and the wires. The object starts, runs and stops, one red part flows while it runs, and the camera flies
through it. Vertical 1080×1920 at 30 fps, with sound, rendered in Blender on your machine.

This is an agentic motion template (AMT): you answer three questions, the agent does the modelling and the render.

<p>
  <a href="docs/demo.mp4"><img src="docs/cover.jpg" width="260" alt="Radiograph: a 1977 Lincoln Continental Mark V seen through, side profile"></a>
  <a href="docs/demo.mp4"><img src="docs/cover2.jpg" width="260" alt="Radiograph: the Lincoln from below, V8 and fuel line in red"></a>
</p>

▶ [Watch the demo (with sound)](docs/demo.mp4)

## Make your own in one message

Open **Claude Code**, **Codex**, **Cursor** or any coding agent in an empty folder and say:

> Clone https://github.com/amirmushichge/radiograph-kit, read it and make me an X-ray film of a 1977 Lincoln Continental Mark V.

Put your own object in place of the Lincoln: "iPhone 1", "Leica M6", "a Game Boy", "my grandfather's Zenit". The
repo has a playbook for the agent ([AGENTS.md](AGENTS.md)) and a modelling guide ([docs/MODELLING.md](docs/MODELLING.md)).
The agent will:

1. **Check your machine** for Python, Blender, ffmpeg and a GPU, and ask before installing anything.
2. **Ask three questions:**
   - the object, as exactly as you can name it (make, model, year);
   - the moment: what starts it, what moves, what glows red;
   - where you will post it, and draft or final.
3. **Research and build the model.** It writes a parts list, then the model, and checks four X-ray views after
   each round until the object reads as engineered. A car took about 1200 parts.
4. **Show you six frames** of the real film, then estimate the render time on your machine and render.

## Two examples inside

| | Pocket tape player | Lincoln Continental Mark V 1977 |
|---|---|---|
| Size | 15 cm | 5.9 m |
| Parts | 628 | 1378 under a real body mesh |
| Trigger | Play key | ignition key |
| Runs | reels, capstan, flywheel, motor | V8 pistons, crank, cam, distributor, fan, gearbox, axle, wheels |
| Red | the tape | the fuel line, and the spark plugs firing 1-3-7-2-6-5-4-8 |
| Files | [objects/tape-player](objects/tape-player) | [objects/lincoln-mark-v](objects/lincoln-mark-v) |

Both were modelled by Claude Code running Claude Opus 5.5. Each object folder has a `PARTS.md` that says who built
it and what was simplified. The Lincoln's outer body is a CC-BY game model (credit below); everything inside it is
built in code. For a real product, give the agent a 3D model of its body if you have one: a body built from code
reads as fake, the inside does not.

## What you can change

| | |
|---|---|
| **Object** | anything with an inside, from a watch to a car |
| **The moment** | what starts it, what turns, slides or pumps, what flashes |
| **Red** | one flowing thing: tape, fuel, current, light, water |
| **Camera spots** | where the close-ups and the fly-through go |
| **Sound** | tape, motor, engine, hum, tick or fan, built to the cut; add your own samples for the clicks, shutters and swooshes (`foley.local.json`) |

The cut, camera moves, grade and film faults are fixed and tuned together. That is what makes it a template.

## You'll need

- **Blender 5.x** (tested with 5.2), free from blender.org.
- **Python 3.10+** and **ffmpeg**.
- **A GPU.** NVIDIA (OptiX/CUDA), AMD (HIP), Apple Silicon (Metal) or Intel (oneAPI). CPU works, but slowly.
- **Time.** On a laptop RTX 4070 the Lincoln (1378 parts under a body mesh) renders in about 50 minutes at `final`; fewer parts render faster.
  `kit.py estimate` measures your machine first.

## Without an agent

```bash
python -m venv .venv && .venv/bin/python -m pip install -r requirements.txt   # Windows: .venv\Scripts\python
python kit.py doctor                      # is everything installed?
python kit.py new zenit-e "Zenit-E"       # start a new object from the template
python kit.py build                       # run the model in Blender and check every part
python kit.py views                       # four flat X-ray views, about 30 seconds
python kit.py stills                      # six frames of the real film, about a minute
python kit.py estimate                    # how long will it take here?
python kit.py render --quality final --social
```

Outputs go to `out/<object>/`:
- the master MP4;
- a social version and three cover frames;
- the sound as a WAV;
- a cue sheet with every sound event and its time, if you'd rather do your own foley.

## How it works

Every part is a closed solid with a density. The shader adds up how much material each ray passes through, so the
picture is the real thickness of the object along every line of sight, like a plate behind an X-ray tube. No
lights, no noise. Then:
- `scripts/rg.py` is the modelling API: parts, groups, what spins or slides, and where the camera looks;
- `scripts/film.py` drives the motion and the camera and renders two passes, the X-ray and the red;
- `scripts/develop.py` adds the lens, depth of field, film curve, grain and the faults on the flash cuts;
- `scripts/sound.py` builds the sound from the same cut, so every flash and stop lands on the frame.

## Credits

- The Lincoln's body: **"Lincoln Continental Mark V"** by Barbo, licensed under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/),
  [source](https://sketchfab.com/3d-models/lincoln-continental-mark-v-09587fee473d4b07ac7f10d2a65b47c4).
  Lettering removed, split by material, used as X-ray sheets. Videos of this car carry this credit.
  Lincoln and Continental are trademarks of Ford Motor Company; this kit is not affiliated with it.
- The demo's detail sounds come from a private sample library and are not in the repo; without one the kit builds
  all the sound in code.

## License

- **Code:** GPL-3.0 (it drives Blender, which is GPL).
- **Your videos are yours,** to use however you like, commercially included. Real products you model keep their
  makers' trademarks; the film shows a construction drawn from general knowledge, not the maker's drawings.

Made by Amir Mushich.
