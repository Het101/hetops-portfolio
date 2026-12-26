"""The HetOps deck: one desk at night, seen from the chair. Real things at real size, in metres; only small Het and the dog are clay.
x is right, y is away from you, z is up, and z = 0 is the desk top.

  blender -b --factory-startup -P scene/deck.py -- --cam hero,rack --res 1920 --samples 96 --out renders/
"""
import argparse, math, sys
from pathlib import Path
import bpy, bmesh
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
bpy.ops.wm.read_factory_settings(use_empty=True)
import clay as clay_lib
from clay import *
from figures import het, wife, books, watchdog, ring, R, ORANGE, CREAM, INK
LOGO = '#10b981'      # the green of favicon.svg; deck.js turns it orange or red when something breaks

HERE = Path(__file__).resolve().parent; TEX = HERE / 'tex'; FONT = HERE.parent / 'assets/fonts/Archivo.woff2'
MOSS, BLUE, WALL = '#2f7a62', '#4760b4', .56      # WALL: y of the wall's face
FLAT, UP = (R(-90), 0, 0), (R(90), 0, 0)
brass = lambda r=.24: metal('#c79a56', r); alu = lambda: metal('#b9bec6', .32); graphite = lambda: metal('#3a3f48', .36); black = lambda: plastic('#111419', .46)

# window opening in the wall: x0, x1, z0, z1
WIN = (.72, 1.36, .14, 1.02)
HET, HER, DOG, HOLO = (-.215, .012), (-.070, .012), (.090, .004), (.60, -.14)      # where small Het and his wife sit, the watchdog, and the projector

def shell():
    rbox('desk', (3.9, 1.36, .042), walnut(), (0, WALL - .68, -.021), r=.004)
    paint = plaster('#234055'); x0, x1, z0, z1 = WIN
    for n, a, b, c, d in (('left', -2.2, x0, -.6, 2.0), ('right', x1, 2.2, -.6, 2.0), ('under', x0, x1, -.6, z0), ('over', x0, x1, z1, 2.0)): plane('wall_' + n, b - a, d - c, paint, ((a + b) / 2, WALL, (c + d) / 2))
    puck_floor = rbox('floor', (6, 5, .02), plastic('#0d131c', .7), (0, -1.6, -.75), r=.002)
    for s in (-1, 1): rbox('leg', (.05, 1.1, .7), graphite(), (s * 1.6, WALL - .7, -.39), r=.004)

def window():
    x0, x1, z0, z1 = WIN; w, h = x1 - x0, z1 - z0; c = empty('window', ((x0 + x1) / 2, WALL, (z0 + z1) / 2)); steel = plastic('#0e1218', .4)
    plane('city', 1.35, 1.65, printed(TEX / 'city.png', emit=.9), (.05, .62, .05), parent=c)
    for s in (-1, 1): rbox('frame', (.03, .11, h + .06), steel, (s * (w / 2 + .012), .03, 0), r=.0025, parent=c); rbox('frame', (w + .05, .11, .03), steel, (0, .03, s * (h / 2 + .012)), r=.0025, parent=c)
    rbox('mullion', (.014, .03, h), steel, (0, .045, 0), r=.002, parent=c)
    for z in (-.147, .147): rbox('mullion', (w, .03, .014), steel, (0, .045, z), r=.002, parent=c)
    rbox('sill', (w + .14, .1, .02), walnut(), (0, -.02, -h / 2 - .036), r=.003, parent=c)

def monitor(name, x, y, yaw, w, h, z, tex):
    """An aluminium shell, a sheet of black glass, a picture just behind it."""
    m = empty(name, (x, y, 0), (0, 0, R(yaw))); b = .0065
    rbox(name + '_shell', (w + 2 * b + .003, .014, h + 2 * b + .003), alu(), (0, .008, z), r=.003, parent=m); rbox(name + '_hump', (w * .62, .024, h * .55), alu(), (0, .024, z), r=.008, seg=1, parent=m)
    rbox(name + '_glass', (w + 2 * b, .003, h + 2 * b), plastic('#040507', .12, grain=0), (0, -.0002, z), r=.0012, parent=m)
    plane(name + '_screen', w, h, printed(TEX / tex, emit=1.6), (0, -.0019, z), parent=m)
    rbox(name + '_neck', (.058, .012, z + .02), alu(), (0, .038, (z + .02) / 2 + .004), (R(-4), 0, 0), r=.0025, parent=m); rbox(name + '_foot', (.21, .155, .006), alu(), (0, .03, .003), r=.0025, parent=m)
    ball(name + '_led', .0013, glow('#5fe0b0', 6), (w / 2 - .012, -.0018, z - h / 2 - .0032), (1, .5, 1), sub=2, amp=0, parent=m)

KEYS = [[1] * 13 + [2, 1], [1.5] + [1] * 12 + [1.5, 1], [1.75] + [1] * 11 + [2.25, 1], [2.25] + [1] * 10 + [1.75, 1, 1], [1.25] * 3 + [6.25] + [1] * 6]   # the same rows as art.html
def keyboard():
    k = empty('keyboard', (-.03, -.285, .0092), (R(3.5), 0, R(1.5))); U = .01905; W, D = 16 * U, 5 * U; caps = printed(TEX / 'keys.png', .5)
    rbox('kb_case', (W + .016, D + .016, .017), metal('#2b313b', .34), (0, 0, .0085), r=.0035, parent=k); rbox('kb_well', (W + .003, D + .003, .002), plastic('#07090c', .8), (0, 0, .0172), r=.0005, parent=k)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new(); K, dish = (5, (.8, .5, .2)) if clay_lib.Q == 1 else (3, (.45,))
    for j, row in enumerate(KEYS):
        x = 0; tall = (.0098, .0088, .0084, .0088, .0092)[j]; lean = (-.0007, -.0003, 0, .0003, .0006)[j]
        for w in row:
            cx, cy = -W / 2 + (x + w / 2) * U, D / 2 - (j + .5) * U; hw, hd = w * U / 2 - .00045, U / 2 - .00045; x += w; rows = []
            def loop(ix, iy, z, r, dish=0):
                hx, hy, out = hw - ix, hd - iy, []
                for q, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
                    for i in range(K): a = R(90 * q + 90 * i / (K - 1)); px, py = sx * (hx - r) + r * math.cos(a), sy * (hy - r) + r * math.sin(a); out.append(bm.verts.new((cx + px, cy + py + lean * z / tall, .0185 + z - dish * (1 - min(1, abs(px) / max(hx, 1e-6)) ** 2) * (1 if w < 6 else -.6))))
                return out
            rows = [loop(0, 0, 0, .0009), loop(.0021, .0016, tall - .0008, .0022), loop(.0024, .0019, tall - .0002, .0021), loop(.0029, .0024, tall, .0019)] + [loop(hw - (hw - .0029) * t, hd - (hd - .0024) * t, tall, .0019 * t, .0007) for t in dish]
            faces = [bm.faces.new((a[i], a[(i + 1) % len(a)], b[(i + 1) % len(a)], b[i])) for a, b in zip(rows, rows[1:]) for i in range(len(a))] + [bm.faces.new(rows[-1])]
            for f in faces:
                for l in f.loops: l[uv].uv = ((l.vert.co.x + W / 2) / W, (l.vert.co.y + D / 2) / D)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); obj('keycaps', bm, caps, parent=k)

def mouse():
    m = empty('mouse', (.205, -.285, .0055), (0, 0, R(-10))); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=6 if clay_lib.Q == 1 else 4, radius=1)
    for v in bm.verts:
        x, y, z = v.co; e = lambda a, p: math.copysign(abs(a) ** p, a); v.co = (e(x, .86) * .031 * (1 - .07 * math.cos(y * 2)), e(y, .9) * .056, max(0, z) ** .8 * (.036 - .010 * (y + .35) ** 2 * (1 if y > -.35 else .3)) + (.0012 if z > 0 else 0))
    obj('mouse_body', bm, plastic('#e9e4d9', .42), parent=m); top = lambda y: (1 - (y / .056) ** 2) ** .4 * (.036 - .010 * (y / .056 + .35) ** 2) + .0012
    tube('mouse_seam', [(0, y / 1000, top(y / 1000)) for y in range(6, 52, 5)], .0005, black(), parent=m); puck('mouse_wheel', .0085, .0062, plastic('#2a3038', .6), (0, .030, top(.030) - .0058), (0, R(90), 0), parent=m)

def mat():
    rbox('mat', (.86, .37, .0045), plastic('#1c2736', .88, grain=.55), (.015, -.27, .0023), r=.0015); e = plastic('#151d28', .7)
    for s in (-1, 1): rbox('mat_edge', (.86, .004, .0054), e, (.015, -.27 + s * .1845, .0025), r=.0012); rbox('mat_edge', (.004, .37, .0054), e, (.015 + s * .4295, -.27, .0025), r=.0012)

def lamp():
    """A balanced-arm lamp. It is the only warm light, so everything is drawn by its shadow."""
    g = plastic('#2c6d58', .34, coat=.35, grain=.04); s, b = metal('#23272e', .35), brass(); A, B, C, H = Vector((-1.16, .33, .03)), Vector((-1.30, .30, .40)), Vector((-1.02, .16, .72)), Vector((-.955, .12, .70))
    lathe('lamp_base', [(0, 0), (.088, 0), (.09, .002), (.09, .014), (.086, .019), (.02, .022), (.017, .026), (.017, .05), (0, .05)], g, (A.x, A.y, 0)); puck('lamp_felt', .087, .001, black(), (A.x, A.y, .0005))
    for P, Q in ((A, B), (B, C)):
        for d in (-.011, .011): tube('lamp_rod', [P + Vector((0, d, .012)), Q + Vector((0, d, 0))], .0036, s, n=14)
        u = (Q - P).normalized(); helix('lamp_spring', P + u * .03 + Vector((.012, 0, .01)), P + u * .15 + Vector((.012, 0, .004)), .0052, .0009, 30, metal('#aab0b8', .25), per=10); tube('lamp_wire', [P + u * .15 + Vector((.012, 0, .004)), P + u * .27], .0008, s)
    for P in (A + Vector((0, 0, .012)), B, C):
        lathe('lamp_joint', [(0, -.02), (.0125, -.02), (.0135, -.019), (.0135, .019), (.0125, .02), (0, .02)], b, P, UP); lathe('lamp_knob', [(0, 0), (.009, 0), (.0098, .001), (.0098, .009), (.009, .01), (0, .01)], s, P + Vector((0, -.021, 0)), UP)
    aim = Vector((-.50, .20, .06)) - C; q = (-aim).to_track_quat('Z', 'Y').to_euler(); h = empty('lamp_head', C + aim.normalized() * .02, q)
    cone = [(.017, .052), (.021, .05), (.024, .045), (.0245, .012), (.03, .004), (.073, -.086), (.0755, -.0885)]; lathe('lamp_shade', cone + [(.0757, -.090), (.0745, -.0905), (.0735, -.089)], g, parent=h, n=128); lathe('lamp_inner', [(.0738, -.0892), (.0715, -.086), (.0285, .002), (0, .002)], plastic('#f6f1e6', .5, grain=0), parent=h, n=96)
    lathe('lamp_cap', [(0, .064), (.0145, .064), (.0165, .062), (.0165, .05), (0, .05)], b, parent=h); ring('lamp_lip', .0752, .0011, b, -.0898, 48, parent=h)
    ball('bulb', .021, glow('#ffd9a3', 30), (0, 0, -.045), (1, 1, 1.15), parent=h, amp=0); lathe('bulb_neck', [(.0135, .0), (.0135, -.022), (.017, -.03)], alu(), parent=h)
    return h.matrix_basis.to_translation(), aim

# ---------- on the wall ----------
def sign():
    s = empty('sign', (.04, WALL - .034, .765)); face, side, halo = glow('#fff0d6', 1.15), metal('#8a6a3c', .3), glow('#22d58c', 9)
    text('sign_side', 'HetOps', .205, .024, side, FONT, (.055, 0, 0), bevel=.0008, fat=.0016, track=1.07, parent=s); text('sign_face', 'HetOps', .205, .002, face, FONT, (.055, -.0128, 0), bevel=.0002, fat=.0002, track=1.07, parent=s); text('sign_halo', 'HetOps', .205, .002, halo, FONT, (.055, .017, 0), bevel=0, fat=-.0035, track=1.07, parent=s)
    m = empty('sign_mark', (-.352, 0, .004), parent=s)
    for x in (-.052, .052): rbox('mark_post', (.034, .024, .15), plastic(LOGO, .4, coat=.3), (x, 0, 0), r=.002, parent=m); rbox('mark_halo', (.022, .002, .138), halo, (x, .017, 0), r=.0008, parent=m)
    rbox('mark_bar', (.074, .014, .013), plastic(LOGO, .4, coat=.3), (0, 0, 0), r=.0015, parent=m); puck('mark_rim', .0255, .024, side, (0, -.002, 0), UP, parent=m); puck('mark_hub', .0225, .003, face, (0, -.0142, 0), UP, edge=.0004, parent=m)

def rail(name, x, z, w):
    r = empty(name, (x, WALL, z)); rbox(name + '_wood', (w, .02, .052), walnut(9.0, 1.15), (0, -.01, 0), r=.0025, parent=r)
    for s in (-1, 1): lathe('screw', [(0, .0015), (.0032, .0012), (.0042, 0)], brass(), (s * (w / 2 - .02), -.0202, 0), UP, parent=r, n=24)
    return r

def peg(parent, x):
    return lathe('peg', [(0, 0), (.0062, 0), (.0062, .022), (.0085, .026), (.0115, .031), (.0115, .035), (.0095, .038), (0, .039)], brass(), (x, -.02, 0), UP, parent=parent)

def id_cards():
    r = rail('id_rail', -.72, .965, .60); steel = metal('#c2c6cc', .22)
    for i, (t, c, yaw, z) in enumerate((('id-techdome', ORANGE, 7, -.262), ('id-datagrokr', MOSS, -5, -.236), ('id-charusat', BLUE, 4, -.25))):
        x = -.2 + i * .2; peg(r, x); g = empty(t, (x, -.041, 0), (0, R((-1.2, .8, -.5)[i]), 0), parent=r); cloth = weave(c, .0009)
        for s in (-1, 1): ribbon('strap', [(s * .002, -.002, .0128), (s * .0125, -.001, .004), (s * .0165, .001, -.03), (s * .0135, .003, z * .55), (s * .0045, .001 + s * .0008, z + .062)], .0135, .0011, cloth, across=(.25 * s, 1, 0), parent=g)
        rbox('crimp', (.017, .0062, .015), steel, (0, .001, z + .058), r=.0012, parent=g); lathe('swivel', [(0, 0), (.0028, 0), (.0028, .008), (0, .008)], steel, (0, .001, z + .0425), parent=g, n=20)
        tube('hook', [(.0, .001, z + .043), (.0052, .001, z + .037), (.0056, .001, z + .028), (.0, .001, z + .0225), (-.0052, .001, z + .028), (-.0048, .001, z + .036)], .0011, steel, parent=g, n=10)
        k = empty(t + '_card', (0, 0, z + .0235), (0, 0, R(yaw)), parent=g); w, h = .064, .0992; rbox('card', (w, .0011, h), plastic('#f4f1ea', .4, grain=0), (0, 0, -h / 2 - .007), r=.0005, parent=k); plane('card_face', w - .0012, h - .0012, printed(TEX / f'{t}.png', .38, coat=.6), (0, -.0007, -h / 2 - .007), parent=k)
        for a, b, cx, cz in ((w + .007, .0032, 0, 0), (w + .007, .0032, 0, -h - .0135), (.0032, h + .0135, -w / 2 - .0022, -h / 2 - .0068), (.0032, h + .0135, w / 2 + .0022, -h / 2 - .0068)): rbox('holder', (a, .0034, b), plastic('#cfd6de', .25, coat=.6, grain=0), (cx, 0, cz), r=.0012, parent=k)
        rbox('tab', (.022, .0026, .0115), plastic('#cfd6de', .25, coat=.6, grain=0), (0, 0, .005), r=.0012, parent=k)

def medals():
    r = rail('medal_rail', .545, .965, .27)
    for i, (n, a, b, m) in enumerate((('medal-sih', ORANGE, CREAM, '#dba94a'), ('medal-genai', BLUE, CREAM, '#c8ccd3'), ('medal-cka', '#5c6878', '#5c6878', None))):
        x = -.088 + i * .088; peg(r, x); g = empty(n, (x, -.038, 0), parent=r); z = (-.118, -.105, -.112)[i]
        for s in (-1, 1):
            for off, w, c, y in ((0, .024, a, 0), (0, .0065, b, -.0007)): ribbon('ribbon', [(s * .003, y - s * .0008, .0125), (s * .0135, y - s * .0008, -.012), (s * .012, y - s * .0008, z * .6), (0, y - s * .0008, z + .012)], w, .0007, weave(c, .0008), across=(1, 0, s * .16), parent=g)
        ring('bail', .0072, .0011, brass() if i == 0 else alu(), parent=g, loc=(0, 0, z + .0055), rot=UP, k=16)
        if m:
            d = lathe(n + '_disc', [(0, 0), (.0285, 0), (.0295, .0006), (.0295, .0026), (.0288, .0033), (0, .0033)], metal(m, .28), (0, .001, z - .030), (R(90), 0, R((5, -7)[i])), parent=g, n=128); face = puck(n + '_face', .0287, .0006, None, (0, -.0025, z - .030), (R(90), 0, R((5, -7)[i])), edge=.0002, parent=g, n=128); facing(face, relief(TEX / f'{n}.png', m))
        else: ring('medal_empty', .027, .0016, metal('#7c8798', .35), parent=g, loc=(0, 0, z - .030), rot=UP, k=40); plane('cka_tag', .062, .0266, printed(TEX / 'cka.png', .8, paper=.1), (.001, -.003, z - .031), (0, R(-5), 0), parent=g)

def notes():
    for i, (x, z, a, w, h) in enumerate(((-.305, .588, -3, .076, .076), (-.205, .580, 2.5, .076, .076), (-.105, .600, -1.5, .076, .0427))): plane(f'note_{i + 1}', w, h, printed(TEX / f'note-{i + 1}.png', .85, paper=.15), (x, WALL - .0015, z), (0, R(a), 0), curl=.02)

# ---------- on the desk ----------
def scratchpad():
    p = empty('scratchpad', (-.65, -.32, 0), (0, 0, R(8))); w, h = .297, .2138; paper = plastic('#f3eee2', .85, grain=.05)
    rbox('pad_back', (w + .004, h + .004, .0022), plastic('#b08a5e', .9, grain=.4), (0, 0, .0011), r=.0004, parent=p)
    for i in range(13): rbox('pad_sheet', (w, h, .0006), paper, (rng.uniform(-.0009, .0009), rng.uniform(-.0009, .0009), .0028 + i * .00062), (0, 0, R(rng.uniform(-.25, .25))), r=.0001, parent=p)
    plane('pad_page', w, h, printed(TEX / 'pad-1.png', .82, paper=.1, gain=.82), (0, 0, .0112), FLAT, curl=.045, parent=p)
    wire = metal('#30353d', .3)
    for i in range(27): tube('pad_wire', [(-w / 2 + .012 + i * .0105 + d, h / 2 - .0055 + .0062 * math.cos(t), .0078 + .0068 * math.sin(t)) for d in (0,) for t in [TAU * k / 10 for k in range(10)]], .00075, wire, closed=True, n=8, res=3, parent=p)
    q = empty('pencil', (-.450, -.325, .0041), (0, R(90), R(-72))); body = plastic(ORANGE, .32, coat=.5, grain=0)
    lathe('pencil_body', [(0, -.075), (.0037, -.075), (.0037, .06)], body, n=6, parent=q); lathe('pencil_cone', [(.0037, .06), (.0011, .0755)], plastic('#d9b083', .8, grain=.4), n=24, parent=q); lathe('pencil_lead', [(.0011, .0755), (.0002, .0805), (0, .0806)], plastic('#26272b', .35), n=12, parent=q)
    lathe('ferrule', [(.0037, -.088), (.0040, -.087), (.0037, -.085), (.0040, -.083), (.0037, -.081), (.0040, -.079), (.0038, -.075)], brass(), n=24, parent=q); lathe('eraser', [(0, -.0965), (.0028, -.0965), (.0035, -.0945), (.0035, -.088)], plastic('#d9776c', .85), n=24, parent=q)

WASTE = ((-.625, -.090, 40), (-.985, -.215, 200), (-.665, .060, 120), (-.80, -.040, -14), (-1.035, .035, 300), (-.780, .150, 75))      # where each paper lies, and its turn
def wasted():
    """Approaches that failed. Each ball opens into its sheet; one is already open."""
    for i, (x, y, turn) in enumerate(WASTE, 1):
        flat, ball, nx, ny = crumple(.148, .21, .0325, 40 + i); open_ = i == 4; pts = flat if open_ else ball
        sheet(f'waste-{i}', (pts, nx, ny), two_sided(TEX / f'waste-{i}.png'), loc=(x, y, .0006 - min(p.z for p in pts)), rot=(0, 0, R(turn)))

def coffee():
    m = empty('coffee', (-.505, -.045, 0), (0, 0, R(-38))); glaze = speckle('#e9e2d3'); raw = plastic('#b48a66', .85, grain=.4)
    puck('coaster', .05, .005, plastic('#6d4a30', .85, grain=.5), (0, 0, .0025), parent=m, edge=.001, n=96); z = .005
    lathe('mug_foot', [(0, z), (.0285, z), (.0305, z + .001), (.0345, z + .009), (.0368, z + .0155)], raw, parent=m, n=128); lathe('mug', [(.0368, z + .0155), (.0378, z + .018), (.041, z + .045), (.0418, z + .086), (.0413, z + .0885), (.0402, z + .0892), (.0389, z + .0882), (.0384, z + .084), (.0378, z + .05), (.034, z + .02), (0, z + .017)], glaze, parent=m, n=128)
    lathe('coffee_top', [(0, z + .0772), (.0372, z + .0772), (.0383, z + .0786)], plastic('#1a0c06', .09, grain=0), parent=m, n=96); ring('crema', .0368, .0011, plastic('#8a5a30', .5), z + .0772, 48, parent=m)
    ribbon('mug_handle', [(.0405, 0, z + .074), (.055, 0, z + .0765), (.0665, 0, z + .066), (.0675, 0, z + .049), (.058, 0, z + .032), (.0395, 0, z + .0255)], .0105, .0062, glaze, across=(0, 1, 0), parent=m)

def estop():
    b = empty('switch', (.375, -.235, .0047), (0, 0, R(-9))); rbox('switch_box', (.086, .086, .046), plastic('#1a1e25', .5), (0, 0, .023), r=.004, parent=b); lid = rbox('switch_lid', (.086, .086, .012), None, (0, 0, .0525), r=.003, parent=b); facing(lid, printed(TEX / 'estop.png', .42, coat=.3))
    for x in (-.036, .036):
        for y in (-.0365, .0365): pass
    lathe('switch_collar', [(.021, 0), (.0225, .0008), (.0225, .006), (.0215, .007), (.015, .007), (.015, .016)], metal('#c2c6cc', .25), (0, 0, .0585), parent=b); lathe('switch_button', [(.0145, .0), (.0145, .006), (.0195, .0075), (.0205, .0095), (.0205, .0165), (.0192, .0198), (.014, .0222), (.006, .0232), (0, .0234)], plastic('#cf1f17', .28, coat=.7, grain=0), (0, 0, .0675), parent=b, n=96)
    lathe('gland', [(.0075, 0), (.0075, .004), (.006, .006), (.0055, .014), (.0035, .016)], black(), (0, .043, .018), (R(-90), 0, 0), parent=b, n=24)

def rack():
    """A ten-inch rack: patch panel, switch, and one small box each for lab, staging and ops."""
    r = empty('servers', (1.06, .29, 0), (0, 0, R(-27))); W, D, H = .262, .20, .272; post, face = metal('#2a2f37', .38), plastic('#12161d', .42); port = plastic('#030405', .7, grain=0); steel = metal('#a9afb8', .3)
    for sx in (-1, 1):
        for sy in (-1, 1): rbox('post', (.016, .016, H), post, (sx * (W / 2 - .008), sy * (D / 2 - .008), H / 2 + .008), r=.0012, parent=r); puck('rack_foot', .011, .008, black(), (sx * (W / 2 - .008), sy * (D / 2 - .008), .004), parent=r)
        for z in range(11): puck('rack_hole', .0021, .0004, port, (sx * (W / 2 - .008), -D / 2 - .0001, .03 + z * .0222), UP, edge=.0001, n=20, parent=r)
    for z in (.011, H + .005): rbox('rack_plate', (W, D, .006), post, (0, 0, z), r=.001, parent=r)
    F = -D / 2 - .003; iw = W - .036; cols = ('#46d3ae', '#e0692f', '#ece7dc', '#5a78d6', '#46d3ae', '#ece7dc', '#e0692f', '#5a78d6'); px = lambda i: -iw / 2 + .022 + i * .0262
    for z, n in ((.244, 'patch'), (.199, 'switch')):
        rbox(n + '_body', (iw, D - .03, .036), face, (0, .005, z), r=.0008, parent=r); rbox(n + '_face', (iw + .03, .0025, .040), face, (0, F, z), r=.0008, parent=r)
        for i in range(8):
            rbox('jack', (.0172, .003, .0152), steel, (px(i), F - .0012, z - .002), r=.0006, parent=r); rbox('jack_hole', (.0132, .003, .0108), port, (px(i), F - .0016, z - .002), r=.0004, parent=r)
            if n == 'switch' and i not in (3, 6): rbox('led', (.0034, .001, .0016), glow('#62f0b4' if i != 5 else '#ffb04a', 9), (px(i) - .004, F - .0018, z + .0125), r=.0003, parent=r)
    for i, c in enumerate(cols):
        if i in (3, 6): continue
        jx = px(i); boot = plastic(c, .5); j = (i + (1, 0, 1, 0, -1, 0, 0, 0)[i]); j = i; dip = .034 + .012 * ((i * 5) % 4) / 3; zz = (.242, .197)
        for z in zz: rbox('plug', (.0105, .012, .0085), glass('#dfe8ee', .1), (jx, F - .005, z), r=.0008, parent=r); rbox('boot', (.0098, .014, .0088), boot, (jx, F - .0165, z), r=.002, parent=r)
        tube('patch_cable', [(jx, F - .022, .242), (jx + .001, F - dip, .238), (jx + .005 * (-1) ** i, F - dip - .008, .2195), (jx - .001, F - dip, .201), (jx, F - .022, .197)], .0027, boot, n=14, res=10, parent=r)
    for i, name in enumerate(('lab', 'staging', 'ops')):
        z = .148 - i * .0485; rbox('node_body', (iw, D - .03, .0415), face, (0, .005, z), r=.0012, parent=r); f = rbox('node_face', (iw + .03, .003, .0445), metal('#3a414c', .36), (0, F, z), r=.001, parent=r)
        for a in range(19):
            for b in range(3): rbox('vent', (.0032, .001, .0085), port, (-.018 + a * .0062, F - .0014, z - .0118 + b * .0118), r=.0004, parent=r)
        text('node_label', name, .0125, .0004, plastic('#e8edf4', .6, grain=0), FONT, (-iw / 2 + .030, F - .0017, z), bevel=0, parent=r); ring('power', .0052, .0007, glow('#62f0b4', 7), parent=r, loc=(iw / 2 - .006, F - .0017, z), rot=UP, k=20); puck('power_button', .0045, .0016, steel, (iw / 2 - .006, F - .0018, z), UP, edge=.0004, parent=r, n=32)
    b = empty('beacon', (.055, .02, H + .008), parent=r); lathe('beacon_base', [(0, 0), (.031, 0), (.032, .001), (.032, .012), (.030, .014), (0, .014)], black(), parent=b)
    prof = [(.0265, .014)]; prof += [q for k in range(7) for q in ((.0268, .0155 + k * .0044), (.0255, .0177 + k * .0044))]; prof += [(.0262, .047), (.0245, .053), (.019, .058), (.010, .0608), (0, .0615)]; lathe('beacon_dome', prof, plastic('#b3150f', .12, coat=1, grain=0), parent=b, n=96)
    for k in range(4): a = TAU * k / 4 + .4; tube('beacon_cage', [(.0315 * math.cos(a), .0315 * math.sin(a), .012), (.0315 * math.cos(a), .0315 * math.sin(a), .045), (.024 * math.cos(a), .024 * math.sin(a), .061), (0, 0, .0675)], .0011, steel, parent=b)
    ring('beacon_ring', .0315, .0011, steel, .032, 32, parent=b)

def hologram():
    """A turned aluminium projector with a knurled ring; the products turn in the light above it."""
    h = empty('hologram', (*HOLO, 0)); body, dark = metal('#4a515c', .27), plastic('#0a0d12', .3, grain=0)
    lathe('holo_base', [(0, 0), (.086, 0), (.0885, .0015), (.0885, .009), (.087, .0105), (.084, .0108), (.084, .0125)], body, parent=h, n=160)
    bm = bmesh.new(); N = 150 if clay_lib.Q == 1 else 60; rows = []
    for z, d in ((.0125, .0012), (.0136, 0), (.0254, 0), (.0265, .0012)): rows.append([bm.verts.new(((.0868 - d - (.0011 if i % 4 in (2, 3) else 0)) * math.cos(TAU * i / (4 * N)), (.0868 - d - (.0011 if i % 4 in (2, 3) else 0)) * math.sin(TAU * i / (4 * N)), z)) for i in range(4 * N)])
    for a, b in zip(rows, rows[1:]):
        for i in range(4 * N): bm.faces.new((a[i], a[(i + 1) % (4 * N)], b[(i + 1) % (4 * N)], b[i]))
    obj('holo_knurl', bm, brass(.2), parent=h); lathe('holo_top', [(.084, .0265), (.084, .0285), (.0825, .030), (.069, .0302), (.068, .0296)], body, parent=h, n=160)
    t = puck('holo_text', .0682, .001, None, (0, 0, .0293), parent=h, edge=.0002, n=128); facing(t, printed(TEX / 'holo-ring.png', .22)); ring('holo_ring', .0515, .0012, glow('#7af5da', 14), .0302, 64, parent=h)
    lathe('holo_lens', [(.049, .0298), (.047, .0312), (.036, .0335), (.02, .0349), (0, .0353)], plastic('#06231f', .04, coat=1, grain=0), parent=h, n=96)
    for q in (.012, .024, .036): ring('holo_fresnel', q, .0004, glow('#39c7a8', 2.2), .0357 - q * q * 1.6, 48, parent=h)
    lathe('holo_beam', [(.046, .034), (.068, .13), (.092, .32)], holo('#46e6c2', .9, .1, fade=(.034, .30)), parent=h, n=96)
    g = empty('holo_product', (0, 0, .206), (R(14), 0, R(20)), parent=h); fine, bold, S = holo('#63ecca', 2.4, .62), holo('#c4fff0', 5, 1), .072
    for a in range(-75, 90, 15): ring('holo_lat', S * math.cos(R(a)), .00032 if a else .0007, fine if a else bold, S * math.sin(R(a)), 32, parent=g)
    for a in range(0, 180, 15): ring('holo_lon', S, .00032, fine, k=32, parent=g, rot=(R(90), 0, R(a)))
    pt = [Vector((math.cos(R(la)) * math.cos(R(lo)), math.cos(R(la)) * math.sin(R(lo)), math.sin(R(la)))) for la, lo in ((22, -110), (48, -60), (10, -40), (-20, -85), (35, -150), (-5, -130))]
    for p in pt: ball('holo_pin', .0024, bold, p * S, sub=3, amp=0, parent=g); ring('holo_ping', .0055, .0004, bold, k=20, parent=g, loc=p * S * 1.004, rot=p.to_track_quat('Z', 'Y').to_euler())
    for a, b in ((0, 1), (0, 2), (0, 3), (1, 4), (3, 5), (2, 3), (4, 5)): tube('holo_arc', [(pt[a].lerp(pt[b], u)).normalized() * S * (1.004 + .3 * math.sin(math.pi * u) * (pt[a] - pt[b]).length * .5) for u in [k / 8 for k in range(9)]], .00055, bold, n=8, res=3, parent=g)
    ring('holo_orbit', .092, .0005, fine, k=48, parent=g)
    c = empty('holo_caption', (0, -.03, .338), parent=h); text('holo_name', 'DNS Intelligence', .0185, .0002, bold, FONT, bevel=0, parent=c); text('holo_sub', 'is this domain safe to send mail to?', .0082, .0002, fine, FONT, (0, 0, -.0145), bevel=0, parent=c)

GROMMETS = ((-.49, .468), (.175, .468), (.675, .468))      # one hole behind each monitor; every cable takes the nearest
def wiring():
    """Every cable starts at a real socket, lies on the desk, crosses nothing, and goes down its own side of a hole."""
    k = plastic('#14181f', .55); o = plastic(ORANGE, .5); left, mid, right = GROMMETS
    for x, y in GROMMETS: lathe('grommet', [(.019, 0), (.0275, 0), (.0285, .0008), (.0285, .0022), (.0275, .003), (.0205, .003), (.019, .0018), (.019, 0)], brass(), (x, y, 0), n=64); puck('grommet_hole', .0192, .0008, plastic('#020203', .9, grain=0), (x, y, .0006), edge=.0002)
    down = lambda g, a: [(g[0] + d * math.cos(R(a)), g[1] + d * math.sin(R(a)), z) for d, z in ((.030, .0064), (.0235, .0066), (.0145, .0035), (.012, -.012))]   # over the brass lip, into the hole, on side `a`
    run = lambda name, pts, r, m: tube(name, pts, r, m, n=12, res=10)
    # keyboard: out of the back, a coil on the mat, then between the left monitor's foot and the rug
    run('kb_cable', [(-.118, -.226, .0181), (-.120, -.205, .0135), (-.134, -.178, .0105), (-.152, -.170, .0122)], .0021, o); lathe('kb_plug', [(0, -.012), (.0053, -.012), (.0058, -.01), (.0058, .01), (.0053, .012), (0, .012)], alu(), (-.158, -.170, .0122), (0, R(90), 0)); helix('kb_coil', (-.168, -.170, .0136), (-.262, -.166, .0136), .0066, .0018, 17, o)
    run('kb_cable', [(-.262, -.166, .0076), (-.290, -.163, .0079), (-.320, -.152, .0080), (-.334, -.125, .0080), (-.336, -.100, .0080), (-.336, -.076, .0079), (-.336, -.050, .0032), (-.336, -.02, .0023), (-.336, .10, .0023), (-.336, .33, .0023), (-.355, .415, .0023), (-.415, .458, .0023)] + down(left, -8), .0021, o)
    # red button: over the edge of the mat, then between the middle and right monitors
    run('switch_cable', [(.3815, -.1885, .0226), (.3835, -.172, .0165), (.386, -.150, .0090), (.386, -.100, .0090), (.3855, -.075, .0088), (.384, -.048, .0042), (.374, -.015, .0032), (.315, .12, .0032), (.262, .30, .0032), (.244, .42, .0032)] + down(mid, -20), .003, k)
    # monitors: from the back of each shell, down behind the stand
    run('monitor_cable', [(-.494, .296, .285), (-.510, .338, .265), (-.532, .410, .080), (-.538, .452, .012)] + down(left, 190), .003, k)
    run('monitor_cable', [(.080, .330, .285), (.086, .366, .265), (.102, .430, .080), (.122, .462, .012)] + down(mid, 180), .003, k)
    run('monitor_cable', [(.490, .268, .275), (.508, .312, .255), (.560, .410, .080), (.620, .462, .012)] + down(right, 180), .003, k)
    # hologram and rack
    run('holo_cable', [(.615, -.0495, .008), (.620, -.033, .0062), (.642, .02, .0032), (.665, .16, .0032), (.674, .34, .0032), (.675, .41, .0032)] + down(right, -90), .003, k)
    run('rack_cable', [(1.078, .386, .030), (1.068, .420, .022), (1.030, .464, .0045), (.96, .478, .0036), (.79, .474, .0036)] + down(right, 4), .0033, k)
    A = (-1.16, .33); run('lamp_cable', [(A[0] - .01, A[1] + .086, .0075), (A[0] - .015, A[1] + .112, .0035), (A[0] - .06, A[1] + .165, .0028), (A[0] - .25, A[1] + .192, .0028), (-1.9, .528, .0028)], .0026, k)

def resume():
    p = empty('resume', (.69, -.395, .0004), (0, 0, R(-9))); sheet = plastic('#f2eee4', .85, grain=.04)
    for i in range(3): rbox('resume_sheet', (.21, .297, .0003), sheet, (.003 * i - .003, .002 * i - .002, .0002 + .0004 * i), (0, 0, R((-2.4, 1.3, 0)[i])), r=.0001, parent=p)
    plane('resume_page', .21, .297, printed(TEX / 'resume.png', .8, paper=.06, gain=.92), (.003, .002, .0016), FLAT, curl=.02, parent=p)

def plant():
    p = empty('plant', (-1.56, .36, 0)); lathe('pot', [(0, 0), (.052, 0), (.054, .002), (.066, .108), (.0655, .111), (.0625, .1115), (.061, .109), (.059, .092), (0, .092)], speckle('#cfc6b4'), parent=p, n=96)
    for k in range(17):
        a = TAU * k * .382; out = .05 + .11 * ((k * 7) % 17) / 17; hh = .15 + .2 * ((k * 5) % 17) / 17
        if math.sin(a) > .2: out *= .5
        t = Vector((-math.sin(a), math.cos(a), 0)); w = tube('leaf', [(.012 * math.cos(a), .012 * math.sin(a), .09), (out * .5 * math.cos(a), out * .5 * math.sin(a), .1 + hh * .62), (out * math.cos(a), out * math.sin(a), .1 + hh), (out * 1.6 * math.cos(a), out * 1.6 * math.sin(a), .1 + hh * .92)], .017, plastic(('#2b6247', '#37755a', '#24543f')[k % 3], .42, coat=.2, grain=.2), flat=.06, taper=lambda t: max(.05, math.sin(math.pi * min(1, .06 + t * .92)) ** .9 * 1.15) if t > .25 else .1 + t * 2.6, parent=p, n=16)

def people():
    mid, rx, ry = (HET[0] + HER[0]) / 2, .162, .092; o = puck('rug', ry, .003, weave('#d8cbb2', .0024), (mid, HET[1], .0015), edge=.001, n=96); o.scale.x = rx / ry
    tube('rug_edge', [(rx * math.cos(TAU * k / 56), ry * math.sin(TAU * k / 56), .002) for k in range(56)], .0021, weave(ORANGE, .0016), closed=True, res=4, n=12, loc=(mid, HET[1], 0))
    size = .135; het((*HET, .0032), R(-3), size); books((*HER, .0032), R(2), size, .468 * size); wife((*HER, .0032), R(2), size); watchdog((*DOG, .0008), R(24), .165)

# ---------- light and camera ----------
def light(kind, name, loc, energy, color, size=1.0, target=None, **kw):
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = color
    if kind == 'AREA': d.size = size
    else: d.shadow_soft_size = size
    for k, v in kw.items(): setattr(d, k, v)
    o = bpy.data.objects.new(name, d); bpy.context.collection.objects.link(o); o.location = loc
    if target is not None: o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o

def lights(layers, head):
    pos, aim = head
    if 'night' in layers:
        p = pos + aim.normalized() * .078; light('SPOT', 'key', p, 56, (1, .74, .47), .011, p + aim, spot_size=R(158), spot_blend=.35)
        light('AREA', 'moon', (1.04, .62, .72), 9, (.55, .72, 1), .5, (.1, -.4, 0)); light('AREA', 'fill', (.6, -2.6, 2.0), 19, (.5, .66, 1), 1.6, (0, .2, .25)); light('AREA', 'bounce', (-.9, -1.5, 1.0), 9, (1, .82, .64), .7, (-.1, .1, .1)); light('AREA', 'rack_light', (.76, -.9, .85), 5, (.72, .84, 1), .35, (1.04, .25, .14)); light('POINT', 'holo_light', (*HOLO, .21), .55, (.3, 1, .82), .05)
    if 'alarm' in layers: light('POINT', 'alarm_beacon', (1.01, .16, .36), 9, (1, .05, .03), .02); light('AREA', 'alarm_top', (0, -.9, 1.7), 9, (1, .07, .05), 1, (0, .2, .1))
    if 'dawn' in layers: light('AREA', 'dawn_window', (1.04, .62, .6), 20, (1, .58, .32), .7, (-.4, -.3, .1)); light('AREA', 'dawn_sky', (-.8, -2.4, 2.2), 30, (1, .8, .7), 1.8, (0, .2, .2))
    w = bpy.data.worlds.new('night'); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.006, .010, .020, 1)

CAMS = {'hero': ((0, -1.90, .74), (.0, .2, .335), 31), 'het': ((-.115, -.62, .20), (-.155, .0, .115), 45), 'rack': ((.89, -.62, .40), (.96, .2, .17), 42), 'holo': ((.50, -.82, .30), (.60, -.12, .17), 45), 'cables': ((-.05, -.75, .95), (.06, .16, 0), 28), 'pad': ((-.66, -.80, .52), (-.70, -.20, .0), 36), 'keys': ((.10, -.70, .27), (.09, -.25, .03), 45), 'wall': ((-.55, -.60, .72), (-.57, .56, .78), 34), 'medals': ((.49, -.05, .84), (.545, .56, .86), 45), 'above': ((-1.7, -2.5, 1.7), (0, .05, .2), 36)}

def camera(name):
    loc, tgt, lens = CAMS[name]; d = bpy.data.cameras.new(name); d.lens = lens; d.clip_start = .01; o = bpy.data.objects.new(name, d); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.camera = o

def portrait():
    """Only small Het, on a plain ground: his photo on the ID cards (scene/tex/het.png is this, cut to 262,175 738,747 with its shadows lifted, so the hair survives the print)."""
    keep = lambda o: o.name.startswith(('het', 'ph_')) or (o.parent and keep(o.parent))
    for o in bpy.data.objects:
        if o.type in ('MESH', 'LIGHT') and not keep(o): o.hide_render = True
    bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.36, .44, .52, 1)
    light('AREA', 'ph_key', (HET[0] - .36, HET[1] - .592, .5), 9, (1, .93, .84), .3, (*HET, .16)); CAMS['face'] = ((HET[0] + .035, HET[1] - .745, .19), (HET[0] - .002, HET[1], .160), 118); bpy.context.scene.render.resolution_y = 1155; bpy.context.scene.render.resolution_x = 960

def build(layers=('night',)):
    rng.seed(7); shell(); window(); mat()
    monitor('screen_live', -.485, .24, 13, .50, .2813, .335, 'screen-live.png'); monitor('screen_lab', .045, .285, -1, .50, .2813, .335, 'screen-lab.png'); monitor('screen_ship', .465, .22, -17, .235, .4094, .335, 'screen-ship.png')
    head = lamp()
    for part in (keyboard, mouse, sign, id_cards, medals, notes, scratchpad, wasted, coffee, estop, rack, hologram, resume, plant, people, wiring): part()
    lights(layers, head)

if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--cam', default='hero'); a.add_argument('--res', type=int, default=960); a.add_argument('--samples', type=int, default=40); a.add_argument('--out', default='.'); a.add_argument('--exposure', type=float, default=.4); a.add_argument('--layers', default='night'); a.add_argument('--threads', type=int, default=0); a.add_argument('--crisp', action='store_true', help='only the lit text, unfiltered, on a clear ground: lay it over the still')
    a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    build(a.layers.split(',')); s = bpy.context.scene
    s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = a.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .035; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'; c.filter_width = 1.05
    c.max_bounces = 7; c.diffuse_bounces = 3; c.transparent_max_bounces = 16; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 5
    if a.threads: s.render.threads_mode = 'FIXED'; s.render.threads = a.threads
    s.render.resolution_x = a.res; s.render.resolution_y = round(a.res * 9 / 16); s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - High Contrast'; s.view_settings.exposure = a.exposure
    if a.crisp:
        s.render.film_transparent = True; c.use_denoising = False; c.max_bounces = 0
        for o in bpy.data.objects:
            if o.type == 'LIGHT': o.hide_render = True
            elif o.type == 'MESH': o.is_holdout = not o.name.endswith('_screen')
    for cam in a.cam.split(','):
        if cam == 'face': portrait()
        camera(cam); s.render.filepath = str(Path(a.out).resolve() / f'{cam}{"-crisp" * a.crisp}.png'); bpy.ops.render.render(write_still=True)
    print('tris', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'), 'objects', len(bpy.data.objects))
