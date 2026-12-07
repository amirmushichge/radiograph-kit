# Lincoln Continental Mark V 1977: parts list

Built by: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
Date: 2026-12-07

## What it is

The 1977 Continental Mark V, a two-door personal luxury coupe: 5.85 m long, a 6.6-litre (400 cu in) V8 mounted
along the car, a three-speed automatic, a drive shaft to a live rear axle, and the body on a separate perimeter
frame. You know it by the very long bonnet, the upright grille, the oval opera windows and the spare-wheel hump
in the boot lid.

## Front view and size

- Front view: the right side profile.
- Outer size: 587 x 135 x 203 cm (length x height x width), wheelbase 306 cm.
- Stand: x. Stood on its tail so the profile fills the vertical frame; the orbit turns it like a car on a rotisserie.

## The body

The outer body is a real mesh, not code: the game model "Lincoln Continental Mark V" by Barbo (see Credits), with
the makers' lettering removed. It comes in through `rg.shells()` as thin sheets: paint and chrome 0.3-0.35 cm,
trim 0.1-0.2 cm, glass 2 cm (glass is light), tyres 1.2 cm, each wheel riding its turning group. The game's
stand-in parts under the skin (engine block, seat cushions, floor plate) are dropped by `prep_shell.py`; everything
inside is built in `model.py`.

`shell.blend` is the prepared mesh, already in model centimetres. `prep_shell.py` made it from the source file:
scale to centimetres, nose to +x, split by material, wheels split into four, stand-ins moved aside.

## Assemblies (built in code)

| # | Assembly | Main parts | Moves? |
|---|---|---|---|
| 1 | Frame | perimeter rails, crossmembers, body mounts | no |
| 2 | V8 block and heads | crankcase, oil pan, eight bores with liners, two heads, gaskets, head bolts, valve covers | no |
| 3 | Rotating parts | crankshaft with cross-plane pins and counterweights, eight pistons and rods, balancer, flexplate, torque converter | turn and slide |
| 4 | Valvetrain | camshaft with 16 lobes, timing chain, 16 lifters, pushrods, rockers, valves and springs | cam turns |
| 5 | Ignition | distributor with rotor and reluctor, coil, plug wires, eight spark plugs | rotor turns, plugs fire 1-3-7-2-6-5-4-8 |
| 6 | Fuel and air | tank with sender, fuel line to the mechanical pump and the 2-barrel carburettor, round air cleaner with pleated filter | fuel pulses |
| 7 | Front of engine | water pump, clutch fan, alternator, power steering pump, A/C compressor, V-belts, starter | fan and pulleys turn |
| 8 | Cooling | radiator with tubes and fins, shroud, hoses | no |
| 9 | Transmission | C6-type three-speed automatic: bellhousing, planetary sets, clutches, band | gears turn |
| 10 | Driveline | drive shaft with U-joints, live rear axle with ring gear, pinion and differential | turn |
| 11 | Wheels and brakes | tyre belts and beads, hubs, studs, front vented discs with calipers, rear drums with shoes | turn |
| 12 | Suspension and steering | front double wishbones with coils, rear coils with four links and shocks, steering box and linkage | no |
| 13 | Exhaust | manifolds, downpipes, catalyst, muffler with baffles and perforated tubes, resonator, tailpipe | no |
| 14 | Cabin | steering column, ignition lock with tumblers, key, pedals, brake booster, gauges, radio with 8-track cartridge, heater and A/C box, split front bench, rear bench, belts | key turns, 8-track reel turns |
| 15 | Doors | inner panels, beams, window regulators, speakers, locks, hinges | no |
| 16 | Electrics and the rest | battery with plates, headlamp and tail bulbs, harnesses, wipers, antenna, spare wheel, jack, boot hinges | no |

1378 solids, 33 moving groups.

## The moment

- Trigger: the ignition key turns.
- Runs: crank, pistons, rods, cam, distributor, fan and pulleys, torque converter and gears, drive shaft, axle,
  wheels, the 8-track reel.
- Red: the fuel line from the tank to the carburettor, and the spark plugs firing in order.
- Sound profile: engine:8, with sampled foley for the clicks and swooshes (`foley.local.json`, not in the repo:
  the samples belong to a private library).

## Simplified or invented

- The mechanical layout is typical of Ford's big cars of the late 1970s (the 400 V8, a C6-type gearbox, a
  9-inch-style axle), drawn from general knowledge, not from factory drawings. Part positions are fitted to the
  body mesh.
- The tyres and wheels are the mesh's own; tread belts, hubs and brakes are built.

## Credits

- **"Lincoln Continental Mark V"** by Barbo, licensed under
  [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/).
  Source: https://sketchfab.com/3d-models/lincoln-continental-mark-v-09587fee473d4b07ac7f10d2a65b47c4
  Changes: second car removed, lettering removed, split by material, scaled to centimetres, stand-in interior
  parts dropped, used as X-ray sheets.
- Any video that shows this car carries the line above.
- Lincoln and Continental are trademarks of Ford Motor Company; this kit is not affiliated with it.
