"""Materials and shapes for the HetOps deck: real surfaces with true edges, and hand-pressed clay for the figures."""
import json, math, random
import bpy, bmesh
from mathutils import Vector, Matrix, noise

TAU = math.tau
rng = random.Random(7)
Q = 1.0      # fineness of curves: 1 for stills, less for the browser (scene/bake.py)
few = lambda n, least: n if Q == 1 else max(min(n, least), round(n * Q))

# ---------- materials ----------
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)

_mats = {}
def clay(color, rough=.66, sss=.1, print_=0, lump=1.0, scale=1.0, coat=.04):
    """Plasticine: soft lumps, patches of fingerprint ridges, slight colour drift."""
    key = (color, rough, sss, print_, lump, scale, coat)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new('clay_' + color.strip('#')); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    b.inputs['Subsurface Weight'].default_value = sss
    b.inputs['Subsurface Radius'].default_value = tuple(x / scale for x in (.06, .03, .02))
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .45
    geo = n.new('ShaderNodeNewGeometry')
    def noise_tex(s, detail=2):
        t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = s * scale; t.inputs['Detail'].default_value = detail
        l.new(geo.outputs['Position'], t.inputs['Vector']); return t
    drift = noise_tex(2.2); hue = n.new('ShaderNodeMix'); hue.data_type = 'RGBA'
    c = srgb(color)
    hue.inputs['A'].default_value = tuple(x * .84 for x in c[:3]) + (1,)
    hue.inputs['B'].default_value = tuple(min(1, x * 1.14) for x in c[:3]) + (1,)
    l.new(drift.outputs['Fac'], hue.inputs['Factor']); l.new(hue.outputs['Result'], b.inputs['Base Color'])
    dents = noise_tex(5.5, 0); lumps = noise_tex(15, 2); grain = noise_tex(110, 3); mask = noise_tex(6, 1)
    ridges = n.new('ShaderNodeTexWave'); ridges.wave_type = 'RINGS'
    ridges.inputs['Scale'].default_value = 26 * scale; ridges.inputs['Distortion'].default_value = 9
    ridges.inputs['Detail'].default_value = 1; ridges.inputs['Detail Scale'].default_value = .35
    l.new(geo.outputs['Position'], ridges.inputs['Vector'])
    patch = n.new('ShaderNodeMapRange'); patch.inputs['From Min'].default_value = .5; patch.inputs['From Max'].default_value = .6
    l.new(mask.outputs['Fac'], patch.inputs['Value'])
    prev = None
    for src, strength, dist, fac in ((dents, .16 * lump, .05, None), (lumps, .12 * lump, .015, None), (ridges, .5 * print_, .003, patch), (grain, .1, .003, None)):
        if strength <= 0: continue
        bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = strength; bump.inputs['Distance'].default_value = dist / scale
        l.new(src.outputs['Fac'], bump.inputs['Height'])
        if fac:
            k = n.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = strength
            l.new(fac.outputs['Result'], k.inputs[0]); l.new(k.outputs[0], bump.inputs['Strength'])
        if prev: l.new(prev.outputs['Normal'], bump.inputs['Normal'])
        prev = bump
    l.new(prev.outputs['Normal'], b.inputs['Normal'])
    _mats[key] = tag(m, 'clay', color, rough); return m

def solid(color, rough=.5, metal=0, coat=0, grain=0, gscale=300):
    """Paint, metal, ceramic, cloth."""
    key = ('solid', color, rough, metal, coat, grain, gscale)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new('solid_' + color.strip('#')); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = srgb(color); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .12
    if grain:
        g = n.new('ShaderNodeNewGeometry'); t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = gscale; t.inputs['Detail'].default_value = 3; l.new(g.outputs['Position'], t.inputs['Vector'])
        k = n.new('ShaderNodeBump'); k.inputs['Strength'].default_value = grain; k.inputs['Distance'].default_value = .004; l.new(t.outputs['Fac'], k.inputs['Height']); l.new(k.outputs['Normal'], b.inputs['Normal'])
    _mats[key] = tag(m, 'solid', color, rough, metal); return m

def wood(dark, light, rough=.42, along=(1.1, 15, 15), vary=.0):
    key = ('wood', dark, light, rough, along, vary)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new('wood'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']
    g = n.new('ShaderNodeNewGeometry'); info = n.new('ShaderNodeObjectInfo'); off = n.new('ShaderNodeVectorMath'); off.operation = 'ADD'
    mul = n.new('ShaderNodeVectorMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = along
    spread = n.new('ShaderNodeMath'); spread.operation = 'MULTIPLY'; spread.inputs[1].default_value = 40 if vary else 0
    l.new(info.outputs['Random'], spread.inputs[0]); l.new(g.outputs['Position'], mul.inputs[0]); l.new(mul.outputs[0], off.inputs[0]); l.new(spread.outputs[0], off.inputs[1])
    a = n.new('ShaderNodeTexNoise'); a.inputs['Scale'].default_value = 1.0; a.inputs['Detail'].default_value = 5; a.inputs['Distortion'].default_value = .7; l.new(off.outputs[0], a.inputs['Vector'])
    f = n.new('ShaderNodeTexNoise'); f.inputs['Scale'].default_value = 7; f.inputs['Detail'].default_value = 2; l.new(off.outputs[0], f.inputs['Vector'])
    mixf = n.new('ShaderNodeMix'); mixf.data_type = 'FLOAT'; mixf.inputs['Factor'].default_value = .3; l.new(a.outputs['Fac'], mixf.inputs[2]); l.new(f.outputs['Fac'], mixf.inputs[3])
    ramp = n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = .34; ramp.color_ramp.elements[1].position = .66; ramp.color_ramp.elements[0].color = srgb(dark); ramp.color_ramp.elements[1].color = srgb(light)
    l.new(mixf.outputs[0], ramp.inputs['Fac']); hsv = n.new('ShaderNodeHueSaturation'); l.new(ramp.outputs['Color'], hsv.inputs['Color'])
    tone = n.new('ShaderNodeMapRange'); tone.inputs['To Min'].default_value = 1 - vary; tone.inputs['To Max'].default_value = 1 + vary; l.new(info.outputs['Random'], tone.inputs['Value']); l.new(tone.outputs['Result'], hsv.inputs['Value'])
    l.new(hsv.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    k = n.new('ShaderNodeBump'); k.inputs['Strength'].default_value = .12; k.inputs['Distance'].default_value = .003; l.new(mixf.outputs[0], k.inputs['Height']); l.new(k.outputs['Normal'], b.inputs['Normal'])
    _mats[key] = m; return m

def glow(color, strength):
    key = ('glow', color, strength)
    if key not in _mats:
        m = bpy.data.materials.new('glow_' + color.strip('#')); m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0, 0, 0, 1)
        b.inputs['Emission Color'].default_value = srgb(color); b.inputs['Emission Strength'].default_value = strength
        _mats[key] = tag(m, 'glow', color, strength)
    return _mats[key]

def picture(path, emit=0, rough=.75):
    m = bpy.data.materials.new('pic_' + path.stem); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']
    t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(path)); t.extension = 'EXTEND'
    b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Base Color'].default_value = (.01, .01, .012, 1)
        l.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    else:
        l.new(t.outputs['Color'], b.inputs['Base Color'])
    return m

def holo(color, strength=3.0, alpha=.5, fade=None):
    """Light with no body. fade=(z0, z1) makes it die out going up."""
    m = bpy.data.materials.new('holo'); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links; n.remove(n['Principled BSDF'])
    e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = srgb(color); e.inputs['Strength'].default_value = strength
    t = n.new('ShaderNodeBsdfTransparent'); mix = n.new('ShaderNodeMixShader'); mix.inputs['Fac'].default_value = alpha
    if fade:
        geo = n.new('ShaderNodeNewGeometry'); sep = n.new('ShaderNodeSeparateXYZ'); r = n.new('ShaderNodeMapRange')
        l.new(geo.outputs['Position'], sep.inputs[0]); l.new(sep.outputs['Z'], r.inputs['Value'])
        r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = fade
        r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = alpha, 0
        l.new(r.outputs['Result'], mix.inputs['Fac'])
    l.new(t.outputs[0], mix.inputs[1]); l.new(e.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], n['Material Output'].inputs['Surface']); return tag(m, 'holo')

# ---------- real surfaces, in metres ----------
class Nodes:
    """A thin way to write shader maths: every call returns a socket."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.b = s.m.node_tree.nodes['Principled BSDF']; s.P = s.add('NewGeometry').outputs['Position']
    def add(s, kind, **kw):
        n = s.m.node_tree.nodes.new('ShaderNode' + kind)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.m.node_tree.links.new(v, sock)
        else: sock.default_value = v
    def math(s, op, *a):
        n = s.add('Math', operation=op)
        for i, v in enumerate(a): s.put(n.inputs[i], v)
        return n.outputs[0]
    def noise(s, scale, detail=2, distort=0, v=None):
        mul = s.add('VectorMath', operation='MULTIPLY'); s.put(mul.inputs[0], v or s.P); mul.inputs[1].default_value = scale if isinstance(scale, tuple) else (scale,) * 3
        n = s.add('TexNoise'); s.put(n.inputs['Vector'], mul.outputs[0]); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = detail; n.inputs['Distortion'].default_value = distort; return n.outputs[0]
    def fit(s, v, a, b, c=0, d=1):
        n = s.add('MapRange')
        for i, x in enumerate((v, a, b, c, d)): s.put(n.inputs[i], x)
        return n.outputs[0]
    def ramp(s, f, *stops):
        n = s.add('ValToRGB'); e = n.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for x, (at, col) in zip(e, stops): x.position = at; x.color = srgb(col)
        s.put(n.inputs[0], f); return n.outputs[0]
    def tint(s, col, k):
        n = s.add('VectorMath', operation='SCALE'); s.put(n.inputs[0], col[:3] if isinstance(col, tuple) else col); s.put(n.inputs['Scale'], k); return n.outputs[0]
    def bump(s, h, strength, dist, prev=None):
        n = s.add('Bump'); n.inputs['Strength'].default_value = strength; n.inputs['Distance'].default_value = dist; s.put(n.inputs['Height'], h)
        if prev: s.put(n.inputs['Normal'], prev)
        return n.outputs[0]
    def done(s, color, rough=.5, normal=None, metal=0, coat=0, coat_rough=.08, **more):
        for k, v in (('Base Color', color), ('Roughness', rough), ('Metallic', metal), ('Coat Weight', coat), ('Coat Roughness', coat_rough), *((k.replace('_', ' '), v) for k, v in more.items())): s.put(s.b.inputs[k], v)
        if normal: s.put(s.b.inputs['Normal'], normal)
        return s.m

def tag(m, kind, *a, **k):
    """Remember how a material was made: scene/bake.py rebuilds it for the browser."""
    m['kind'] = kind; m['made'] = json.dumps({'args': [x.stem if hasattr(x, 'stem') else x for x in a], **k}); return m

def once(f):
    def g(*a, **k):
        key = (f.__name__, a, tuple(sorted(k.items())))
        if key not in _mats: _mats[key] = tag(f(*a, **k), f.__name__, *a, **k)
        return _mats[key]
    return g

@once
def walnut(plank=.135, dark=1.0):
    m = Nodes('walnut'); xyz = m.add('SeparateXYZ'); m.put(xyz.inputs[0], m.P); row = m.math('DIVIDE', xyz.outputs[1], plank); no = m.math('FLOOR', row)
    w = m.add('TexWhiteNoise', noise_dimensions='1D'); m.put(w.inputs['W'], no); shift = m.add('CombineXYZ'); m.put(shift.inputs[0], m.math('MULTIPLY', no, 7.31)); m.put(shift.inputs[2], m.math('MULTIPLY', no, 3.17))
    v = m.add('VectorMath', operation='ADD'); m.put(v.inputs[0], m.P); m.put(v.inputs[1], shift.outputs[0]); v = v.outputs[0]
    figure = m.math('SINE', m.math('MULTIPLY', m.noise((.62, 3.6, 3.6), 2, .5, v), 62)); fibre = m.noise((5, 210, 210), 4, 0, v); pores = m.fit(m.noise((24, 820, 820), 1, 0, v), .6, .68)
    f = m.math('ADD', m.math('MULTIPLY', figure, .055), m.math('ADD', m.math('MULTIPLY', fibre, .62), m.math('MULTIPLY', m.noise((1.2, 7, 7), 2, 0, v), .3)))
    col = m.ramp(f, (.26, '#311d12'), (.45, '#51331f'), (.68, '#785236')); edge = m.math('ABSOLUTE', m.math('SUBTRACT', m.math('FRACT', row), .5)); seam = m.fit(edge, .494, .498)
    k = m.math('MULTIPLY', m.fit(w.outputs[0], 0, 1, .82 * dark, 1.12 * dark), m.math('MULTIPLY', m.math('SUBTRACT', 1, m.math('MULTIPLY', pores, .5)), m.math('SUBTRACT', 1, m.math('MULTIPLY', seam, .55))))
    return m.done(m.tint(col, k), m.fit(fibre, .3, .7, .34, .52), m.bump(m.math('SUBTRACT', fibre, pores), .16, .0004))

@once
def plaster(color):
    m = Nodes('plaster'); big = m.noise(5, 9); fine = m.noise(60, 5); drag = m.noise((9, 9, 38), 4, .4)
    return m.done(m.tint(srgb(color), m.fit(m.noise(2.2, 5), .3, .7, .88, 1.1)), .86, m.bump(fine, .14, .0012, m.bump(drag, .16, .003, m.bump(big, .3, .006))))

@once
def metal(color, rough=.3, brushed=0):
    m = Nodes('metal'); smudge = m.noise(14, 4); r = m.fit(smudge, .3, .7, max(.04, rough - .07), rough + .09)
    return m.done(srgb(color), r, m.bump(m.noise((40, 40, 2600) if brushed else 1500, 2), brushed or .05, .00012), metal=1)

@once
def plastic(color, rough=.45, coat=0, grain=.1):
    m = Nodes('plastic'); return m.done(srgb(color), m.fit(m.noise(11, 4), .3, .7, rough - .06, rough + .07), m.bump(m.noise(1700, 1), grain, .00015) if grain else None, coat=coat)

@once
def weave(color, pitch=.0011, rough=.85):
    m = Nodes('weave'); d = m.add('VectorMath', operation='DOT_PRODUCT'); m.put(d.inputs[0], m.P); d.inputs[1].default_value = (1, .4, 1); e = m.add('VectorMath', operation='DOT_PRODUCT'); m.put(e.inputs[0], m.P); e.inputs[1].default_value = (1, -.4, -1)
    h = m.math('MULTIPLY', m.math('SINE', m.math('MULTIPLY', d.outputs['Value'], TAU / pitch)), m.math('SINE', m.math('MULTIPLY', e.outputs['Value'], TAU / pitch)))
    return m.done(m.tint(srgb(color), m.fit(h, -1, 1, .72, 1.12)), rough, m.bump(h, .6, .0004), Sheen_Weight=.25)

@once
def speckle(color, dot='#3b2a20'):
    m = Nodes('stoneware'); s = m.fit(m.noise(520, 1), .69, .72); mix = m.add('Mix', data_type='RGBA'); m.put(mix.inputs['Factor'], s); mix.inputs['A'].default_value = srgb(color); mix.inputs['B'].default_value = srgb(dot)
    return m.done(mix.outputs['Result'], .3, m.bump(m.noise(38, 2), .06, .002), coat=.5)

@once
def relief(path, color, rough=.28):
    """Struck metal: the picture is the height, and the low parts hold tarnish."""
    m = Nodes('relief'); t = m.add('TexImage'); t.image = bpy.data.images.load(str(path)); t.image.colorspace_settings.name = 'Non-Color'; t.extension = 'EXTEND'
    return m.done(m.tint(srgb(color), m.fit(t.outputs[0], 0, .6, .42, 1)), m.fit(t.outputs[0], 0, 1, rough + .2, rough), m.bump(m.noise(900, 3), .05, .0002, m.bump(t.outputs[0], 1, .0011)), metal=1)

def printed(path, rough=.55, coat=0, paper=0, emit=0, gain=1.0):
    m = Nodes('print_' + path.stem); t = m.add('TexImage'); t.image = bpy.data.images.load(str(path)); t.extension = 'EXTEND'; t.interpolation = 'Cubic'
    if emit: return tag(m.done(m.tint(t.outputs[0], .12), .16,   # a trace of the picture in the base colour keeps the denoiser off the small text
                            Emission_Color=t.outputs[0], Emission_Strength=emit), 'screen', path, emit)
    return tag(m.done(m.tint(t.outputs[0], gain) if gain != 1 else t.outputs[0], rough, m.bump(m.noise(750, 4), paper, .0002) if paper else None, coat=coat), 'print', path, rough, gain)

@once
def glass(tint='#ffffff', rough=.02):
    m = Nodes('glass'); return m.done(srgb(tint), rough, Transmission_Weight=1, IOR=1.46)

# ---------- shapes ----------
def ribbon(name, pts, w, t, mat, across=(1, 0, 0), res=10, **kw):
    """A flat strap with square edges, swept through the points. across is the direction of its width."""
    P = [Vector(p) for p in pts]; path = []; A = Vector(across).normalized()
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for s in range(res + (i == len(P) - 2)): u = s / res; path.append(.5 * ((2 * b) + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    bm = bmesh.new(); rows = []
    for i, p in enumerate(path):
        n = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized().cross(A).normalized(); rows.append([bm.verts.new(p + A * x * w / 2 + n * y * t / 2) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for a, b in zip(rows, rows[1:]):
        for j in range(4): bm.faces.new((a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]))
    bm.faces.new(rows[0]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return obj(name, bm, mat, **kw)

def helix(name, a, b, r, wire, turns, mat, per=14, **kw):
    """A coil from a to b."""
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); u = d.orthogonal().normalized(); v = d.cross(u); per = few(per, 6); N = turns * per
    return tube(name, [a.lerp(b, k / N) + (u * math.cos(TAU * k / per) + v * math.sin(TAU * k / per)) * r for k in range(N + 1)], wire, mat, n=8, res=1, **kw)

def crumple(w, h, ball, seed, nx=None, ny=None):
    """One sheet of paper in two shapes: opened out with its creases still in it, and folded into a ball.
    Folding is a mirror at a plane, so the paper bends sharply and never stretches. Each fold's distance also draws its crease in the open sheet."""
    nx, ny = nx or few(60, 34), ny or few(84, 48); q = random.Random(seed); flat = [Vector((w * (i / nx - .5), h * (j / ny - .5), 0)) for j in range(ny + 1) for i in range(nx + 1)]; P = [p.copy() for p in flat]; lift = [0.0] * len(P)
    for k in range(40):
        lo, hi = (Vector(f(p[a] for p in P) for a in range(3)) for f in (min, max)); size = hi - lo
        if max(size) < 2 * ball: break
        long = Vector([1.0 if size[a] == max(size) else 0 for a in range(3)]); n = (long * 1.3 + Vector(q.uniform(-1, 1) for _ in range(3))).normalized(); at = (lo + hi) / 2 + size * q.uniform(-.1, .1); sign = q.choice((-1, 1)) * .34 * .86 ** k
        for i, p in enumerate(P): d = (p - at).dot(n); lift[i] += sign * abs(d); P[i] = p - n * 2 * d if d < 0 else p
    c = sum(P, Vector()) / len(P); m = sum(lift) / len(lift); return [Vector((f.x, f.y, l - m)) for f, l in zip(flat, lift)], [p - c for p in P], nx, ny

def sheet(name, shape, mat, **kw):
    pts, nx, ny = shape; bm = bmesh.new(); uv = bm.loops.layers.uv.new(); v = [bm.verts.new(p) for p in pts]; W = nx + 1
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((v[j * W + i], v[j * W + i + 1], v[(j + 1) * W + i + 1], v[(j + 1) * W + i]))
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (a / nx, b / ny)
    return obj(name, bm, mat, **kw)

def two_sided(path, back='#ece5d4'):
    """Ink on the front, plain paper behind."""
    m = Nodes('paper_' + path.stem); t = m.add('TexImage'); t.image = bpy.data.images.load(str(path)); g = m.add('NewGeometry'); x = m.add('Mix', data_type='RGBA'); m.put(x.inputs['Factor'], g.outputs['Backfacing']); m.put(x.inputs['A'], t.outputs[0]); x.inputs['B'].default_value = srgb(back)
    return tag(m.done(m.tint(x.outputs['Result'], .8), .85, m.bump(m.noise(750, 4), .08, .0002)), 'paper', path)

def facing(o, tex):
    """Map a picture straight down onto the top of a flat disc or box, edge to edge."""
    me = o.data; uv = me.uv_layers.new(name='top'); xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    for l in me.loops: c = me.vertices[l.vertex_index].co; uv.data[l.index].uv = ((c.x - x0) / (x1 - x0), (c.y - y0) / (y1 - y0))
    me.materials.clear(); me.materials.append(tex); return o

def wobble(verts, amp, freq=3.0):
    seed = Vector((rng.random() * 50, rng.random() * 50, rng.random() * 50))
    for v in verts:
        v.co += noise.noise_vector(v.co * freq + seed) * amp

def obj(name, bm, mat, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True, parent=None, flat=False):
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > .7: e.smooth = False
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    o.location, o.rotation_euler = loc, rot
    if smooth and flat: w = o.modifiers.new('flat faces', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 100
    if mat: me.materials.append(mat)
    if parent: o.parent = parent
    return o

def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(o)
    o.location, o.rotation_euler, o.parent = loc, rot, parent; return o

def rbox(name, size, mat, loc=(0, 0, 0), rot=(0, 0, 0), r=.002, amp=0, freq=3.0, seg=1, parent=None):
    """Box with rolled edges, built on a grid so it can be pushed out of true like hand-cut clay."""
    h = [s / 2 for s in size]; r = min(r, *h) * .999
    axes = []; k = 0 if Q < 1 and max(size) < .0185 else 3 if r > .0012 and Q == 1 else 2 if r > .0024 else 1
    if not k: r = 1e-7
    for a in h:
        edge = [-a + r * t / k for t in range(k)]
        inner = [-a + r + (2 * a - 2 * r) * i / seg for i in range(seg + 1)] if k else [-a, a]
        axes.append(edge + inner + [-e for e in reversed(edge)])
    bm = bmesh.new(); cache = {}
    def vert(p):
        k = tuple(round(x, 6) for x in p)
        if k not in cache:
            q = Vector(p); inner = Vector([max(-(a - r), min(a - r, x)) for x, a in zip(p, h)]); d = q - inner
            cache[k] = bm.verts.new(inner + d.normalized() * r if d.length > 1e-9 else q)
        return cache[k]
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        for side in (-1, 1):
            for i in range(len(axes[u]) - 1):
                for j in range(len(axes[v]) - 1):
                    quad = []
                    for (a, b) in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        p = [0, 0, 0]; p[ax] = side * h[ax]; p[u] = axes[u][a]; p[v] = axes[v][b]; quad.append(vert(p))
                    if side < 0: quad.reverse()
                    if len(set(quad)) == 4: bm.faces.new(quad)
    if amp: wobble(bm.verts, amp, freq)
    return obj(name, bm, mat, loc, rot, parent=parent, flat=True)

def ball(name, r, mat, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), amp=.03, sub=4, parent=None):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub if Q == 1 else max(2, sub - 1), radius=r)
    for v in bm.verts: v.co = Vector(a * b for a, b in zip(v.co, scale))
    wobble(bm.verts, r * amp, 1.6 / r); return obj(name, bm, mat, loc, rot, parent=parent)

def lathe(name, profile, mat, loc=(0, 0, 0), rot=(0, 0, 0), n=72, amp=0, freq=4.0, parent=None):
    """Spin (radius, height) pairs round Z."""
    n = few(n, 12 if max(q[0] for q in profile) < .012 else 28)
    bm = bmesh.new(); rings = []
    for r, z in profile:
        rings.append([bm.verts.new((r * math.cos(TAU * i / n), r * math.sin(TAU * i / n), z)) for i in range(n)] if r > 1e-5 else [bm.verts.new((0, 0, z))] * n)
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            f = list(dict.fromkeys((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])))
            if len(f) > 2: bm.faces.new(f)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if amp: wobble(bm.verts, amp, freq)
    return obj(name, bm, mat, loc, rot, parent=parent, flat=True)

def puck(name, r, h, mat, loc=(0, 0, 0), rot=(0, 0, 0), edge=.0015, **kw):
    if Q < 1 and max(r, h) < .003: return lathe(name, [(0, h / 2), (r, h / 2)], mat, loc, rot, n=24, **{k: v for k, v in kw.items() if k != 'n'})
    e = min(edge, h / 2 * .98, r * .98)
    j = 4 if Q == 1 else 2 if e > .0008 else 1; arc = [(r - e + e * math.cos(t), e * math.sin(t)) for t in [math.pi / 2 * k / j for k in range(j + 1)]]
    low = [(x, -h / 2 + e - y) for x, y in reversed(arc)]; top = [(x, h / 2 - e + y) for x, y in arc]
    core = [(0, -h / 2), (r * .5, -h / 2)]
    return lathe(name, core + low + top + [(r * .5, h / 2), (0, h / 2)], mat, loc, rot, **kw)

def tube(name, pts, r, mat, loc=(0, 0, 0), rot=(0, 0, 0), closed=False, flat=1.0, n=10, res=8, amp=.0, taper=None, parent=None):
    """A rolled sausage through the points (Catmull-Rom). flat<1 squashes it into a strap."""
    n, res = few(n, 5), few(res, 1 if closed and len(pts) > 8 else 2 if len(pts) > 12 else 4); P = [Vector(p) for p in pts]; path = []
    N = len(P); segs = N if closed else N - 1
    for i in range(segs):
        g = lambda k: P[k % N] if closed else P[max(0, min(N - 1, k))]
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for s in range(res):
            t = s / res
            path.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed: path.append(P[-1])
    M = len(path); bm = bmesh.new(); rings = []
    up = Vector((0, 0, 1)); tan0 = (path[1] - path[0]).normalized()
    if abs(tan0.dot(up)) > .95: up = Vector((0, 1, 0))
    nrm = (up - tan0 * up.dot(tan0)).normalized()
    for i, p in enumerate(path):
        nxt = path[(i + 1) % M] if closed or i < M - 1 else p; prv = path[i - 1] if closed or i else p
        tan = (nxt - prv).normalized(); nrm = (nrm - tan * nrm.dot(tan)).normalized(); bi = tan.cross(nrm)
        k = r * (taper(i / max(1, M - 1)) if taper else 1)
        rings.append([bm.verts.new(p + nrm * math.cos(TAU * j / n) * k + bi * math.sin(TAU * j / n) * k * flat) for j in range(n)])
    for i in range(M if closed else M - 1):
        a, b = rings[i], rings[(i + 1) % M]
        for j in range(n): bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    if not closed:
        for ring, p, s in ((rings[0], path[0], -1), (rings[-1], path[-1], 1)):
            d = (path[1] - path[0]).normalized() if s < 0 else (path[-1] - path[-2]).normalized()
            k = r * (taper(0 if s < 0 else 1) if taper else 1); prev = ring
            for t in (.5, .85):
                nr = [bm.verts.new(p + (v.co - p) * math.sqrt(1 - t * t) + d * s * k * t * min(1, flat + .2)) for v in ring]
                for j in range(n): bm.faces.new((prev[j], prev[(j + 1) % n], nr[(j + 1) % n], nr[j]))
                prev = nr
            bm.faces.new(prev)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if amp: wobble(bm.verts, amp, 5)
    return obj(name, bm, mat, loc, rot, parent=parent)

def plane(name, w, h, mat, loc=(0, 0, 0), rot=(0, 0, 0), curl=0, parent=None):
    """A flat picture facing -Y (upright). curl lifts one corner."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new(); n = 12
    g = [[bm.verts.new((w * (i / n - .5), 0, h * (j / n - .5))) for i in range(n + 1)] for j in range(n + 1)]
    for j in range(n):
        for i in range(n):
            f = bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
            for lp, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): lp[uv].uv = (a / n, b / n)
    if curl:
        for j in range(n + 1):
            for i in range(n + 1): g[j][i].co.y -= curl * max(0, (i + (n - j)) / (2 * n) - .55) ** 2 * 5
    return obj(name, bm, mat, loc, rot, parent=parent)

def merge(name, parts, mat, voxel=.012, smooth=6):
    """Knead several shapes into one lump, so the joins look pressed together by thumb."""
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    o = bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1: bpy.ops.object.join()
    o.name = name
    r = o.modifiers.new('knead', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = voxel; r.use_smooth_shade = True
    s = o.modifiers.new('thumb', 'SMOOTH'); s.iterations = smooth; s.factor = .5
    bpy.ops.object.modifier_apply(modifier='knead'); bpy.ops.object.modifier_apply(modifier='thumb')
    o.data.materials.clear(); o.data.materials.append(mat); return o

class Surface:
    """The skin of a kneaded lump, so that thin things can be pressed onto it."""
    def __init__(s, o):
        from mathutils.bvhtree import BVHTree
        s.t = BVHTree.FromPolygons([v.co + o.location for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
    def near(s, p): return s.t.find_nearest(Vector(p))[:2]
    def cast(s, a, d, miss): h = s.t.ray_cast(a, d); return h[:2] if h[0] else s.near(miss)
    def front(s, x, z): return s.cast(Vector((x, -3, z)), Vector((0, 1, 0)), (x, -.2, z))
    def toward(s, c, az, el):
        """Where a line from outside meets it on the way to c. az 0 is the front, el is height, in degrees."""
        d = way(az, el); return s.cast(Vector(c) + d * 2, -d, Vector(c) + d * .3)

def way(az, el): a, e = math.radians(az), math.radians(el); return Vector((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)))

def strip(name, hits, w, t, mat, lift=.0):
    """A flat clay ribbon rolled onto a surface. hits is a row of (place, normal)."""
    hits = [h for h in hits if h[0]]; bm = bmesh.new(); rows = []; N = len(hits)
    for i, (p, n) in enumerate(hits):
        d = (hits[min(i + 1, N - 1)][0] - hits[max(i - 1, 0)][0]).normalized(); side = d.cross(n).normalized(); end = .55 if i in (0, N - 1) else 1
        rows.append([bm.verts.new(p + side * w / 2 * x * end + n * (lift + t * y * end)) for x, y in ((-1, -.6), (-.86, .75), (0, 1), (.86, .75), (1, -.6))])
    for a, b in zip(rows, rows[1:]):
        for j in range(4): bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = obj(name, bm, mat)
    return o

def patch(name, hit, mat, t, nu=16, nv=10, edge=.16, rough=0):
    """A flat piece of clay pressed onto a surface. hit(u, v) gives (place, normal) for u and v from 0 to 1; it thins out at the rim."""
    nu, nv = few(nu, 10), few(nv, 7); ease = lambda k, n: (0, .04, .13)[k] if k < 3 else 1 - (0, .04, .13)[n - k] if n - k < 3 else .13 + .74 * (k - 2) / (n - 4); rim = lambda x: min(1, min(x, 1 - x) / edge) ** .5
    bm = bmesh.new(); g = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            u, v = ease(i, nu), ease(j, nv); p, n = hit(u, v); k = rim(u) * rim(v); row.append(bm.verts.new(p + n * (t * k - .004 * (k < .3) + rough * k * noise.noise(p * 55))))
        g.append(row)
    for a, b in zip(g, g[1:]):
        for i in range(nu): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); f = max(bm.faces, key=lambda f: f.calc_area())
    if f.normal.dot(hit(.5, .5)[1]) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return obj(name, bm, mat)

def text(name, body, size, depth, mat, font, loc=(0, 0, 0), rot=(0, 0, 0), bevel=.006, fat=0, track=1, parent=None):
    """Solid letters standing on a wall, facing -Y."""
    c = bpy.data.curves.new(name, 'FONT'); c.body = body; c.size = size; c.font = bpy.data.fonts.load(str(font), check_existing=True)
    c.extrude = depth / 2 if Q == 1 or depth > .001 else 0; c.bevel_depth = bevel; c.bevel_resolution = 3 if Q == 1 else 0; c.offset = fat; c.space_character = track; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.resolution_u = few(8, 3)
    o = bpy.data.objects.new(name, c); bpy.context.collection.objects.link(o); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); me.materials.clear(); me.materials.append(mat)
    o.location, o.rotation_euler, o.parent = loc, (rot[0] + math.pi / 2, rot[1], rot[2]), parent; return o
