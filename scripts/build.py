"""Build an object's scene from its model file.

    blender -b -P scripts/build.py -- objects/<slug>/model.py <work>/<slug>/scene.blend
"""
import sys, os, runpy, time, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
argv = sys.argv[sys.argv.index('--') + 1:]
model, out = os.path.abspath(argv[0]), os.path.abspath(argv[1])
sys.path.insert(0, os.path.dirname(model))

import rg

t0 = time.time()
try:
    runpy.run_path(model, run_name='__main__')
    info = rg.finish(out)
except Exception:
    traceback.print_exc()
    print('RG_BUILD_FAILED')
    sys.exit(1)
print('RG_BUILD_OK solids=%d size_cm=%s stand=%s movers=%d close=%d time=%.1fs' % (
    info['solids'], info['size_cm'], info['stand'], len(info['movers']), len(info['close']), time.time() - t0))
