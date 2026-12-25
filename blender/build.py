"""python3 build.py [--shots 3,4] [--stills .5] [--render a b dir] [--save x.blend]"""
import sys, argparse, time
from lib import *
import shots
ap = argparse.ArgumentParser(); ap.add_argument('--shots', default=''); ap.add_argument('--stills', default=''); ap.add_argument('--out', default='/tmp/out'); ap.add_argument('--save'); ap.add_argument('--res', type=int, default=960); ap.add_argument('--frames', action='store_true'); ap.add_argument('--step', type=int, default=1)
a = ap.parse_args(); bpy.ops.wm.read_factory_settings(use_empty=True); ns = [int(x) for x in a.shots.split(',')] if a.shots else list(range(1, 28)); t = time.time()
for n in ns: getattr(shots, f't{n:02d}')(Shot(n))
finish(ns); print('armado', ns, round(time.time()-t, 1), 's'); sc = bpy.context.scene; r = sc.render
for scr in bpy.data.screens:                 # al abrir: vista de cámara, grises por objeto
    for ar in scr.areas:
        for sp in ar.spaces:
            if sp.type == 'VIEW_3D':
                sp.region_3d.view_perspective = 'CAMERA'; sp.shading.type = 'SOLID'; sp.shading.color_type = 'MATERIAL'; sp.shading.show_cavity = True; sp.shading.background_type = 'WORLD'; sp.overlay.show_overlays = False; sp.clip_end = 9000
if a.save: bpy.context.preferences.filepaths.save_version = 0; sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save), compress=True)
os.makedirs(a.out, exist_ok=True); r.resolution_x, r.resolution_y = a.res, a.res*9//16
def shoot(f, path):
    sc.frame_set(f); sc.camera = next(m.camera for m in sorted(sc.timeline_markers, key=lambda m: -m.frame) if m.frame <= f); r.filepath = path; bpy.ops.render.render(write_still=True)
for n in ns:
    if a.stills:
        for q in map(float, a.stills.split(',')): shoot(min(F0[n]-1, F0[n-1] + round(q*(F0[n]-F0[n-1]))), f'{a.out}/t{n:02d}_{int(q*100):03d}.png')
    if a.frames:
        for f in range(F0[n-1] + -(F0[n-1]-1) % a.step, F0[n], a.step):
            if not os.path.exists(f'{a.out}/f{f:04d}.png'): shoot(f, f'{a.out}/f{f:04d}.png')
print('total', round(time.time()-t, 1))
