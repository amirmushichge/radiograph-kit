"""Radiograph kit: one entry point for people and agents.

    python kit.py doctor                         check Python packages, ffmpeg, Blender and the GPU
    python kit.py new <slug> "<object>"          start a new object: objects/<slug>/model.py and PARTS.md
    python kit.py build [slug]                   run the model in Blender, check every solid
    python kit.py views [slug]                   four flat X-ray views (front, side, top, 3/4) -> views.jpg, ~30 s
    python kit.py stills [slug] [--frames 5,410] six frames of the real film (or the ones you name) -> stills.jpg, ~2 min
    python kit.py estimate [slug] [--quality final]
    python kit.py render [slug] [--quality draft|final] [--social]
    python kit.py sound [slug]                   rebuild only the sound (after a render or stills) -> sound.wav

Your own samples: put objects/<slug>/foley.local.json (or foley.json) next to the model; see
objects/_template/foley.example.json. The sound step lays them on the cut over the code-built sound.

The slug defaults to the one in brief.json. Generated files go to build/<slug>/ (or $RG_WORK/<slug>/),
deliverables to out/<slug>/ (or $RG_OUT/<slug>/).
"""
import os, sys, json, time, shutil, subprocess, glob, re, platform, argparse

ROOT = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
BRIEF = os.path.join(ROOT, 'brief.json')
QUALITY = {'draft': dict(scale=50, samples=4), 'final': dict(scale=100, samples=8)}
STILL_FRAMES = [40, 76, 130, 220, 330, 440]
TOTAL = 480
_print = print


def print(*a, **k):
    k.setdefault('flush', True)
    _print(*a, **k)


def brief():
    return json.load(open(BRIEF, encoding='utf-8')) if os.path.exists(BRIEF) else {}


def save_brief(b):
    json.dump(b, open(BRIEF, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)


def slug_of(a):
    s = a or brief().get('slug')
    if not s:
        raise SystemExit('no object yet: run  python kit.py new <slug> "<object>"')
    if not os.path.exists(os.path.join(ROOT, 'objects', s, 'model.py')):
        raise SystemExit(f'objects/{s}/model.py not found')
    return s


def work(slug):
    d = os.path.join(os.environ.get('RG_WORK') or os.path.join(ROOT, 'build'), slug)
    os.makedirs(d, exist_ok=True)
    return d


def outdir(slug):
    d = os.path.join(os.environ.get('RG_OUT') or os.path.join(ROOT, 'out'), slug)
    os.makedirs(d, exist_ok=True)
    return d


def blender_path():
    cands = [os.environ.get('BLENDER'), shutil.which('blender')]
    sysname = platform.system()
    if sysname == 'Windows':
        cands += sorted(glob.glob(r'C:\Program Files\Blender Foundation\Blender *\blender.exe'), reverse=True)
    elif sysname == 'Darwin':
        cands += ['/Applications/Blender.app/Contents/MacOS/Blender']
    else:
        cands += ['/snap/bin/blender', '/usr/bin/blender', '/usr/local/bin/blender'] + \
                 sorted(glob.glob(os.path.expanduser('~/blender*/blender')), reverse=True)
    for c in cands:
        if c and os.path.exists(c):
            return c
    return None


def blender(args, blend=None, script='film.py', on_line=None):
    b = blender_path()
    if not b:
        raise SystemExit('Blender not found. Install Blender 5.x from blender.org, or set BLENDER to its executable.')
    cmd = [b, '-b'] + ([blend] if blend else []) + ['-P', os.path.join(ROOT, 'scripts', script), '--'] + args
    p = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding='utf-8', errors='replace')
    tail = []
    for line in p.stdout:
        tail = (tail + [line.rstrip()])[-60:]
        if on_line:
            on_line(line.rstrip())
    rc = p.wait()
    if rc != 0 or any('Traceback' in t or 'RG_BUILD_FAILED' in t for t in tail):
        print('\n'.join(tail))
        raise SystemExit('Blender failed')
    return tail


def py(script, *args):
    r = subprocess.run([PY, os.path.join(ROOT, 'scripts', script)] + list(args), cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-3000:], r.stderr[-3000:])
        raise SystemExit(f'{script} failed')
    return r.stdout


def fmt(sec):
    sec = int(sec)
    return f'{sec // 3600}h {sec % 3600 // 60:02d}m' if sec >= 3600 else f'{sec // 60}m {sec % 60:02d}s'


def stamp(slug):
    """Newest change among the model and the kit's scripts: anything older must be rebuilt."""
    files = glob.glob(os.path.join(ROOT, 'objects', slug, '*.py')) + glob.glob(os.path.join(ROOT, 'scripts', '*.py'))
    return max(os.path.getmtime(f) for f in files)


def ensure_scene(slug, force=False):
    w = work(slug)
    blend = os.path.join(w, 'scene.blend')
    if force or not os.path.exists(blend) or os.path.getmtime(blend) < stamp(slug):
        for f in ('track.json', 'calib.json'):
            if os.path.exists(os.path.join(w, f)):
                os.remove(os.path.join(w, f))
        t0 = time.time()
        tail = blender([os.path.join(ROOT, 'objects', slug, 'model.py'), blend], script='build.py')
        ok = [t for t in tail if t.startswith('RG_BUILD_OK')]
        print(ok[0].replace('RG_BUILD_OK', 'built:') if ok else 'built', f'({time.time() - t0:.0f} s)')
    if not os.path.exists(os.path.join(w, 'calib.json')):
        tail = blender(['--calib', '--out', os.path.join(w, 'calib')], blend)
        print(next((t for t in tail if t.startswith('CALIB_OK')), '').replace('CALIB_OK', 'exposure:'))
    if not os.path.exists(os.path.join(w, 'track.json')):
        blender(['--track', '--out', os.path.join(w, 'track.json')], blend)
    return blend


def render_pass(blend, w, rpass, frames, q, label=''):
    t0, n = time.time(), [0]
    total = len(frames_list(frames))

    def on(line):
        if line.startswith('FRAME_DONE'):
            n[0] += 1
            if n[0] % 20 == 0:
                el = time.time() - t0
                print(f'  {label}{rpass} {n[0]}/{total}  {fmt(el)} elapsed, about {fmt(el / n[0] * (total - n[0]))} left')
    for attempt in range(3):          # Blender can crash mid-pass now and then; finished frames are kept, so resume
        try:
            blender(['--pass', rpass, '--frames', frames, '--out', os.path.join(w, rpass), '--scale', str(q['scale']),
                     '--samples', str(q['samples'])], blend, on_line=on)
            break
        except SystemExit:
            if attempt == 2:
                raise
            print(f'  Blender stopped during the {rpass} pass; resuming from the last finished frame')
    return time.time() - t0


def frames_list(s):
    out = []
    for part in s.split(','):
        if '-' in part:
            a, b = part.split('-')
            out += list(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def develop(w, frames, scale, procs=4):
    fl = frames_list(frames)
    chunks = [fl[i::procs] for i in range(procs)]
    ps = [subprocess.Popen([PY, os.path.join(ROOT, 'scripts', 'develop.py'), '--work', w, '--frames', ','.join(map(str, c)),
                            '--scale', str(scale)], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
          for c in chunks if c]
    for p in ps:
        out = p.communicate()[0]
        if p.returncode != 0:
            print(out[-3000:])
            raise SystemExit('develop failed')


def sheet(paths, dest, cols=3, width=360):
    import numpy as np
    import cv2
    ims = []
    for p in paths:
        im = cv2.imread(p)
        ims.append(cv2.resize(im, (width, int(im.shape[0] * width / im.shape[1])), interpolation=cv2.INTER_AREA))
    while len(ims) % cols:
        ims.append(np.zeros_like(ims[0]))
    rows = [np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]
    cv2.imwrite(dest, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])
    return dest


# ---------------------------------------------------------------- commands
def cmd_doctor(a):
    ok = True

    def row(name, good, info, fix=''):
        nonlocal ok
        ok &= good
        print(f"{'OK     ' if good else 'MISSING'}  {name:16s} {info}" + (f'\n         fix: {fix}' if not good and fix else ''))

    row('python', sys.version_info >= (3, 10), platform.python_version(), 'install Python 3.10+ from python.org')
    missing = []
    for mod in ('numpy', 'cv2'):
        try:
            __import__(mod)
        except Exception:
            missing.append(mod)
    row('python packages', not missing, 'all installed' if not missing else 'missing: ' + ', '.join(missing),
        f'{PY} -m pip install -r requirements.txt')
    ff = shutil.which('ffmpeg')
    row('ffmpeg', bool(ff), ff or 'not on PATH',
        {'Windows': 'winget install Gyan.FFmpeg', 'Darwin': 'brew install ffmpeg'}.get(platform.system(), 'sudo apt install ffmpeg'))
    b = blender_path()
    ver = ''
    if b:
        try:
            ver = subprocess.run([b, '-b', '--version'], capture_output=True, text=True, timeout=120).stdout.splitlines()[0]
        except Exception as e:
            ver = f'found but did not start: {e}'
    row('blender', bool(b) and ver.startswith('Blender'), f'{ver} ({b})' if b else 'not found',
        'install Blender 5.x from blender.org (or set BLENDER to its executable)')
    if b and ver.startswith('Blender'):
        m = re.match(r'Blender (\d+)\.(\d+)', ver)
        if m and int(m.group(1)) < 5:
            print('WARN     blender version   tested with Blender 5.2; 4.x may fail on shader sockets. Prefer 5.x.')
        expr = ("import bpy\np=bpy.context.preferences.addons['cycles'].preferences\nfound=[]\n"
                "for k in ('OPTIX','CUDA','HIP','METAL','ONEAPI'):\n"
                "  try:\n    p.compute_device_type=k\n  except TypeError:\n    continue\n"
                "  p.get_devices()\n  found += [k+': '+d.name for d in p.devices if d.type==k]\n"
                "print('GPUS', ' | '.join(found) if found else 'none')")
        out = subprocess.run([b, '-b', '--python-expr', expr], capture_output=True, text=True, timeout=180).stdout
        g = next((l[5:] for l in out.splitlines() if l.startswith('GPUS ')), 'unknown')
        row('gpu', g not in ('none', 'unknown'), g if g != 'none' else 'no GPU backend: renders run on the CPU (much slower)',
            'it still works on CPU; render a draft, or use a machine with an NVIDIA/AMD/Apple GPU')
    wdir = os.environ.get('RG_WORK') or os.path.join(ROOT, 'build')
    os.makedirs(wdir, exist_ok=True)
    free = shutil.disk_usage(wdir).free / 2 ** 30
    row('disk', free > 8, f'{free:.0f} GB free at {wdir} (a final render needs about 6 GB)', 'free some space or set RG_WORK')
    print('\nready' if ok else '\nnot ready: fix the MISSING rows, then run doctor again')


def cmd_new(a):
    slug, name = a.slug, a.name
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,40}', slug):
        raise SystemExit('slug: lowercase latin letters, digits and dashes, e.g. iphone-1')
    d = os.path.join(ROOT, 'objects', slug)
    if os.path.exists(os.path.join(d, 'model.py')):
        print(f'objects/{slug}/model.py already exists; keeping it')
    else:
        os.makedirs(d, exist_ok=True)
        for f in ('model.py', 'PARTS.md'):
            src = open(os.path.join(ROOT, 'objects', '_template', f), encoding='utf-8').read()
            open(os.path.join(d, f), 'w', encoding='utf-8').write(src.replace('{{OBJECT}}', name).replace('{{SLUG}}', slug))
        print(f'created objects/{slug}/model.py and PARTS.md')
    b = brief()
    b.update(object=name, slug=slug)
    save_brief(b)


def cmd_build(a):
    s = slug_of(a.slug)
    ensure_scene(s, force=True)
    info = json.load(open(os.path.join(work(s), 'scene.json')))
    c = json.load(open(os.path.join(work(s), 'calib.json')))
    print(f"solids {info['solids']}, size {info['size_cm']} cm, stand {info['stand']}, moving groups {len(info['groups'])}, "
          f"motions {len(info['movers'])}, close-ups {len(info['close'])}")
    if c['exposure'] < 0.15 or c['exposure'] > 6:
        print(f"WARN  exposure {c['exposure']:.2f}: the object is very {'dense' if c['exposure'] < 1 else 'thin'} overall; "
              'check the densities (see docs/MODELLING.md, step 4)')


def cmd_views(a):
    s = slug_of(a.slug)
    blend = ensure_scene(s)
    w = work(s)
    blender(['--views', '--out', os.path.join(w, 'views')], blend)
    py('develop.py', '--views', os.path.join(w, 'views'))
    print('views:', os.path.join(w, 'views', 'views.jpg'))


def cmd_stills(a):
    s = slug_of(a.slug)
    blend = ensure_scene(s)
    w = work(s)
    frames = [int(x) for x in a.frames.split(',')] if getattr(a, 'frames', None) else STILL_FRAMES
    fr = ','.join(map(str, frames))
    q = QUALITY['final']
    for rp in ('xray', 'accent'):
        for f in frames:                       # stills are always fresh
            p = os.path.join(w, rp, f'{rp}_{f:04d}.png')
            if os.path.exists(p):
                os.remove(p)
        render_pass(blend, w, rp, fr, q)
    py('develop.py', '--work', w, '--stills', fr)
    dest = sheet([os.path.join(w, 'stills', f'still_{f:04d}.jpg') for f in frames], os.path.join(w, 'stills.jpg'))
    print('stills:', dest)


def measure(blend, w, q):
    tmp = os.path.join(w, '_estimate')
    shutil.rmtree(tmp, ignore_errors=True)
    t = {}
    for rp in ('xray', 'accent'):
        t0 = time.time()
        blender(['--pass', rp, '--frames', '0,130,330', '--out', tmp, '--scale', str(q['scale']), '--samples', str(q['samples'])], blend)
        t[rp] = (time.time() - t0)
    shutil.rmtree(tmp, ignore_errors=True)
    # three frames per launch, plus a fixed start-up; scale to 480 frames
    return sum(max(5.0, v) / 3 * TOTAL * 0.85 for v in t.values())


def cmd_estimate(a):
    s = slug_of(a.slug)
    blend = ensure_scene(s)
    est = measure(blend, work(s), QUALITY[a.quality]) + 240 * QUALITY[a.quality]['scale'] / 100
    print(f'estimate for {a.quality}: about {fmt(est)} on this machine (render both passes, develop, sound, encode)')


def mux(w, od, name, scale, social):
    wav = os.path.join(w, 'sound.wav')
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', wav, '-af', 'ebur128', '-f', 'null', '-'],
                       capture_output=True, text=True)
    m = re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)
    lufs = float(m[-1]) if m else -16.0
    gain = -15.0 - lufs
    master_wav = os.path.join(od, f'{name}_sound.wav')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-af', f'volume={gain:.2f}dB,aresample=192000,alimiter=limit=0.79:level=false,aresample=48000',
                    master_wav], check=True)
    frames = os.path.join(w, 'out', 'f_%04d.png')
    tag = 'final' if scale == 1.0 else 'draft'
    master = os.path.join(od, f'{name}_{tag}.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-i', frames, '-i', master_wav, '-c:v', 'libx264',
                    '-crf', '14', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-shortest',
                    '-movflags', '+faststart', master], check=True)
    outs = [master]
    if social:
        soc = os.path.join(od, f'{name}_social.mp4')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', master, '-c:v', 'libx264', '-b:v', '12M', '-maxrate', '14M',
                        '-bufsize', '24M', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k',
                        '-movflags', '+faststart', soc], check=True)
        outs.append(soc)
        for f in (40, 140, 330):
            shutil.copy(os.path.join(w, 'out', f'f_{f:04d}.png'), os.path.join(od, f'{name}_cover_{f:04d}.png'))
    shutil.copy(os.path.join(w, 'cues.csv'), os.path.join(od, f'{name}_cues.csv'))
    return outs, lufs + gain


def foley_of(slug):
    for f in ('foley.local.json', 'foley.json'):
        p = os.path.join(ROOT, 'objects', slug, f)
        if os.path.exists(p):
            return p
    return None


def sound(slug, w):
    fj = foley_of(slug)
    py('sound.py', '--work', w, *(['--foley', fj] if fj else []))


def cmd_sound(a):
    s = slug_of(a.slug)
    w = work(s)
    if not os.path.exists(os.path.join(w, 'track.json')):
        raise SystemExit('no track.json yet: run kit.py stills first')
    sound(s, w)
    print('  ' + os.path.join(w, 'sound.wav'))


def cmd_render(a):
    s = slug_of(a.slug)
    q = QUALITY[a.quality]
    blend = ensure_scene(s)
    w = work(s)
    stamp_f = os.path.join(w, 'render_quality.txt')
    if not os.path.exists(stamp_f) or open(stamp_f).read() != a.quality:     # a different quality: start the passes over
        for rp in ('xray', 'accent', 'out'):
            shutil.rmtree(os.path.join(w, rp), ignore_errors=True)
        open(stamp_f, 'w').write(a.quality)
    t0 = time.time()
    fr = f'0-{TOTAL - 1}'
    for rp in ('xray', 'accent'):
        print(f'rendering the {rp} pass ({a.quality}) ...')
        render_pass(blend, w, rp, fr, q)
    print('developing ...')
    develop(w, fr, q['scale'] / 100)
    print('sound ...')
    sound(s, w)
    name = brief().get('output_name') or f'radiograph_{s}'
    outs, lufs = mux(w, outdir(s), name, q['scale'] / 100, a.social)
    print(f'done in {fmt(time.time() - t0)}:')
    for o in outs:
        print('  ' + o)
    print(f'  sound {lufs:.1f} LUFS, cue sheet next to it')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('doctor')
    p = sp.add_parser('new'); p.add_argument('slug'); p.add_argument('name')
    for c in ('build', 'views', 'stills', 'sound'):
        p = sp.add_parser(c); p.add_argument('slug', nargs='?')
        if c == 'stills':
            p.add_argument('--frames', help='comma-separated frames instead of the six defaults')
    p = sp.add_parser('estimate'); p.add_argument('slug', nargs='?'); p.add_argument('--quality', default='final', choices=QUALITY)
    p = sp.add_parser('render'); p.add_argument('slug', nargs='?'); p.add_argument('--quality', default='draft', choices=QUALITY)
    p.add_argument('--social', action='store_true')
    a = ap.parse_args()
    globals()['cmd_' + a.cmd](a)


if __name__ == '__main__':
    main()
