# Modelling any object for Radiograph

This is the agent's craft guide. The film, the camera, the grade and the sound are fixed in the kit. The one
thing that changes is the object, and the picture is only as good as the model: an X-ray shows every part at
once, so a blockout of boxes reads as a blockout immediately. Model it the way an engineer would draw it.

The model is a Python file, `objects/<slug>/model.py`, that calls the API in `scripts/rg.py` (shapes come from
`scripts/geo.py`). `objects/tape-player/model.py` (628 solids) and `objects/lincoln-mark-v/model.py` (1378 solids
under a real car body) are two finished examples at opposite scales: read the one closer to your object first.

## 1. Research before geometry

Write `objects/<slug>/PARTS.md` first (the template is already there). For the object the user named, list what
is really inside, from what you know of its construction: assemblies, main parts, materials, real sizes in
centimetres, counts. Name the version: a 1992 car and a 2024 car have different engines; an iPhone 1 has a
different board from an iPhone 4.

- 15 to 40 assemblies, 300 to 900 solids is the range that reads well. Under 150 looks empty; over 1500 slows
  the render and turns to noise.
- Spend detail where the camera goes: the trigger, the heart, the travel path and the close-ups (step 6).
- Write down what you simplified or invented. The film is a picture, not a service manual, and nobody should
  take it for one.

## 2. Coordinates and layout

- Centimetres at real size. x to the right, z up, d toward the viewer.
- The front view (looking along -d) opens and closes the film. Choose the view people recognise in one second:
  a car from the side, a phone from the screen, a camera from the lens side, a watch from the dial.
- Put the key dimensions at the top of the file as named constants and derive every position from them. A
  layout you can change in one place is a layout you can fix after the first look.
- `meta(stand='auto')` stands long objects up (x axis up), so a car fills a vertical frame and the orbit turns
  it like a car on a rotisserie. Use `stand=None` to keep it as built.

## 3. Build inside out

1. The frame everything hangs on (chassis, main board, case midframe).
2. The big masses (engine, battery, motor, lens barrel).
3. The mechanisms that move.
4. Fasteners, springs, wires, hoses, cables: the small repeated parts that make an X-ray read as real.
5. The outer skin last, thin and light (tag it `ext`).

**The outer body of a real product comes from a real mesh, never from code.** People know a car or a phone by its
silhouette: a body hand-built from boxes and lathes reads as fake at first glance, however good the inside is.
Find a mesh the user owns or may use (their own project, a CC-BY or licensed model, a scan, a CAD export; credit
it in PARTS.md), bring it in with `shells(path, {mesh: (material, thickness_cm)})` and build the inside to fit it.
Surface meshes from games and scans are open, so `shells()` treats them as sheets of a given thickness instead of
solids. `objects/lincoln-mark-v/prep_shell.py` shows the preparation: scale to centimetres, split by material,
drop the game's stand-in interior. Code-built skins are fine only for invented objects.

Shapes, from `geo.py`:

| Shape | Use it for |
|---|---|
| `lathe(profile)` | anything round: shafts, pistons, bulbs, knobs, wheels, bottles, lenses. Profile is (r, z) pairs |
| `cyl`, `tube`, `dome` | quick round solids, rings, caps |
| `extrude(outline, h, holes=[...])` | plates, brackets, boards, panels. Holes are what makes an X-ray look engineered |
| `rrect`, `circle`, `slot`, `sector`, `gear_outline` | 2D outlines for extrude |
| `sweep(path, section)` | tubes, hoses, wires, belts, tape, springs, exhaust pipes, frame rails |
| `helix`, `wrap_path`, `catmull` | springs, belts around pulleys, smooth paths |
| `box(sx, sy, sz, bev)` | only for things that really are boxes (chips, cells, blocks), always bevelled |

Helpers in `rg.py`: `screw`, `spring`, `wire` (a core inside a sleeve), `pulse_path` (a solid that carries red
pulses).

`emit(name, bm, material, x, z, d, orient)` places one solid. `orient='front'` puts the shape's local z toward the
viewer (plates seen face on), `'up'` keeps local z up (vertical shafts, pistons), `'right'` points it to +x
(horizontal shafts across the object). Any 4x4 `Matrix` works for other angles.

## 4. Density

Each solid gets a material from `DENS` in `rg.py` (or your own with `MAT('name', density)`). The kit scales the
exposure per object, so only the ratios matter. What makes a good radiograph:

- **A hierarchy of 4 to 6 levels.** Skin and plastics faint, aluminium and boards in the middle, steel, copper
  and brass dark. If everything is steel, nothing reads.
- **Hollow castings.** A solid engine block or a solid phone frame becomes one white slab. Give big parts their
  cavities: bores, water jackets, pockets, ribs, lightening holes.
- **Thin sheets thicker than real.** Below about 0.3 % of the object's size a sheet vanishes. Car body panels at
  0.25 cm, a phone's shield cans at 0.03 cm.
- **Fluids are optional, and faint** (`oil`, `fuel`, `coolant`).

`kit.py build` prints the exposure it chose. Far below 0.15 means the object is mostly dense metal: hollow it.
Far above 6 means it is mostly air: add the inside.

## 5. Rules the shader relies on

1. Every solid is closed (each edge has two faces) with outward normals. `emit` refuses an open mesh. If you
   build a bmesh by hand, check `is_closed(bm)`.
2. Two solids may overlap a little (the overlap reads darker, like a real press fit), but never place two
   identical solids in the same spot.
3. Circles get enough segments for the tightest close-up; `circle` and `lathe` enforce a floor.
4. Keep every solid larger than about 0.05 % of the object. Smaller parts turn to dust in the frame.

## 6. The moment and the camera

The film has one event: the object starts at frame 10 and stops at frame 414. Declare:

- **Trigger:** the part that starts it (a key, a button, an ignition key, a shutter release). `slide(group, vec,
  drive='trigger')` or `turn(group, axis, deg, drive='trigger')`.
- **What runs:** `spin` for anything that turns, `crank` for pistons and rods, `slide`/`turn` with
  `drive='engaged'` for parts that move into place when it starts (and `'released'` for parts built in their
  running position).
- **Speed:** 0.2 to 2 turns per second reads as motion. A wheel with n spokes strobes when n x rev / 30 comes near
  0.5; keep it under 0.3.
- **Red:** one story, the thing that flows when it runs: tape, fuel, current, light, water. Make it a
  `pulse_path` or tag parts `accent`; `blink(prefix, rev, phase)` makes accents flash (spark plugs, an LED, a
  flash tube). Red is a signal, never decoration: at most three accent systems.
- **Camera:** `anchor('trigger', ...)`, `anchor('heart', ...)`, 6 to 10 `close(...)` spots spread over the object
  (the flash cuts use them in order), `travel([...])` (defaults to the longest pulse path) and `inside(a, b)`
  for the hot dolly shot.
- **The rough cuts.** The film opens on a strobe of seven extreme close-ups in the first second (2-7 frames
  each, two of them in the bright inverted look): `close` spot 2, the trigger (key turning in), spots 3, 7, 5,
  the trigger again, spot 1. It ends on a calmer rough cut, 10-12 frames each: the trigger, spots 2, 1 and 7. Put
  parts there that read up close in an X-ray: springs, gear teeth, disc vanes, tumblers, wires, open frames. A
  dense block (an engine seen side-on, a battery) turns into a white slab at that size. Give each of those spots
  `frame_cm=`, the height of the part you want to read (a key 20, a valve spring 35, a brake disc 50 on a car; a
  key 4, a motor 3 on a pocket device); without it the frame is an eighth of the object. Check them with
  `kit.py stills --frames 2,8,13,16,19,22,25,411,421,431,441`.

For a crank: build pistons and rods at top dead centre; the crank pin for a piston with phase p sits at
`r*sin(p)` along x and `r*cos(p)` along the cylinder line when the line is z and the axle is d.

## 7. The check loop

1. `python kit.py build`: geometry errors, solid count, size, exposure.
2. `python kit.py views`: front, side, top and three-quarter X-rays in about 30 seconds. **Open the image and look
   at it.** Check:
   - the front view is recognisable as this object in one second, by silhouette alone;
   - the three-quarter view shows at least four layers in depth;
   - nothing floats, nothing pokes through the skin by accident;
   - small repeated parts are there (screws, ribs, teeth, coils, wires, cells);
   - no part reads as a primitive (a plain box or cylinder standing in for something with a shape);
   - no clipped area (the sheet marks it).
3. Fix and repeat. Three or four rounds is normal.
4. `python kit.py stills`: six frames of the real film, developed. Show them to the user before rendering.
