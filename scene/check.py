"""Fails if two things on the deck pass through each other, sink into the desk, or hide each other from the first view.
  blender -b --factory-startup -P scene/check.py"""
import sys
from itertools import combinations
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, deck
from mathutils.bvhtree import BVHTree

deck.build()
def thing(o):   # a thing is a whole object, however many parts it is made of
    while o.parent: o = o.parent
    n = o.name.split('.')[0]; return {'rug_edge': 'rug', 'mat_edge': 'mat', 'pencil': 'pencil', 'wall_left': 'wall', 'wall_right': 'wall', 'wall_under': 'wall', 'wall_over': 'wall'}.get(n, 'lamp' if n.startswith(('lamp', 'bulb')) else 'keyboard cable' if n.startswith('kb_') and n != 'kb_case' else o.name if 'cable' in n or 'grommet' in n else n)
dep = bpy.context.evaluated_depsgraph_get(); parts = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or any(m and m.get('kind') == 'holo' for m in o.data.materials) or o.name.startswith(('floor', 'leg')): continue
    e = o.evaluated_get(dep); me = e.to_mesh(); v, f = parts.setdefault(thing(o), ([], [])); n = len(v); v += [o.matrix_world @ p.co for p in me.vertices]; f += [[n + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
box = {k: [(min(p[a] for p in v), max(p[a] for p in v)) for a in range(3)] for k, (v, _) in parts.items()}; tree = {k: BVHTree.FromPolygons(v, f) for k, (v, f) in parts.items()}
# allowed: things that are plugged in, stand on, or hang from each other
OK = {frozenset(x) for x in (('het', 'chair'), ('her', 'books'), ('keyboard', 'keyboard cable'), ('window', 'wall'))}
bad = []
for a, b in combinations(sorted(parts), 2):
    if any(box[a][i][1] < box[b][i][0] - 1e-4 or box[b][i][1] < box[a][i][0] - 1e-4 for i in range(3)) or frozenset((a, b)) in OK: continue
    if 'grommet' in a + b or 'desk' in (a, b) or 'wall' in (a, b): continue          # sockets, and the surfaces everything rests on
    if 'cable' in a + b and any(k.startswith(('screen_', 'servers', 'hologram', 'switch', 'lamp')) for k in (a, b)):
        cab, dev = (a, b) if 'cable' in a else (b, a)
        if {'monitor_cable': 'screen', 'switch_cable': 'switch', 'holo_cable': 'hologram', 'rack_cable': 'servers', 'lamp_cable': 'lamp'}.get(cab.split('.')[0], '?') in dev: continue
    hits = tree[a].overlap(tree[b])
    if hits: bad.append(f'{a} and {b} overlap ({len(hits)} faces)')
low = [f'{k} sinks {-box[k][2][0] * 1000:.1f} mm into the desk' for k in parts if k not in ('desk', 'wall', 'window') and 'cable' not in k and 'grommet' not in k and box[k][2][0] < -.0012]
# from the first view, no exhibit may hide another or run off the picture
from bpy_extras.object_utils import world_to_camera_view as see
deck.camera('hero'); s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = 1600, 900; bpy.context.view_layer.update(); view = {}
for k, (v, _) in parts.items():
    if k.startswith('screen_'): v = [bpy.data.objects[k + '_shell'].matrix_world @ p.co for p in bpy.data.objects[k + '_shell'].data.vertices]      # the panel, not its stand
    if k in ('screen_live', 'screen_lab', 'screen_ship', 'het', 'her', 'watchdog', 'keyboard', 'mouse', 'switch', 'hologram', 'servers', 'coffee', 'scratchpad', 'resume', 'sign', 'id_rail', 'medal_rail') or k.startswith(('waste', 'note')): q = [see(s, s.camera, p) for p in v[::3]]; view[k] = (min(p.x for p in q), max(p.x for p in q), min(p.y for p in q), max(p.y for p in q), [(p.x * 1600, p.y * 900) for p in q])
from mathutils.geometry import convex_hull_2d
def outline(k): q = view[k][4]; return [q[i] for i in convex_hull_2d(q)]
def covered(a, b):
    """How many pixels two outlines push into each other: the shortest way to pull them apart."""
    a, b, best = outline(a), outline(b), 1e9
    for h in (a, b):
        for p, q in zip(h, h[1:] + h[:1]):
            n = (q[1] - p[1], p[0] - q[0]); l = (n[0] ** 2 + n[1] ** 2) ** .5
            if l > 1e-6: A, B = [[(x * n[0] + y * n[1]) / l for x, y in h2] for h2 in (a, b)]; best = min(best, min(max(A), max(B)) - max(min(A), min(B)))
    return best
hide = [f'{a} and {b} cover each other in the first view ({px:.0f} px)' for a, b in combinations(sorted(view), 2) for px in [covered(a, b)] if px > 2]
hide += [f'{k} runs off the picture' for k, (a, b, c, d, _) in view.items() if a < 0 or b > 1 or c < 0 or d > 1]
low += hide
print(f'CHECK {len(parts)} things:', 'nothing overlaps' if not bad + low else '')
for x in bad + low: print('CHECK  ', x)
sys.exit(bool(bad + low))
