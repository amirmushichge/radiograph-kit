"""Sound from code, locked to the film's track.json.

    python scripts/sound.py --work <dir>
        -> <dir>/sound.wav             the mix (48 kHz stereo)
        -> <dir>/stems/{mech,music,fx}.wav
        -> <dir>/cues.csv              every event with its time, for laying real foley by hand

The running sound follows the object's speed curve. Its character comes from the model's meta(sound=...):
tape (music played by the mechanism, climbing to pitch), motor, engine, hum, tick, fan. 'engine:8' sets the
number of cylinders (default 4).

Optional foley layer: --foley <json> lays your own samples (clicks, shutters, swooshes) on the cut, on top of the
code-built sound. See objects/_template/foley.example.json. Sample files stay on your disk; nothing is copied.
"""
import os, json, wave, csv, argparse, subprocess
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('--work', required=True)
ap.add_argument('--foley', default=None)
args = ap.parse_args()
WORK = os.path.abspath(args.work)
T = json.load(open(os.path.join(WORK, 'track.json')))
FPS, TOTAL = T['fps'], T['total']
PROFILE, _, CYL = T.get('sound', 'hum').partition(':')
CYL = int(CYL or 4)
SR = 48000
N = int(TOTAL / FPS * SR)
t = np.arange(N) / SR
rng = np.random.default_rng(21)
FRM = T['frames']
speed = np.clip(np.interp(t * FPS, np.arange(TOTAL), [r['speed'] for r in FRM]), 0, None)
PLAY_T, STOP_T = (T['play_hit'] - 1) / FPS, (T['stop_hit'] - 1) / FPS
FLASHES = [f / FPS for f in T['flashes']]
BURSTS = [f / FPS for f in T['flashes'] if (f - 3) not in T['flashes']]
ROUGH = set(T.get('rough', []))                      # the close-up rough cuts ride the trigger sound, no hits of their own
MAIN_CUTS = [f / FPS for f in T['cuts'] if f not in T['flashes'] and (f - 3) not in T['flashes'] and f not in ROUGH]
SHOTS = [f / FPS for f in T['cuts'] if f not in T['flashes'] and (f - 3) in T['flashes'] and f not in ROUGH]   # a new shot after a burst
STROBE = [f / FPS for f in T.get('strobe', []) if abs(f - T['play_hit']) > 2]   # the opening strobe cut: a tick per cut
BLINKS = [f / FPS for f in T['hot_blinks'] if (f - 1) not in T['hot_blinks']]
ORBIT_T, LAND_T = T['orbit'][0] / FPS, T['orbit'][1] / FPS


def filt(x, lo=None, hi=None):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = np.ones_like(f)
    if lo:
        g *= 1 / (1 + (lo / np.maximum(f, 1e-6)) ** 4)
    if hi:
        g *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * g, len(x))


def place(buf, sig, at, gain=1.0):
    i = int(at * SR)
    if i < 0:
        sig, i = sig[-i:], 0
    if i >= len(buf):
        return
    n = min(len(sig), len(buf) - i)
    buf[i:i + n] += sig[:n] * gain


def env_noise(dur, lo, hi, attack, decay):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    return filt(rng.normal(0, 1, n), lo, hi) * np.clip(tt / attack, 0, 1) * np.exp(-np.clip(tt - attack, 0, None) / decay)


def clunk(pitches=(170, 510, 1850), thump=88, bright=1.0):
    n = int(0.34 * SR)
    tt = np.arange(n) / SR
    s = np.zeros(n)
    click = rng.normal(0, 1, int(0.004 * SR)) * np.linspace(1, 0, int(0.004 * SR)) ** 2
    s[:len(click)] += click * 0.9 * bright
    for p, d, a in zip(pitches, (0.07, 0.045, 0.018), (0.55, 0.4, 0.3 * bright)):
        s += a * np.sin(2 * np.pi * p * tt + rng.uniform(0, 6)) * np.exp(-tt / d)
    s += 0.8 * np.sin(2 * np.pi * thump * tt * (1 - 0.35 * tt / 0.3)) * np.exp(-tt / 0.06)
    return s


def spring_ring(f0=1320, dur=0.5):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f0 * m * tt * (1 + 0.004 * np.sin(2 * np.pi * 31 * tt))) * np.exp(-tt / d)
               for m, a, d in ((1, 0.5, 0.16), (2.31, 0.3, 0.09), (3.9, 0.2, 0.05)))


def sub(freq=52, dur=0.5, drop=0.35, decay=0.14):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    return np.sin(2 * np.pi * freq * tt * (1 - drop * tt / dur)) * np.exp(-tt / decay)


def shutter_click(seed):
    r = np.random.default_rng(seed)
    n = int(0.07 * SR)
    tt = np.arange(n) / SR
    s = filt(r.normal(0, 1, n), 1800, 9000) * np.exp(-tt / 0.006)
    s += 0.5 * np.sin(2 * np.pi * r.uniform(900, 2600) * tt) * np.exp(-tt / 0.012)
    j = int(0.022 * SR)
    s[j:] += 0.6 * filt(r.normal(0, 1, n), 3000, 12000)[:n - j] * np.exp(-tt[:n - j] / 0.004)
    return s


# ------------------------------------------------------------------ music
BEAT = 60.0 / 100.0
note = lambda n: 440.0 * 2 ** ((n - 69) / 12)
CHORDS = [(41, (57, 60, 64, 67), (69, 72, 76, 79, 76, 72)), (38, (53, 57, 60, 64), (65, 69, 72, 76, 72, 69)),
          (34, (57, 60, 62, 65), (69, 72, 74, 77, 74, 72)), (36, (52, 55, 57, 62), (67, 69, 74, 76, 74, 69)),
          (41, (57, 60, 64, 67), (69, 72, 76, 79, 76, 72)), (38, (53, 57, 60, 64), (65, 69, 72, 76, 72, 69))]
BAR = 4 * BEAT
M_LEN = int((len(CHORDS) * BAR + 2) * SR)
tm = np.arange(M_LEN) / SR
music_src = np.zeros(M_LEN)


def saw(freq, tt, harmonics=7, detune=0.0):
    out = np.zeros_like(tt)
    for h in range(1, harmonics + 1):
        if freq * h > 5200:
            break
        out += np.sin(2 * np.pi * freq * (1 + detune) * h * tt + h * 0.7) / h ** 1.35
    return out


for ci, (bass, pad, arp) in enumerate(CHORDS):
    t0 = ci * BAR
    seg = (tm >= t0 - 0.02) & (tm < t0 + BAR + 0.6)
    tl = tm[seg] - t0
    env = np.clip(tl / 0.35, 0, 1) * np.clip((BAR + 0.55 - tl) / 0.6, 0, 1)
    part = np.zeros(seg.sum())
    for n_ in pad:
        part += 0.11 * (saw(note(n_), tl, 7, 0.0016) + saw(note(n_), tl, 7, -0.0019))
    part += 0.34 * np.sin(2 * np.pi * note(bass) * tl) + 0.1 * np.sin(2 * np.pi * note(bass) * 2 * tl)
    music_src[seg] += part * env
    for k in range(8):
        i0 = int((t0 + k * BEAT / 2) * SR)
        ln = int(0.7 * SR)
        tl2 = np.arange(ln) / SR
        n_ = arp[k % len(arp)]
        pl = (np.sin(2 * np.pi * note(n_) * tl2) + 0.35 * np.sin(2 * np.pi * note(n_) * 2 * tl2) * np.exp(-tl2 / 0.08)) * np.exp(-tl2 / 0.22)
        pl *= np.clip(tl2 / 0.004, 0, 1) * (0.2 if k % 2 == 0 else 0.13)
        m = max(0, min(ln, M_LEN - i0))
        music_src[i0:i0 + m] += pl[:m]
music_src = np.tanh(filt(music_src, 45, 3400) * 1.5) / 1.5
wow = 1 + 0.0016 * np.sin(2 * np.pi * 0.55 * t) + 0.0005 * np.sin(2 * np.pi * 6.7 * t + 1.0)
if PROFILE == 'tape':
    # played by the mechanism: runs at the transport's speed, so it climbs to pitch on start and sags on stop
    music = np.interp(np.cumsum(speed * wow) / SR, tm, music_src) * np.clip(speed * 3, 0, 1) * 0.6
else:
    # a bed under the machine: it opens up while the object runs
    bed = np.interp(t, tm, music_src)
    run = np.clip(speed, 0, 1)
    music = filt(bed, 45, 900) * 0.34 * (0.45 + 0.55 * run) + filt(bed, 900, None) * 0.4 * run

# ------------------------------------------------------------------ the machine
mech = np.zeros(N)
CL = 0.45 if args.foley else 1.0                     # with foley the samples carry the clicks, the synth the body
place(mech, clunk(), PLAY_T, 0.5)
place(mech, clunk((240, 760, 2600), 120, 0.7), PLAY_T + 0.075, 0.24 * CL)
place(mech, spring_ring(1320), PLAY_T + 0.02, 0.05 * CL)
place(mech, clunk((150, 440, 1500), 80, 0.9), STOP_T, 0.48)
place(mech, clunk((300, 900, 2900), 130, 0.6), STOP_T + 0.17, 0.24 * CL)
place(mech, spring_ring(1180), STOP_T + 0.15, 0.06 * CL)
sp = np.clip(speed, 0, None)
if PROFILE in ('tape', 'motor'):
    phase = 2 * np.pi * np.cumsum(96.0 * sp ** 0.8 * wow) / SR
    motor = sum(a * np.sin(phase * h + h) for h, a in ((1, 0.5), (2, 0.28), (3, 0.14), (5, 0.07), (8, 0.04)))
    brush = filt(rng.normal(0, 1, N), 1800, 5200) * (0.6 + 0.4 * np.sin(phase * 3))
    reel = filt(rng.normal(0, 1, N), 250, 900) * (0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(sp * 0.52) / SR)) * 0.02
    mech += (motor * 0.055 + brush * 0.012 + reel) * sp ** 1.5
    if PROFILE == 'tape':
        mech += filt(rng.normal(0, 1, N), 2500, 11000) * 0.006 * np.clip(sp * 2, 0, 1)
elif PROFILE == 'engine':
    # starter whirr, then firing pulses: a slow idle that rises a little with speed
    crank_t = (t > PLAY_T) & (t < PLAY_T + 0.55)
    st_ph = 2 * np.pi * np.cumsum(np.where(crank_t, 11.0, 0.0)) / SR
    starter = (np.sin(st_ph * 9) * 0.4 + filt(rng.normal(0, 1, N), 600, 3000) * 0.5) * (0.5 + 0.5 * np.sin(st_ph)) * crank_t
    mech += starter * 0.16
    fire_hz = (26.0 + 8.0 * sp) * CYL / 4            # firing rate at about 800 rpm (650 for a V8)
    if CYL >= 8:
        fire_hz *= 0.81
    ph = np.cumsum(fire_hz) / SR
    pulse = np.exp(-((ph % 1.0) / 0.12)) * (1 + 0.15 * np.sin(2 * np.pi * ph * 0.5))
    body = filt(pulse - pulse.mean(), 20, 400)
    rumble = filt(rng.normal(0, 1, N), 40, 180) * (0.4 + pulse)
    valve = filt(rng.normal(0, 1, N), 2500, 7000) * np.exp(-(((ph * 2) % 1.0) / 0.05)) * 0.3
    run = np.clip((t - PLAY_T - 0.35) / 0.25, 0, 1) * np.clip(sp * 1.6, 0, 1)
    mech += (body * 0.9 + rumble * 0.12 + valve * 0.05) * run
elif PROFILE == 'hum':
    on = np.clip(sp * 2, 0, 1)
    mains = sum(a * np.sin(2 * np.pi * 50 * h * t) for h, a in ((1, 0.4), (2, 0.25), (3, 0.12), (5, 0.05)))
    whine = np.sin(2 * np.pi * (7800 + 300 * np.sin(2 * np.pi * 0.3 * t)) * t) * 0.03
    mech += (mains * 0.05 + whine + filt(rng.normal(0, 1, N), 3000, 9000) * 0.004) * on
elif PROFILE == 'tick':
    ph = np.cumsum(5.0 * sp) / SR                    # five beats a second, like a mechanical movement
    beat = np.diff(np.floor(ph), prepend=0) > 0
    for i in np.flatnonzero(beat):
        place(mech, clunk((2400, 4100, 6800), 300, 0.5)[:int(0.03 * SR)], i / SR, 0.12)
elif PROFILE == 'fan':
    ph = 2 * np.pi * np.cumsum(24.0 * sp) / SR
    mech += filt(rng.normal(0, 1, N), 200, 2500) * (0.6 + 0.4 * np.sin(ph * 5)) * 0.06 * sp ** 1.2
    mech += np.sin(ph * 5) * 0.03 * sp

# ------------------------------------------------------------------ the picture
fx = np.zeros(N)
FOLEY_ON = bool(args.foley)
for i, ft in enumerate(FLASHES):
    place(fx, shutter_click(100 + i), ft, 0.12 if FOLEY_ON else 0.34)
for bt in BURSTS:
    place(fx, sub(60, 0.45, 0.4, 0.11), bt, 0.42)
    place(fx, env_noise(0.42, 500, 9000, 0.004, 0.09)[::-1], bt - 0.42, 0.10)
for ct in MAIN_CUTS:
    place(fx, sub(52, 0.4, 0.35, 0.12), ct, 0.34)
    place(fx, env_noise(0.1, 5000, None, 0.001, 0.012), ct, 0.05)
for bt in BLINKS:
    place(fx, env_noise(0.12, 2500, 12000, 0.002, 0.02), bt, 0.16)
    place(fx, sub(95, 0.2, 0.3, 0.05), bt, 0.2)
ot = np.clip((t - ORBIT_T) / (LAND_T - ORBIT_T), 0, 1)
turn = 3 * (1 - ot) ** 2 * (t >= ORBIT_T) * (t < LAND_T)
air = filt(rng.normal(0, 1, N), 180, 2400) * (turn / 3) ** 1.5
air *= np.clip((t - ORBIT_T) / 0.25, 0, 1)
fx += air * 0.05
place(fx, env_noise(0.6, 300, 6000, 0.5, 0.04), ORBIT_T - 0.55, 0.12)
room = filt(rng.normal(0, 1, N), None, 300) * 0.004

# ------------------------------------------------------------------ foley: your own samples on the cut
foley = np.zeros((N, 2))
FOLEY_SLOTS = dict(start=[PLAY_T], stop=[STOP_T], flash=FLASHES, burst=BURSTS, shot=SHOTS, cut=MAIN_CUTS, blink=BLINKS,
                   orbit=[ORBIT_T], land=[LAND_T], strobe=STROBE)
used = []


def load_sample(path, trim=None):
    cmd = ['ffmpeg', '-v', 'error']
    if trim:
        cmd += ['-ss', str(trim[0]), '-t', str(trim[1] - trim[0])]
    cmd += ['-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-']
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    x = np.frombuffer(raw, '<f4').reshape(-1, 2).astype(np.float64)
    n = int(0.003 * SR)                               # tiny fades so a trimmed sample never clicks
    x[:n] *= np.linspace(0, 1, n)[:, None]; x[-n:] *= np.linspace(1, 0, n)[:, None]
    return x


if args.foley:
    F = json.load(open(args.foley, encoding='utf-8'))
    lib = os.path.expandvars(os.path.expanduser(F.get('library', '')))
    cache = {}
    for slot, entries in F['slots'].items():
        for e in entries:
            files = e['file'] if isinstance(e['file'], list) else [e['file']]
            for k, at in enumerate(FOLEY_SLOTS[slot]):
                if 'only' in e and k not in e['only']:
                    continue
                fpath = os.path.join(lib, files[k % len(files)])
                key = (fpath, tuple(e.get('trim', ())))
                if key not in cache:
                    cache[key] = load_sample(fpath, e.get('trim'))
                x = cache[key] * 10 ** (e.get('db', 0) / 20)
                align = e.get('align', 'start')     # 'start' or 'peak': where the sample meets the cue
                lead = int(np.argmax(np.abs(x).sum(1))) / SR if align == 'peak' else 0.0
                i = int((at + e.get('offset', 0.0) - lead) * SR)
                if i < 0:
                    x, i = x[-i:], 0
                n = max(0, min(len(x), N - i))
                foley[i:i + n] += x[:n]
                used.append(os.path.basename(fpath))

# ------------------------------------------------------------------ mix, stems, cue sheet
wide = filt(music, 400) * 0.35
d = int(0.011 * SR)


def stereo(mono, widen=None, pan=None):
    L = mono.copy(); R = mono.copy()
    if widen is not None:
        L += np.concatenate([np.zeros(d), widen[:-d]]); R += widen
    if pan is not None:
        L *= 1 - 0.35 * pan; R *= 1 + 0.35 * pan
    return np.stack([L, R], 1)


pan = np.sin(2 * np.pi * 0.45 * (t - ORBIT_T)) * (t >= ORBIT_T) * (t < LAND_T)
stems = dict(mech=stereo(mech + room), music=stereo(music, wide), fx=stereo(fx, pan=pan))
if args.foley:
    stems['foley'] = foley * F.get('gain', 1.0)
mix = sum(stems.values())
edge = int(0.012 * SR)
fade = np.ones(N); fade[:edge] = np.linspace(0, 1, edge); fade[-edge:] = np.linspace(1, 0, edge)
peak = np.abs(mix).max()
lim = np.tanh(mix / peak * 1.4) / np.tanh(1.4) * fade[:, None]
gain = 10 ** (-2.5 / 20) / np.abs(lim).max()


def write(path, st):
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(st, -1, 1) * 32767).astype('<i2').tobytes())


os.makedirs(os.path.join(WORK, 'stems'), exist_ok=True)
write(os.path.join(WORK, 'sound.wav'), lim * gain)
for k, st in stems.items():
    write(os.path.join(WORK, 'stems', k + '.wav'), st / peak * gain * fade[:, None])
cues = [(PLAY_T, 'start: trigger lands, the object starts running'), (LAND_T, 'orbit lands on the front view'),
        (STOP_T, 'stop: trigger lands again, the object runs down'), (ORBIT_T, 'long orbit begins')]
cues += [(bt, 'flash burst (3-4 images, 3 frames each)') for bt in BURSTS] + [(ct, 'cut') for ct in MAIN_CUTS] + \
        [(bt, 'two-frame white blink') for bt in BLINKS]
with open(os.path.join(WORK, 'cues.csv'), 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['seconds', 'frame', 'event'])
    for tt_, name in sorted(cues):
        w.writerow(['%.3f' % tt_, int(round(tt_ * FPS)), name])
print('SOUND_OK profile=%s%s' % (PROFILE, ' foley=%d samples' % len(used) if used else ''))
