"""Turns the deck into what the browser draws: one small binary of shapes, and four layers of light.

  1  blender -b --factory-startup -P scene/bake.py -- geo                       shapes -> assets/deck/deck.bin + deck.json, and scene/tex/web.blend
  2  blender -b scene/tex/web.blend -P scene/bake.py -- light night room 24      light  -> scene/tex/light-night-room.npy   (night|sign|alarm|dawn, room|things, samples)
     blender -b scene/tex/web.blend -P scene/bake.py -- wood                    the desk's colour, without light
  3  blender -b --factory-startup -P scene/bake.py -- finish                    evens out the light, then
     python scene/bake.py                                                      pictures -> assets/deck/*.webp

Big flat things (wall, desk) are photographed square on, so their light is exact and denoised. Everything else that stands still
shares one unwrapped sheet, "things". People, paper, the hologram and the screens move, so the browser lights those itself.
"""
import json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; TEX, OUT = HERE / 'tex', HERE.parent / 'assets/deck'; sys.path.insert(0, str(HERE))
try: import bpy, numpy as np      # Blender brings numpy; plain Python only saves pictures
except ImportError: bpy = None

WALL, WIN = .56, (.72, 1.36, .14, 1.02)
SIZE = {'night': 2048, 'sign': 1024, 'alarm': 1024, 'dawn': 1024}
# room sheet: name, u range, v range (metres), pixels per metre at 2048. The part you look at gets nearly all of it.
RECTS = [('wall', -1.32, .72, 0, 1.06, 900), ('desk', -1.30, 1.30, -.62, .56, 760), ('wall', -2.2, -1.32, 0, 1.06, 150), ('wall', 1.36, 2.2, 0, 1.06, 150), ('wall', -2.2, 2.2, 1.06, 2.0, 105), ('wall', .72, 1.36, 0, .14, 250), ('wall', .72, 1.36, 1.02, 1.06, 250),
         ('desk', -1.95, -1.30, -.80, .56, 110), ('desk', 1.30, 1.95, -.80, .56, 110), ('desk', -1.30, 1.30, -.80, -.62, 160)]
# printed things: width and height in the shared picture
PRINTS = {'resume': (724, 1024), 'keys': (1300, 406), 'id-techdome': (460, 716), 'id-datagrokr': (460, 716), 'id-charusat': (460, 716), 'holo-ring': (512, 512), 'estop': (400, 400), 'note-1': (380, 380), 'note-2': (380, 380), 'note-3': (380, 214), 'medal-sih': (320, 320), 'medal-genai': (320, 320), 'cka': (300, 128)}
PRINTS |= {f'waste-{i}': (180, 256) for i in range(1, 7)}
WOOD = (1.3, .54)      # metres of walnut in the wood picture: four boards, so it repeats on a seam

def pack(sizes, W, gap=4):
    """Put (key, w, h) boxes on a W x W sheet, biggest first, each in the tightest free corner. Returns {key: (x, y, w, h)}."""
    out, free = {}, [(gap, gap, W - gap, W - gap)]
    for k, w, h in sorted(sizes, key=lambda s: (-max(s[1:]), -min(s[1:]))):
        fits = [f for f in free if w + gap <= f[2] and h + gap <= f[3]]; assert fits, f'the sheet is full at {k}'
        f = min(fits, key=lambda f: min(f[2] - w, f[3] - h)); free.remove(f); x, y, fw, fh = f; out[k] = (x, y, w, h); w, h = w + gap, h + gap
        free += [(x + w, y, fw - w, h), (x, y + h, fw, fh - h)] if fw - w < fh - h else [(x + w, y, fw - w, fh), (x, y + h, w, fh - h)]
    return out

def room_layout(): return pack([(i, round((b - a) * d), round((d1 - c) * d)) for i, (_, a, b, c, d1, d) in enumerate(RECTS)], 2048)
def print_layout(): return pack([(k, *s) for k, s in PRINTS.items()], 2048)

MOVES = {'pad_page', 'switch_button', 'beacon_dome', 'coffee_top'}
SKIP = ('wall_', 'floor', 'leg', 'city', 'holo_beam', 'holo_name', 'holo_sub', 'holo_lat', 'holo_lon', 'holo_pin', 'holo_ping', 'holo_arc', 'holo_orbit', 'waste-', 'phones_hid')
PIVOTS = ('het_head', 'arm_wave', 'arm_rest', 'het', 'chair', 'her_head', 'her', 'dog_head', 'dog_tail', 'watchdog')

def geo():
    import clay; clay.Q = .4
    import deck, bmesh; from mathutils import Vector
    deck.build(('night', 'alarm', 'dawn')); bpy.context.view_layer.update(); objs = [o for o in bpy.data.objects if o.type == 'MESH']; base = lambda o: o.name.split('.')[0]
    def pivot(o):
        while o:
            if base(o) in PIVOTS and o.type == 'EMPTY': return o
            o = o.parent
    for o in objs:      # the figures come from a voxel mould: thin them out
        n = sum(len(p.vertices) - 2 for p in o.data.polygons)
        want = 600 + 3400 * min(1, max(o.dimensions))
        if pivot(o) and n > want: m = o.modifiers.new('thin', 'DECIMATE'); m.ratio = want / n
    dep = bpy.context.evaluated_depsgraph_get(); pr = print_layout(); meshes, blob = [], bytearray()

    def look(m):
        """colour, roughness, metalness, picture"""
        kind, a = m.get('kind'), json.loads(m.get('made', '{"args":[]}')); k, a = a, a['args']; col = lambda h: clay.srgb(h)[:3]
        if kind in ('print', 'paper'): return (k.get('gain', a[2] if len(a) > 2 else 1),) * 3 if kind == 'print' else (.8,) * 3, a[1] if len(a) > 1 else .85, 0, a[0]
        if kind == 'relief': return col(a[1]), .3, 1, a[0]
        if kind == 'glass': return col('#aeb9c0'), .15, 0, None
        if kind == 'metal': return col(a[0]), a[1] if len(a) > 1 else k.get('rough', .3), 1, None
        if kind == 'solid': return col(a[0]), a[1] if len(a) > 1 else .5, a[2] if len(a) > 2 else 0, None
        return col(a[0]), k.get('rough', a[1] if len(a) > 1 and a[1] is not None and kind in ('plastic', 'clay') else {'weave': .85, 'speckle': .3}.get(kind, .5)), 0, None

    def corners(o, to, light=None):
        """Every triangle corner of an object: place, normal, picture uv, light uv, colour, roughness and metalness."""
        e = o.evaluated_get(dep); me = e.to_mesh(); me.calc_loop_triangles(); n = len(me.loops); v = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v); vi = np.empty(n, 'i4'); me.loops.foreach_get('vertex_index', vi)
        nn = np.empty(n * 3, 'f4'); me.corner_normals.foreach_get('vector', nn); M = np.array(to @ o.matrix_world); P = v.reshape(-1, 3)[vi] @ M[:3, :3].T + M[:3, 3]; N = nn.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        T = np.zeros(n * 2, 'f4'); L = np.zeros(n * 2, 'f4'); pic = me.uv_layers.get('tex') or next((u for u in me.uv_layers if u.name != 'light'), None)
        if pic: pic.uv.foreach_get('vector', T)
        if light: me.uv_layers['light'].uv.foreach_get('vector', L)
        T, L = T.reshape(-1, 2), L.reshape(-1, 2); C = np.zeros((n, 6), 'f4'); tri = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('loops', tri); tm = np.empty(len(me.loop_triangles), 'i4'); me.loop_triangles.foreach_get('material_index', tm)
        mats = [m for m in me.materials]; lm = np.empty(n, 'i4'); lm[tri] = np.repeat(tm, 3); kinds = np.array([(m.get('kind') or '') for m in mats] or [''])
        for i, m in enumerate(mats):
            q = lm == i
            if not q.any(): continue
            if m.get('kind') == 'glow': c, s = json.loads(m['made'])['args']; C[q] = (*(np.array(clay.srgb(c)[:3])), s / 32, 0, 0); continue
            if m.get('kind') in ('holo', 'walnut', 'plaster', 'screen'): continue
            c, rough, metal, art = look(m); C[q] = (*c, rough, metal, 0)
            if art: x, y, w, h = pr[art]; T[q] = np.stack([(x + .5 + np.clip(T[q, 0], 0, 1) * (w - 1)) / 2048, 1 - (y + .5 + (1 - np.clip(T[q, 1], 0, 1)) * (h - 1)) / 2048], 1); C[q, 5] = 1
        e.to_mesh_clear(); return P, N, T, L, C, tri, kinds[lm] if len(mats) else np.array([''] * n)

    def put(a, dtype):
        """Each column as steps from the row before, low bytes first and high bytes after: gzip then finds the pattern. deck.js adds them up again."""
        nonlocal blob
        a = np.asarray(a).astype('i8').reshape(len(a), -1); size = int(dtype[1]); d = np.diff(a, axis=0, prepend=0).T & ((1 << 8 * size) - 1); at = len(blob)
        for col in d:
            for b in range(size): blob += ((col >> 8 * b) & 255).astype('u1').tobytes()
        return at
    def save(name, P, N, T, L, C, tri, extra=None, **info):
        """Round everything to whole numbers, drop repeated corners, and append to the binary."""
        lo, span = P.min(0), max(float((P.max(0) - P.min(0)).max()), 1e-6); p = np.round((P - lo) / span * 65535).astype('i8'); nn = np.round(N * 127).astype('i8'); wrap = info.pop('wrap', 1.0)
        rows = np.concatenate([p, nn, np.round(np.clip(T / wrap, 0, 1) * 65535).astype('i8'), np.round(np.clip(L, 0, 1) * 65535).astype('i8'), np.round(np.clip(np.concatenate([np.sqrt(np.clip(C[:, :3], 0, 1)), C[:, 3:]], 1), 0, 1) * 255).astype('i8')], 1)
        used = np.unique(tri); back = np.zeros(len(P), 'i8'); u, inv = np.unique(rows[used], axis=0, return_inverse=True); inv = inv.reshape(-1); back[used] = inv; t = back[tri].reshape(-1, 3); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
        first = np.full(len(u), 1 << 40); np.minimum.at(first, t.reshape(-1), np.arange(t.size)); order = np.argsort(first, kind='stable'); rank = np.empty(len(u), 'i8'); rank[order] = np.arange(len(u)); u = u[order]; t = rank[t]      # corners in the order they are drawn: packs smaller, draws faster
        keep = int((first < 1 << 40).sum()); u = u[:keep]
        m = {'name': name, 'verts': keep, 'tris': len(t), 'lo': [round(float(x), 6) for x in lo], 'span': span, 'wrap': wrap, 'position': put(u[:, :3], 'u2'), 'normal': put(u[:, 3:6], 'i1'), 'uv': put(u[:, 6:8], 'u2'), 'uv1': put(u[:, 8:10], 'u2'), 'color': put(u[:, 10:13], 'u1'), 'kind': put(u[:, 13:16], 'u1'), 'index': put(t.reshape(-1, 1), 'u4'), **info}
        meshes.append(m); print(f'GEO {name}: {keep} corners, {len(t)} triangles')
    def stack(items):
        n = 0; parts = [[] for _ in range(7)]
        for it in items:
            for k, a in enumerate(it): parts[k].append(a + n if k == 5 else a)
            n += len(it[0])
        return [np.concatenate(p) for p in parts]
    from mathutils import Matrix; I = Matrix()

    # ---- moving things, each round its own pivot
    groups = {}
    for o in objs:
        p = pivot(o)
        if p: groups.setdefault(base(p), []).append(o)
    for name, members in groups.items():
        p = bpy.data.objects[name]; P, N, T, L, C, tri, kind = stack([corners(o, p.matrix_world.inverted()) for o in members]); C[kind == 'glow', 5] = 1; up = pivot(p.parent) if p.parent else None; m = (up.matrix_world.inverted() if up else I) @ p.matrix_world
        save(name, P, N, T, L, C, tri, clay=True, parent=base(up) if up else None, matrix=[round(m[r][c], 6) for c in range(4) for r in range(4)])
    # ---- paper: the same corners in two shapes
    nodes = {}; mat = lambda o: [round(o.matrix_world[r][c], 6) for c in range(4) for r in range(4)]
    for i, (x, y, turn) in enumerate(deck.WASTE, 1):
        flat, ball, nx, ny = clay.crumple(.148, .21, .0325, 40 + i); f, b = np.array(flat, 'f4'), np.array(ball, 'f4'); o = bpy.data.objects[f'waste-{i}']; nodes[f'waste-{i}'] = {'matrix': mat(o), 'open': i == 4, 'nx': nx, 'ny': ny, 'flat': put(np.round(f / .15 * 32767), 'i2'), 'ball': put(np.round(b / .15 * 32767), 'i2'), 'print': [v / 2048 for v in pr[f'waste-{i}']]}
    for n in ('pad_page', 'screen_live_screen', 'screen_lab_screen', 'screen_ship_screen', 'city', 'switch_button', 'beacon_dome', 'coffee_top', 'hologram', 'scratchpad', 'switch', 'lamp_head', 'beacon'):
        o = bpy.data.objects[n]; nodes[n] = {'matrix': mat(o)}
        if o.type == 'MESH': v = np.array([q.co for q in o.data.vertices]); nodes[n]['size'] = [round(float(x), 5) for x in v.max(0) - v.min(0)]
    for n in ('switch_button', 'beacon_dome', 'coffee_top'): o = bpy.data.objects[n]; save(n, *corners(o, o.matrix_world.inverted())[:6], matrix=mat(o))
    # what you can click, as plain boxes: x, y, z ranges
    kids = lambda o: [o] + [k for c in o.children for k in kids(c)]; hits = {}
    for n in ('screen_live', 'screen_lab', 'screen_ship', 'het', 'her', 'watchdog', 'keyboard', 'switch', 'hologram', 'servers', 'coffee', 'scratchpad', 'resume', 'id_rail', 'medal_rail', 'sign', 'note_1', 'note_2', 'note_3', 'window', 'lamp_head') + tuple(f'waste-{i}' for i in range(1, 7)):
        v = np.array([k.matrix_world @ Vector(c) for k in kids(bpy.data.objects[n]) if k.type == 'MESH' and k.name != 'city' for c in k.bound_box]); hits[n] = [round(float(x), 4) for x in (*v.min(0), *v.max(0))]

    # ---- still things: join them, unwrap them together, and give small ones more of the sheet
    still = [o for o in objs if not pivot(o) and base(o) not in MOVES and not o.name.startswith(SKIP) and not o.name.endswith('_screen')]; copies = []
    glow_objs = [o for o in still if any(m.get('kind') == 'glow' for m in o.data.materials)]; lit = [o for o in still if o not in glow_objs]
    if glow_objs: save('glow', *stack([corners(o, I) for o in glow_objs])[:6])
    for o in lit:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dep), depsgraph=dep); me.transform(o.matrix_world); d = max(o.dimensions)
        for u in list(me.uv_layers)[:-1]: me.uv_layers.remove(u)
        if me.uv_layers: me.uv_layers[0].name = 'tex'
        else: me.uv_layers.new(name='tex')
        if o.name == 'desk':
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z > .9 or f.normal.z < -.5 or f.normal.y > .5], context='FACES'); bm.to_mesh(me); bm.free()
        if any(m.get('kind') == 'walnut' for m in me.materials):
            q = me.uv_layers['tex'].uv
            for l in me.loops: c = me.vertices[l.vertex_index].co; q[l.index].vector = ((c.x + 2.6) / WOOD[0], (c.y + c.z + 1.08) / WOOD[1])
        a = me.attributes.new('boost', 'FLOAT', 'POINT'); a.data.foreach_set('value', [{'desk': .12, 'mat': 1.0, 'keycaps': 1.5, 'frame': .5, 'sill': .5, 'leaf': .4, 'pot': .4, 'grommet_hole': .3}.get(base(o), min(2.4, max(.55, (.1 / max(d, .004)) ** .42)))] * len(me.vertices))
        c = bpy.data.objects.new('w', me); bpy.context.collection.objects.link(c); copies.append(c)
    bpy.ops.object.select_all(action='DESELECT')
    for c in copies: c.select_set(True)
    t = bpy.context.view_layer.objects.active = copies[0]; bpy.ops.object.join(); t.name = 'things'; me = t.data; me.uv_layers.new(name='light'); me.uv_layers.active = me.uv_layers['light']
    # Faces that point away from everywhere the camera can be, or lie flat on the desk, still cast shadows, but they get no room on the sheet and never reach the browser.
    looks = np.array([(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)) for a in np.radians(np.arange(-88, 89, 8)) for e in np.radians(np.arange(-14, 91, 8))], 'f4'); nf = len(me.polygons)
    fn, fc = np.empty(nf * 3, 'f4'), np.empty(nf * 3, 'f4'); me.polygons.foreach_get('normal', fn); me.polygons.foreach_get('center', fc); fn, fc = fn.reshape(-1, 3), fc.reshape(-1, 3)
    seen = ((fn @ looks.T).max(1) > .02) & ~((fn[:, 2] < -.7) & (fc[:, 2] < .012)); print(f'GEO {int((~seen).sum())} of {nf} faces can never be seen')
    n = len(me.vertices); P = np.empty(n * 3, 'f4'); me.vertices.foreach_get('co', P); k = np.empty(n, 'f4'); me.attributes['boost'].data.foreach_get('value', k); me.vertices.foreach_set('co', (P.reshape(-1, 3) * k[:, None]).reshape(-1)); me.update()
    me.polygons.foreach_set('select', seen); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE'); bpy.ops.object.mode_set(mode='OBJECT'); me.polygons.foreach_set('select', seen); bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(75), island_margin=.0011, margin_method='FRACTION', scale_to_bounds=False, correct_aspect=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    me.vertices.foreach_set('co', P); me.update(); dep = bpy.context.evaluated_depsgraph_get()
    uv = np.empty(len(me.loops) * 2, 'f4'); me.uv_layers['light'].uv.foreach_get('vector', uv); uv = uv.reshape(-1, 2); hide = np.repeat(~seen, [p.loop_total for p in me.polygons]); uv[hide] = -1
    me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('loops', T); q = uv[T].reshape(-1, 3, 2); e, f = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; used = float(np.abs(e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]).sum() / 2); print(f'GEO light sheet is {used:.0%} full'); assert used > .25, 'the light sheet is mostly empty'
    me.uv_layers['light'].uv.foreach_set('vector', uv.reshape(-1)); print('GEO light sheet used to', uv.max(0))
    P, N, T, L, C, tri, kind = corners(t, I, light=True); shown = L[tri][:, 0] >= 0; tri = tri[shown]; tk = kind[tri].reshape(-1, 3)[:, 0]; wood = np.repeat(tk == 'walnut', 3)
    save('things', P, N, T, L, C, tri[~wood]); save('wood', P, N, T, L, C, tri[wood], wrap=4.0)

    # ---- the room: plain rectangles
    lay = room_layout(); W = {'wall': [], 'desk': []}
    for i, (n, a, b, c, d, _) in enumerate(RECTS):
        x, y, w, h = lay[i]; g = 24 if w > 800 else 4; q = [(u / g, v / g) for v in range(g + 1) for u in range(g + 1)]; uvs = np.array(q, 'f4'); X, Y = a + (b - a) * uvs[:, 0], c + (d - c) * uvs[:, 1]; one = np.ones_like(X)
        P = np.stack([X, one * WALL, Y] if n == 'wall' else [X, Y, one * 0], 1).astype('f4'); N = np.tile(np.array([[0, -1, 0]] if n == 'wall' else [[0, 0, 1]], 'f4'), (len(X), 1)); L = np.stack([(x + uvs[:, 0] * w) / 2048, 1 - (y + (1 - uvs[:, 1]) * h) / 2048], 1); T = np.stack([(X + 2.6) / WOOD[0], (Y + 1.08) / WOOD[1]], 1)
        s = g + 1; tri = np.array([t for v in range(g) for u in range(g) for t in (v * s + u, v * s + u + 1, v * s + u + s + 1, v * s + u, v * s + u + s + 1, v * s + u + s)]); C = np.zeros((len(X), 6), 'f4'); C[:, :4] = (*clay.srgb('#234055')[:3], .86) if n == 'wall' else (1, 1, 1, .42); W[n].append((P, N, T, L, C, tri, np.array([''] * len(X))))
    save('wall', *stack(W['wall'])[:6]); save('desk', *stack(W['desk'])[:6], wrap=4.0)
    for o in lit:
        if o.name != 'desk': bpy.data.objects.remove(o)      # "things" stands in for them now
    TEX.mkdir(exist_ok=True); OUT.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(TEX / 'web.blend'), compress=False)
    (OUT / 'deck.bin').write_bytes(blob); (OUT / 'deck.json').write_text(json.dumps({'meshes': meshes, 'nodes': nodes, 'hits': hits, 'lights': {o.name: [round(x, 4) for x in o.location] for o in bpy.data.objects if o.type == 'LIGHT'}}, separators=(',', ':')))
    print(f'GEO {len(blob) / 1e6:.2f} MB, {sum(m["tris"] for m in meshes)} triangles')

def prepare(layer):
    """Leave only this layer's light on."""
    s = bpy.context.scene; night = layer == 'night'; names = {'night': ('key', 'moon', 'fill', 'bounce', 'rack_light', 'holo_light'), 'alarm': ('alarm_',), 'dawn': ('dawn_',)}.get(layer, ('no lamps',))
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT' and not o.name.startswith(names)]: bpy.data.objects.remove(o)
    if not night:
        for w in bpy.data.worlds: w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
        for m in bpy.data.materials:
            for n in m.node_tree.nodes if m.node_tree else ():
                if n.type == 'BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value = 0
                if n.type == 'EMISSION': n.inputs['Strength'].default_value = 0
    # the glow behind the logo has a layer to itself, in white: deck.js colours it green, orange or red
    halo = bpy.data.objects['sign_halo'].data.materials[0].node_tree.nodes['Principled BSDF'].inputs; halo['Emission Color'].default_value, halo['Emission Strength'].default_value = (1, 1, 1, 1), 9 if layer == 'sign' else 0
    s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.max_bounces = 6; c.diffuse_bounces = 3; c.transparent_max_bounces = 16; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 5; s.render.threads_mode = 'FIXED'; s.render.threads = 6; return s, c

def pixels(path):
    im = bpy.data.images.load(str(path), check_existing=False); im.colorspace_settings.name = 'Non-Color'; a = np.empty(im.size[0] * im.size[1] * 4, 'f4'); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)[::-1, :, :3]      # top row first

def shoot(s, target, a, b, c, d, flat, ppm, name):
    """Photograph a rectangle of one flat object, square on, with nothing else in the way."""
    cam = bpy.data.objects.get('flat') or bpy.data.objects.new('flat', bpy.data.cameras.new('flat'))
    if cam.name not in s.collection.objects: s.collection.objects.link(cam)
    cam.data.type = 'ORTHO'; w, h = b - a, d - c; cam.data.ortho_scale = max(w, h); cam.location = ((a + b) / 2, WALL - 3, (c + d) / 2) if flat == 'wall' else ((a + b) / 2, (c + d) / 2, 3); cam.rotation_euler = (math.pi / 2, 0, 0) if flat == 'wall' else (0, 0, 0); s.camera = cam
    s.render.resolution_x, s.render.resolution_y = max(4, round(w * ppm)), max(4, round(h * ppm)); s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_mode = 'RGB'; s.render.image_settings.color_depth = '16'; s.render.filepath = str(TEX / f'_{name}.exr')
    for o in bpy.data.objects:
        if o.type == 'MESH': o.visible_camera = o.name.startswith(target)
    bpy.ops.render.render(write_still=True); q = pixels(TEX / f'_{name}.exr'); (TEX / f'_{name}.exr').unlink(); return q

def light(layer, sheet, samples):
    s, c = prepare(layer); size = SIZE[layer]; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; tag = f'{layer}-{sheet}'
    if sheet == 'room':
        c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        for m in [m for m in bpy.data.materials if m.get('kind') in ('plaster', 'walnut')]:      # to the camera they are plain white, to every other ray themselves
            n, l = m.node_tree.nodes, m.node_tree.links; out = n['Material Output']; mix, path, white = n.new('ShaderNodeMixShader'), n.new('ShaderNodeLightPath'), n.new('ShaderNodeBsdfDiffuse'); white.inputs[0].default_value = (1, 1, 1, 1); old = out.inputs['Surface'].links[0].from_socket
            l.new(path.outputs['Is Camera Ray'], mix.inputs[0]); l.new(old, mix.inputs[1]); l.new(white.outputs[0], mix.inputs[2]); l.new(mix.outputs[0], out.inputs['Surface'])
        img = np.zeros((size, size, 3), 'f4'); lay = room_layout(); k = size / 2048
        for i, (n, a, b, z0, z1, ppm) in enumerate(RECTS):
            x, y, w, h = lay[i]; q = shoot(s, 'wall_' if n == 'wall' else 'desk', a, b, z0, z1, n, ppm * k, tag); X, Y = round(x * k), round(y * k); H, Wd = q.shape[:2]; pad = np.pad(q, ((2, 2), (2, 2), (0, 0)), 'edge'); y0, x0 = max(0, Y - 2), max(0, X - 2); part = pad[y0 - Y + 2:, x0 - X + 2:][:size - y0, :size - x0]; img[y0:y0 + part.shape[0], x0:x0 + part.shape[1]] = part
    else:
        t = bpy.data.objects['things']; im = bpy.data.images.new('bake', size, size, alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; im.generated_color = (0, 0, 0, 0)
        for m in t.data.materials:
            n = m.node_tree.nodes; i = n.new('ShaderNodeTexImage'); i.image = im; n.active = i
            for b in n:
                if b.type == 'BSDF_PRINCIPLED':
                    for q in ('Metallic', 'Transmission Weight', 'Coat Weight'): b.inputs[q].default_value = 0
                    if not b.inputs['Base Color'].is_linked: b.inputs['Base Color'].default_value = tuple(max(x, .03) for x in b.inputs['Base Color'].default_value)
        bpy.ops.object.select_all(action='DESELECT'); t.select_set(True); bpy.context.view_layer.objects.active = t; t.data.uv_layers.active = t.data.uv_layers['light']; c.use_denoising = False
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=0, use_clear=True, uv_layer='light'); a = np.empty(size * size * 4, 'f4'); im.pixels.foreach_get(a); a = a.reshape(size, size, 4)[::-1]; img = np.concatenate([a[..., :3], a[..., 3:]], 2)
    np.save(TEX / f'light-{tag}.npy', img.astype('f2')); print('LIGHT', tag, img.shape, 'mean', img[..., :3].mean().round(4), 'max', img[..., :3].max().round(2))

def wood():
    """The walnut's own colour: light switched off, colour glowing."""
    s, c = prepare('alarm'); c.samples = 24; c.use_denoising = False; c.max_bounces = 0
    m = next(m for m in bpy.data.materials if m.get('kind') == 'walnut' and json.loads(m['made']) == {'args': []}); n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; e = n.new('ShaderNodeEmission'); l.new(b.inputs['Base Color'].links[0].from_socket, e.inputs[0]); l.new(e.outputs[0], n['Material Output'].inputs['Surface'])
    q = shoot(s, 'desk', -1.3, 0, -.54, 0, 'desk', 2048 / 1.3, 'wood'); np.save(TEX / 'wood.npy', q.astype('f2')); print('WOOD', q.shape, q.mean((0, 1)))

def denoise(a):
    """The things sheet comes straight from the ray tracer. Fill the gaps between its islands, let Blender's denoiser clean the whole sheet, then fill the gaps again."""
    img, on = np.nan_to_num(a[..., :3].astype('f4')), a[..., 3] > .5; h, w = on.shape
    def shift(x, dy, dx): return np.roll(np.roll(x, dy, 0), dx, 1)
    def fill(v, on, n):
        for _ in range(n):
            top, wt = np.zeros_like(v), np.zeros(on.shape, 'f4')
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)): q = shift(on, dy, dx).astype('f4'); top += shift(v, dy, dx) * q[..., None]; wt += q
            new = ~on & (wt > 0); v[new] = top[new] / wt[new][..., None]; on = on | new
        return v, on
    v, full = fill(img.copy(), on, 6); v[~full] = v[full].mean(0)
    src = bpy.data.images.new('noisy', w, h, float_buffer=True, alpha=True); src.colorspace_settings.name = 'Linear Rec.709'; src.pixels.foreach_set(np.concatenate([v, np.ones((h, w, 1), 'f4')], 2)[::-1].reshape(-1)); src.filepath_raw = str(TEX / '_noisy.exr'); src.file_format = 'OPEN_EXR'; src.save()
    s = bpy.context.scene; g = bpy.data.node_groups.new('clean', 'CompositorNodeTree'); s.compositing_node_group = g; g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); im = g.nodes.new('CompositorNodeImage'); im.image = bpy.data.images.load(str(TEX / '_noisy.exr')); d = g.nodes.new('CompositorNodeDenoise'); out = g.nodes.new('NodeGroupOutput'); g.links.new(im.outputs['Image'], d.inputs['Image']); g.links.new(d.outputs['Image'], out.inputs[0])
    if not s.camera: s.camera = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(s.camera)
    s.render.engine = 'CYCLES'; s.cycles.samples = 1; s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100; s.view_settings.view_transform = 'Raw'; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '32'; s.render.filepath = str(TEX / '_clean.exr'); bpy.ops.render.render(write_still=True); c = pixels(TEX / '_clean.exr')
    assert abs(c[on].mean() / max(v[on].mean(), 1e-6) - 1) < .08, 'the denoiser changed how bright the sheet is'
    for f in ('_noisy.exr', '_clean.exr'): (TEX / f).unlink()
    v, full = fill(np.clip(c, 0, None), on, 5); v[~full] = v[full].mean(0); return v

def finish():
    """Light, squeezed into 8 bits. The scale of each sheet goes into deck.json."""
    j = json.loads((OUT / 'deck.json').read_text()); tops = j.get('tops', {})
    def png(x, name): h, w = x.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=False); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.concatenate([np.clip(x, 0, 1), np.ones((h, w, 1))], 2)[::-1].astype('f4').reshape(-1)); im.filepath_raw = str(TEX / f'{name}.png'); im.file_format = 'PNG'; im.save()
    for f in sorted(TEX.glob('light-*.npy')): a = np.load(f).astype('f4'); a = denoise(a) if 'things' in f.name else a; top = float(np.percentile(a.max(2), 99.9)); tops[f.stem[6:]] = round(top, 4); png(np.clip(a / top, 0, 1) ** (1 / 2.2), f.stem); print('FINISH', f.stem, round(top, 3))
    if (TEX / 'wood.npy').exists(): x = np.clip(np.load(TEX / 'wood.npy').astype('f4'), 0, 1); png(np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055), 'wood')
    j['tops'] = tops; (OUT / 'deck.json').write_text(json.dumps(j, separators=(',', ':')))

def encode():
    from PIL import Image, ImageChops, ImageFilter
    total = 0
    def out(im, name, q=86):
        nonlocal total
        im.convert('RGB').save(OUT / name, 'WEBP', quality=q, method=6); n = (OUT / name).stat().st_size; total += n; print(f'{name:22} {im.size[0]}x{im.size[1]} {n / 1024:.0f} KB')
    for f in sorted(TEX.glob('light-*.png')):
        im = Image.open(f); out(im, f.stem + '.webp', 90)
        if 'night' in f.name: out(im.resize((512, 512), Image.LANCZOS), f.stem + '-lo.webp', 80)
    if (TEX / 'wood.png').exists(): out(Image.open(TEX / 'wood.png'), 'wood.webp', 82)
    sheet = Image.new('RGB', (2048, 2048), '#fff')
    for k, (x, y, w, h) in print_layout().items():
        im = Image.open(TEX / f'{k}.png').convert('RGB').resize((w, h), Image.LANCZOS)
        if k.startswith('medal'):      # struck metal: light the relief from the lamp's side, and leave tarnish in the low parts
            z = im.convert('L').filter(ImageFilter.GaussianBlur(.8)); edge = z.filter(ImageFilter.Kernel((3, 3), (-1, -1, 0, -1, 0, 1, 0, 1, 1), 1.6, 128)); im = Image.merge('RGB', (ImageChops.add(z.point(lambda v: 120 + min(v, 150) * .6), edge, 1, -128),) * 3)
        sheet.paste(im, (x, y))
    out(sheet, 'prints.webp', 88); out(Image.open(TEX / 'city.png').resize((1024, round(1024 * 1.65 / 1.35)), Image.LANCZOS), 'city.webp', 86)
    for k in range(1, 11): out(Image.open(TEX / f'pad-{k}.png').resize((1200, 864), Image.LANCZOS), f'pad-{k}.webp', 80)
    for k in range(1, 7): out(Image.open(TEX / f'waste-{k}.png').resize((722, 1024), Image.LANCZOS), f'waste-{k}.webp', 80)
    print(f'total {total / 1e6:.2f} MB')

if __name__ == '__main__':
    room_layout(); print_layout(); a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if not bpy: encode()
    elif a[0] == 'geo': geo()
    elif a[0] == 'wood': wood()
    elif a[0] == 'finish': finish()
    else: light(a[1], a[2], int(a[3]))
