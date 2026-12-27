"""Small Het, his wife and the watchdog: plasticine, sculpted at about a metre and scaled down to stand on the desk."""
import math
from pathlib import Path
from mathutils import Vector
from clay import *
from clay import clay as _clay

R = math.radians
FONT = Path(__file__).resolve().parent.parent / 'assets/fonts/Archivo.woff2'
ORANGE, CREAM, INK = '#e0692f', '#efe4d0', '#1b2230'
GOLD = lambda: metal('#d9a441', .25)

def ring(name, r, thick, mat, z=0, k=24, **kw):
    return tube(name, [(r * math.cos(TAU * i / k), r * math.sin(TAU * i / k), z) for i in range(k)], thick, mat, closed=True, res=4, n=12, **kw)

def b(r, loc, s=(1, 1, 1)): return ball('p', r, None, loc, s, amp=.008, sub=5)
def t(pts, r, **k): return tube('p', pts, r, None, n=18, **k)
def band(p, q, r, thick, mat, name='band', squash=1.0):
    """A loop round a limb that runs from p to q, halfway along."""
    p, q = Vector(p), Vector(q); c, d = (p + q) / 2, (q - p).normalized(); u = d.orthogonal().normalized(); v = d.cross(u)
    return tube(name, [c + (u * math.cos(TAU * k / 14) + v * math.sin(TAU * k / 14) * squash) * r for k in range(14)], thick, mat, closed=True, res=3, n=9)

def features(sf, eye_x, eye_z, mouth, lips, brow, blush, lash=None):
    """Eyes, cheeks and a wide open smile, pressed onto a face. mouth is (height, half width, how open, how far the corners lift)."""
    out = []; eye = _clay('#17111a', rough=.08, sss=0, coat=.6)
    for s in (-1, 1):
        p, n = sf.front(s * eye_x, eye_z); out += [ball('eye', .035, eye, p - n * .006, (.95, .5, 1.28), (0, 0, s * R(14)), amp=0), ball('glint', .0098, glow('#ffffff', 2), p + Vector((.011, -.0145, .018)), sub=2, amp=0), ball('glint', .005, glow('#ffffff', 1.2), p + Vector((-.01, -.0155, -.016)), sub=2, amp=0)]
        p, n = sf.front(s * (eye_x + .07), eye_z - .083); out.append(ball('cheek', .042, blush, p - n * .004, (1, .22, .66), (0, 0, s * R(34)), amp=0))
        if lash:      # a dark line along the upper lid, with a small wing
            out.append(tube('lash', [sf.front(s * (eye_x + x), eye_z + z)[0] + Vector((0, y, 0)) for x, z, y in ((-.036, .024, -.012), (-.018, .046, -.014), (.012, .049, -.014), (.036, .03, -.011), (.056, .036, -.004))], .0072, lash, n=8, taper=lambda u: 1.1 - .7 * abs(2 * u - 1)))
    z0, w, deep, up = mouth; top = lambda x: z0 + up * (x / w) ** 2; low = lambda x: top(x) - deep * (1 - (x / w) ** 2) ** .8; span = lambda u: w * math.sin(R(180 * (u - .5)))
    area = lambda f, g: lambda u, v: sf.front(span(u), f(span(u)) * v + g(span(u)) * (1 - v))
    out += [patch('mouth', area(top, low), _clay('#5c1a1c', rough=.4, sss=0), .003, 18, 8), patch('teeth', area(top, lambda x: top(x) - deep * .56 * (1 - (x / w) ** 2) ** .7), _clay('#f6f1e6', rough=.25, sss=.05, coat=.4), .010, 18, 8)]
    out += [strip('lip', [sf.front(x, f(x)) for x in (span(k / 16) for k in range(17))], .019, .0125, lips) for f in (top, low)]
    return out + [tube('brow', [sf.front(s * x, z)[0] + Vector((0, -.004, 0)) for x, z in brow[0]], brow[1], brow[2], n=10, taper=lambda u: .72 + .42 * math.sin(math.pi * min(1, u * 1.15)) - .35 * u) for s in (-1, 1)]

def hand(palm, fingers, thumb, skin, name):
    return merge(name, [palm, t(thumb, .021)] + [t(f, .0195) for f in fingers], skin, voxel=.006, smooth=3)

def het(at, yaw, size):
    """Small Het in his chair: side-swept hair, clear square glasses, a short beard and his striped shirt. Built 1.65 units tall, then scaled down."""
    root = empty('het', at, (0, 0, yaw)); root.scale = (size,) * 3; K = 1 / size; parts = []; clay = lambda c, **k: _clay(c, scale=K, lump=.55, **k)
    shirt, white, navy = clay('#c2a884', print_=.3), clay('#f7f8f9', print_=.2), clay('#2a3654'); skin = clay('#dba27a', sss=.22, print_=.35); jeans = clay('#34406a', print_=.4); hair = clay('#211815', rough=.55, print_=.2, coat=.06, sss=0); beard = clay('#33241d', rough=.8, sss=0, coat=0)
    body = merge('het_body', [b(.215, (0, .02, .73), (1.0, .84, 1.12)), b(.17, (0, .01, .89), (1.22, .82, .66))], shirt, voxel=.0075, smooth=9); parts.append(body); sf = Surface(body); C = (0, .02)
    def stripes(cast, n0, n1):      # a white band with a navy thread down its middle
        return [strip('stripe', [cast(k / 14) for k in range(15)], .036, .0035, white, .001), strip('thread', [cast(k / 14) for k in range(15)], .0062, .0062, navy, .001)] if n0 < n1 else []
    for k in range(13):
        a = -168 + k * 28
        if abs(a) < 8: continue
        parts += stripes(lambda u, a=a: sf.toward((*C, .60 + .36 * u), a, 0), 0, 1)
    parts.append(patch('neck_v', lambda u, v: sf.front((u - .5) * .2 * v ** .8, .835 + .15 * v), skin, .006, 12, 10))
    for s in (-1, 1):      # the open collar, and the button band under it
        A, B, D, E = (.018, .845), (.108, .865), (.052, .975), (.142, .955)
        def lapel(u, v, s=s): p = [(1 - v) * ((1 - u) * A[i] + u * B[i]) + v * ((1 - u) * D[i] + u * E[i]) for i in (0, 1)]; return sf.front(s * p[0], p[1])
        parts.append(patch('collar', lapel, shirt, .02, 12, 12, edge=.1)); parts.append(strip('collar_band', [lapel(.16 + .62 * k / 10, .5) for k in range(11)], .024, .0035, white, .0205))
    parts.append(strip('placket', [sf.front(.004, .83 - .25 * k / 12) for k in range(13)], .034, .008, shirt, .002)); parts += [ball('button', .0085, clay('#e9dfcd', rough=.3), sf.front(.004, z)[0] + Vector((0, -.011, 0)), (1, .5, 1), sub=3, amp=0) for z in (.785, .705, .625)]
    parts.append(tube('chain', [sf.front(x, .905 + 6.2 * x * x)[0] + Vector((0, -.012, 0)) for x in (-.098, -.07, -.035, 0, .035, .07, .098)], .0052, GOLD(), n=8))
    parts.append(tube('het_nape', [(.118 * math.cos(TAU * k / 12), .025 + .115 * math.sin(TAU * k / 12), .962 + .03 * math.sin(TAU * k / 12)) for k in range(12)], .03, shirt, closed=True, res=6, n=14))
    # arms: short sleeves, then skin
    for side, sleeve, arm in (('arm_wave', [(-.15, 0, .9), (-.255, -.03, .855), (-.325, -.058, .86)], [(-.27, -.036, .855), (-.355, -.075, .885), (-.42, -.1, .99), (-.445, -.128, 1.115)]), ('arm_rest', [(.15, 0, .9), (.25, -.01, .81), (.29, -.03, .735)], [(.255, -.015, .8), (.3, -.05, .69), (.235, -.2, .632), (.15, -.285, .622)])):
        s = -1 if side == 'arm_wave' else 1; sh = Vector((s * .16, 0, .89)); g = empty(side, sh, parent=root); cloth = merge(side + '_sleeve', [t(sleeve, .078, taper=lambda u: .95 + .16 * u), b(.076, sleeve[0])], shirt, voxel=.0075, smooth=5); kids = [cloth, merge(side + '_skin', [t(arm, .05)], skin, voxel=.0075, smooth=5)]; cs = Surface(cloth)
        ax = [Vector(p) for p in sleeve]
        for k in range(5):
            a = TAU * k / 5 + .5
            def along(u, a=a): p = ax[0].lerp(ax[1], u * 2) if u < .5 else ax[1].lerp(ax[2], u * 2 - 1); d = (ax[2] - ax[0]).normalized(); m = d.orthogonal().normalized(); return cs.near(p + (m * math.cos(a) + d.cross(m) * math.sin(a)) * .12)
            kids += stripes(lambda u, f=along: f(.12 + .86 * u), 0, 1)
        if s < 0:
            kids.append(hand(b(.066, (-.45, -.14, 1.19), (1, .68, 1.0)), [[(-.492 + k * .029, -.14, 1.225), (-.505 + k * .037, -.145, 1.3 + (.014 if k in (1, 2) else 0))] for k in range(4)], [(-.415, -.15, 1.175), (-.375, -.16, 1.215)], skin, 'hand_wave'))
            kids += [band((-.436, -.112, 1.06 + z), (-.441, -.12, 1.09 + z), .054, .0085, m, 'thread_band') for z, m in ((-.032, clay('#c8321f')), (-.014, clay('#e9a12b')), (.004, metal('#cfd3d8', .25)))]
            kids += [band((-.471 + dx, -.142, 1.245), (-.472 + dx, -.143, 1.262), .0215, .006, metal('#cfd3d8', .25), 'finger_ring') for dx in (.004,)]; kids.append(ball('stone', .0115, clay('#c23a22', rough=.2, coat=.6), (-.468, -.166, 1.254), (1, .6, 1), sub=2, amp=0))
        else:
            kids.append(hand(b(.064, (.12, -.3, .62), (1.15, .9, .85)), [], [(.12, -.3, .64), (.07, -.33, .66)], skin, 'hand_rest')); watch = solid('#15171b', .35)
            kids += [band((.21, -.235, .631), (.19, -.252, .629), .0555, .015, watch, 'watch_strap', 1), puck('watch', .036, .02, watch, (.2, -.262, .684), (R(26), 0, 0), amp=0, edge=.004), puck('watch_dial', .027, .004, solid('#2b3440', .2), (.2, -.267, .6945), (R(26), 0, 0), amp=0, edge=.001)]
        for o in kids: o.parent = g; o.location = o.location - sh
    parts.append(merge('het_legs', [b(.19, (0, 0, .55), (1.02, 1, .6)), t([(.1, 0, .55), (.13, -.28, .565), (.14, -.355, .44), (.14, -.34, .14)], .085), t([(-.1, 0, .55), (-.13, -.28, .565), (-.14, -.355, .44), (-.15, -.32, .14)], .085)], jeans, voxel=.0085, smooth=7))
    for s in (-1, 1): parts += [ball('shoe', .1, clay('#f2eadb'), (s * .148, -.385, .1), (.8, 1.42, .66), amp=.005), puck('sole', .1, .042, clay(CREAM), (s * .148, -.385, .03), edge=.014, n=40), puck('stripe', .1015, .011, clay(ORANGE), (s * .148, -.385, .036), edge=.004, n=40)] + [tube('lace', [(s * .148 - .04, y, z), (s * .148, y - .008, z + .012), (s * .148 + .04, y, z)], .0085, clay(ORANGE), n=8) for y, z in ((-.36, .163), (-.4, .157), (-.44, .142))]
    for o in parts:
        if o.name.startswith(('sole', 'stripe')) and len(o.data.vertices) and abs(o.location.y + .385) < 1e-6: o.scale = (.86, 1.52, 1)
    # head
    head = empty('het_head', (0, 0, 1.0), parent=root); H = Vector((0, 0, 1.0)); c0 = Vector((0, 0, 1.27))
    face = merge('het_face', [b(.282, (0, .005, 1.285), (1, .95, .95)), b(.2, (0, -.045, 1.128), (.95, .95, .88)), b(.055, (-.28, .015, 1.225), (.5, .9, 1.1)), b(.055, (.28, .015, 1.225), (.5, .9, 1.1)), t([(0, -.255, 1.29), (0, -.285, 1.225)], .021), b(.034, (0, -.29, 1.212), (1.12, .95, .85)), t([(0, 0, .93), (0, 0, 1.08)], .088)], skin, voxel=.0075, smooth=7); sf = Surface(face)
    hp = [face] + features(sf, .102, 1.268, (1.124, .097, .058, .036), clay('#c27a69', rough=.5), (((.05, 1.372), (.105, 1.385), (.168, 1.36)), .0148, hair), clay('#dd8a69'))
    lerp = lambda pts, x: next((a[1] + (q[1] - a[1]) * (x - a[0]) / (q[0] - a[0]) for a, q in zip(pts, pts[1:]) if x <= q[0]), pts[-1][1]); c = (0, 0, 1.2)
    up, down = ((0, -40), (14, -40), (24, -33), (34, -29), (52, -27), (68, -17), (78, 2), (86, 26)), ((0, -76), (30, -70), (54, -60), (72, -44), (80, -14), (86, 4))
    hp.append(patch('beard', lambda u, v: sf.toward(c, (u - .5) * 172, lerp(down, abs(u - .5) * 172) * (1 - v) + lerp(up, abs(u - .5) * 172) * v), beard, .0085, 48, 12, edge=.1, rough=.006))
    for s in (-1, 1): hp.append(tube('moustache', [sf.front(s * x, z)[0] + Vector((0, -.004, 0)) for x, z in ((.003, 1.161), (.042, 1.166), (.086, 1.156), (.116, 1.126), (.122, 1.086))], .0125, beard, n=10, taper=lambda u: 1.15 - .62 * u))
    hp.append(ball('soul_patch', .0125, beard, sf.front(0, 1.043)[0], (1.3, .45, .8), sub=3, amp=.05))
    # clear acetate glasses
    clear, pin = solid('#bcc3d1', .1, coat=.9), metal('#dfe3e8', .2); y = min(sf.front(s * .1, 1.27)[0].y for s in (-1, 1)) - .036
    for s in (-1, 1):
        pts = [(s * .104 + .078 * math.copysign(abs(math.cos(a)) ** .62, math.cos(a)), 1.262 + .064 * math.copysign(abs(math.sin(a)) ** .62, math.sin(a)) + .006 * (math.sin(a) > 0)) for a in (TAU * (k + .5) / 20 for k in range(20))]
        hp.append(tube('frame', [(x, y + 1.05 * max(0, abs(x) - .06) ** 2 / .3, z) for x, z in pts], .0088, clear, closed=True, res=3, n=10, flat=.8)); hp.append(tube('temple', [(s * .184, y + .055, 1.292), (s * .25, y + .15, 1.292), (s * .297, -.03, 1.28), (s * .298, .04, 1.255)], .0095, clear, n=10, flat=.8))
        hp.append(ball('pin', .0062, pin, (s * .172, y + .031, 1.302), (1, .6, 1), sub=2, amp=0)); hp.append(ball('stud', .0125, GOLD(), (s * .302, -.015, 1.178), sub=3, amp=0))
    hp.append(tube('bridge', [(-.028, y, 1.275), (0, y - .006, 1.288), (.028, y, 1.275)], .0095, clear, n=10))
    # hair: faded at the sides, thick on top, lifted at the front and swept over to one side
    on = lambda d, r: c0 + Vector((0, .008, .012)) + d.normalized() * r; fade = clay('#3b2c26', rough=.75, sss=0, coat=0)
    hp.append(ball('hair_cap', .286, hair, (0, .044, 1.316), (.99, .96, .93), amp=0, sub=5))
    for s in (-1, 1):
        hp.append(patch('fade', lambda u, v, s=s: sf.toward(c0, s * (76 + 84 * u), (6 - 34 * u ** .8) * (1 - v) + 34 * v), fade, .012, 22, 10, edge=.12, rough=.004))
        for k in range(6): a = 74 + k * 17; hp.append(tube('side', [on(way(s * a, 24 + 3 * (k % 2)), .291), on(way(s * (a + 5), 40), .309), on(way(s * (a + 12), 58), .312)], .03, hair, n=10, taper=lambda u: .45 + .75 * u))
    for k in range(9): a = 122 + k * 14.5; hp.append(tube('back', [on(way(a, 66), .296), on(way(a + 3, 34), .311), on(way(a + 5, -4 - 5 * (k % 2)), .291)], .035, hair, n=10, taper=lambda u: 1.15 - .75 * u ** 1.6))
    for k in range(9): a = -44 + k * 11; hp.append(tube('root', [on(way(a, 42 + 3 * math.cos(R(a * 2))), .283), on(way(a + 7, 51), .309), on(way(a + 16, 62), .318)], .028, hair, n=10, taper=lambda u: .5 + .6 * u))
    N = 40
    for k in range(N):      # each lock starts at the parting, rises over the top and comes down to a point on the far side
        f = k / (N - 1) * 5; tip = rng.uniform(-1, 1); short = k % 4 == 1; d0, d1, d2 = way(-52 - 15 * f, 44 + 2.5 * f), way(2 + 6 * tip, 51 + 16.5 * f), way((34 if short else 55) + 15 * f + 8 * tip, 43 - 2 * f + 5 * tip)
        lift = (.040, .078, .088, .072, .052, .034)[min(5, round(f))] + .014 * (k % 2) + .008 * tip; hp.append(tube('lock', [on(d0.slerp(d1, v).slerp(d1.slerp(d2, v), v), .287 + lift * math.sin(math.pi * v ** .8) ** .85 + (.045 if short else .024) * v ** 2) for v in (0, .14, .3, .48, .66, .84, 1)], .036, hair, n=12, res=6, taper=lambda v: .45 + .68 * math.sin(math.pi * min(1, .1 + v * .6)) - .85 * max(0, v - .5) ** 1.15))
    for a, e, da, dn in ((20, 50, 22, 15), (32, 47, 20, 19), (43, 45, 17, 17), (6, 52, 22, 11)): hp.append(tube('stray', [on(way(a - 22, e + 6), .33), on(way(a - 6, e + 1), .338), on(way(a + da * .6, e - dn * .55), .322), on(way(a + da, e - dn), .3)], .0245, hair, n=10, taper=lambda v: 1.05 - .85 * v ** 1.4))
    for o in parts: o.parent = root
    for o in hp: o.parent = head; o.location = o.location - H
    ch = empty('chair', (at[0] - size * .04 * math.sin(yaw), at[1] + size * .04 * math.cos(yaw), at[2]), (0, 0, yaw)); ch.scale = (size,) * 3; shellm, leg = solid('#1d2838', .55), metal('#8d97a6', .28)
    rbox('seat', (.54, .5, .08), shellm, (0, .02, .43), r=.038, parent=ch, seg=3); rbox('back', (.52, .07, .58), shellm, (0, .3, .83), (R(-6), 0, 0), r=.034, parent=ch, seg=3)
    tube('spine', [(0, .22, .41), (0, .34, .47), (0, .345, .68)], .022, leg, parent=ch); tube('stem', [(0, .02, .42), (0, .02, .1)], .028, leg, parent=ch)
    for s in (-1, 1): rbox('arm', (.06, .26, .03), shellm, (s * .29, .03, .62), r=.013, parent=ch); tube('arm_post', [(s * .27, .08, .43), (s * .29, .08, .61)], .014, leg, parent=ch)
    for k in range(5): a = TAU * k / 5 + .3; tube('foot', [(0, .02, .1), (.3 * math.cos(a), .02 + .3 * math.sin(a), .06)], .018, leg, parent=ch); ball('wheel', .03, solid(INK), (.3 * math.cos(a), .02 + .3 * math.sin(a), .03), parent=ch, sub=3, amp=0)

def wife(at, yaw, size):
    """Het's wife: long wavy hair combed back, a marigold kurta with white embroidery, a dupatta over both arms, and her chin on her hands. She sits .47 units up."""
    root = empty('her', at, (0, 0, yaw)); root.scale = (size,) * 3; K = 1 / size; parts = []; clay = lambda c, **k: _clay(c, scale=K, lump=.55, **k)
    kurta, trim, pants = clay('#d5830f', print_=.3), clay('#f4efe4', rough=.35, coat=.3), clay('#ecdcba', print_=.3); skin = clay('#cd9068', sss=.22, print_=.35); hair = clay('#231714', rough=.5, print_=.15, coat=.08, sss=0); shawl, gold = clay('#e3a42b', print_=.25), clay('#f3dda4', rough=.45, coat=.15); silver = metal('#cfd3d8', .25)
    body = merge('her_body', [b(.168, (0, .02, .77), (1.02, .84, 1.2)), b(.145, (0, .01, .885), (1.2, .8, .6)), b(.2, (0, .0, .57), (1.06, .98, .56)), t([(-.09, 0, .565), (-.1, -.29, .565)], .1), t([(.09, 0, .565), (.1, -.29, .565)], .1), b(.2, (0, -.17, .57), (1.02, 1.2, .42)), b(.1, (0, -.352, .47), (2.02, .8, 1.15)), t([(-.13, -.362, .5), (-.145, -.378, .33)], .066), t([(.13, -.362, .5), (.145, -.378, .33)], .066), b(.1, (0, -.375, .37), (1.95, .62, .75))], kurta, voxel=.0075, smooth=9); parts.append(body); sf = Surface(body)
    v_ = lambda x: .848 + 1.7 * abs(x)
    parts.append(patch('neck_v', lambda u, v: sf.front((u - .5) * .165 * v ** .9, .848 + .14 * v), skin, .005, 12, 10))
    edge = [sf.front(x, v_(x)) for x in (-.083 + .0083 * k for k in range(21))]; parts.append(strip('neck_trim', edge, .017, .008, trim, .003)); parts += [ball('bead', .0062, silver, p + n * .013, sub=2, amp=0) for p, n in edge[::2]]
    # embroidery: a lotus with a trail above and below it, and small flowers scattered over the cloth
    def drop(x, z, r, m, tall=1.0, turn=0): p, n = sf.front(x, z); return ball('stitch', r, m, p + n * .002, (1, .45, tall), (0, R(turn), 0), sub=2, amp=0)
    grey = clay('#8d97a3', rough=.35, coat=.3)
    parts += [drop(0, .735, .014, clay('#a9c9e6', rough=.3), 1.5)] + [drop(s * x, z, r, m, 1.9, s * a) for s in (-1, 1) for x, z, r, m, a in ((.021, .727, .0105, trim, 28), (.038, .715, .0095, silver, 52), (.03, .755, .0075, grey, 20), (.02, .695, .008, trim, 120), (.013, .782, .0065, trim, 12), (.026, .8, .0052, silver, 30))] + [drop(0, z, r, trim, 1.4) for z, r in ((.768, .0078), (.79, .0062), (.812, .0052), (.7, .0078), (.678, .0062), (.66, .0048), (.645, .0038))]
    for x, z in ((-.095, .8), (.1, .77), (-.1, .69), (.095, .66), (-.17, .57), (.17, .57), (-.06, .5), (.07, .47), (-.15, .42), (.155, .4), (0, .4)): parts += [drop(x + .0095 * math.cos(TAU * k / 4 + .6), z + .0095 * math.sin(TAU * k / 4 + .6), .0052, trim) for k in range(4)]
    parts.append(strip('hem', [sf.near((.27 * math.sin(R(a)), -.35 - .16 * math.cos(R(a)), .302)) for a in range(-100, 101, 10)], .024, .007, trim, .002))
    parts.append(tube('necklace', [sf.front(x, .912 + 5.4 * x * x)[0] + Vector((0, -.011, 0)) for x in (-.088, -.06, -.03, 0, .03, .06, .088)], .0038, GOLD(), n=7)); parts += [ball('pendant', .0075, glow('#dff1ff', .9), sf.front(x, .908)[0] + Vector((0, -.015, 0)), sub=2, amp=0) for x in (-.012, 0, .012)]
    # arms up, chin on the backs of the hands
    for s in (-1, 1):
        arm = [(s * .15, 0, .885), (s * .29, -.045, .775), (s * .365, -.13, .74), (s * .305, -.215, .83), (s * .22, -.255, .905)]
        cloth = merge('her_sleeve', [t(arm[:3] + [(s * .345, -.168, .782)], .064), b(.07, arm[0])], kurta, voxel=.0075, smooth=6); parts.append(cloth); parts.append(merge('her_arm', [t(arm[2:], .044, taper=lambda u: 1.08 - .24 * u)], skin, voxel=.0075, smooth=5))
        parts += [band((s * .349, -.158, .772), (s * .34, -.17, .787), .0655, .0095, trim, 'cuff'), band((s * .343, -.17, .784), (s * .333, -.18, .798), .062, .005, silver, 'cuff')]
        lift = .012 * (s > 0); palm = b(.05, (s * .165, -.262, .95 + lift), (1.25, .92, .5)); parts.append(hand(palm, [[(s * .125, -.23 - .024 * k, .96 + lift), (s * (.03 + .008 * abs(k - 1.5)), -.226 - .025 * k, .968 + lift)] for k in range(4)], [(s * .165, -.22, .957), (s * .118, -.2, .98)], skin, 'her_hand'))
        parts += [ball('nail', .0135, clay('#b8245a', rough=.2, coat=.7), (s * (.022 + .008 * abs(k - 1.5)), -.228 - .025 * k, .978 + lift), (1, .8, .55), sub=2, amp=0) for k in range(4)]
        if s > 0: parts += [band((.262, -.238, .87), (.25, -.243, .879), .043, .0105, clay('#c99567'), 'watch_strap'), puck('watch', .026, .014, metal('#d8a26a', .25), (.262, -.282, .888), (R(76), 0, R(14)), amp=0, edge=.003), puck('watch_dial', .02, .003, solid('#f1e8dc', .3), (.2642, -.2905, .89), (R(76), 0, R(14)), amp=0, edge=.001)]
        else: parts += [band((-.268, -.234, .865), (-.26, -.238, .872), .043, .007, clay('#c22a22'), 'thread_band'), band((-.257, -.24, .876), (-.249, -.244, .883), .042, .006, clay('#1d191b'), 'thread_band')]
    # the dupatta: gathered behind her back, falling from both arms
    parts.append(tube('shawl_back', [(-.345, -.08, .765), (-.29, .06, .8), (-.16, .175, .8), (0, .205, .78), (.16, .175, .8), (.29, .06, .8), (.345, -.08, .765)], .062, shawl, n=16, flat=.62))
    for s in (-1, 1):
        def cloth(u, v, s=s): w = .13 + .1 * v ** .8; f = math.sin(u * 13 + s * .9 + v * .8); return Vector((s * (.383 + .02 * v) + u * w, -.075 - .06 * v ** .7 + (.016 + .018 * v) * f - .03 * (1 - (2 * u) ** 2), .815 - .5 * v + .014 * math.cos(u * 11) - .035 * (2 * u) ** 2 * (1 - v)))
        bm = bmesh.new(); nu, nv = few(36, 22), few(28, 16); g = [[bm.verts.new(cloth(i / nu - .5, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
        for j in range(nv):
            for i in range(nu): f = bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i])); f.material_index = 1 if (j + .5) / nv > .84 or .74 < (j + .5) / nv < .78 else 0
        o = obj('shawl_fall', bm, shawl); o.data.materials.append(gold); m = o.modifiers.new('thick', 'SOLIDIFY'); m.thickness = .016; m.offset = 0; parts.append(o)
        parts += [ball('buti', r, gold, cloth(u, v) + Vector((du * r * 1.5, -.011, dv * r * 1.5)), (.9, .4, .9), sub=2, amp=0) for u, v, r in ((-.24, .2, .0075), (.12, .27, .0075), (.3, .42, .0075), (-.1, .44, .0075), (-.32, .58, .0075), (.13, .6, .0075)) for du, dv in ((0, 1), (0, -1), (1, 0), (-1, 0))]
    # legs and gold slippers
    for s in (-1, 1): parts += [merge('her_leg', [t([(s * .115, -.345, .4), (s * .112, -.352, .24), (s * .108, -.345, .115)], .056, taper=lambda u: 1.1 - .32 * u)], pants, voxel=.0085, smooth=6), ball('shoe', .078, clay('#b06a2c', rough=.4, coat=.2), (s * .108, -.385, .062), (.72, 1.5, .62), amp=.004), strip('shoe_trim', [(Vector((s * .108 + .052 * math.sin(R(a)), -.372 - .06 * math.cos(R(a)), .098)), Vector((0, -.2, 1)).normalized()) for a in range(-90, 91, 20)], .012, .006, gold)]
    # head, tilted toward him
    H = Vector((0, 0, 1.0)); head = empty('her_head', H, (0, R(-9), 0), parent=root); c0 = Vector((0, 0, 1.265))
    face = merge('her_face', [b(.28, (0, .005, 1.275), (1.0, .95, .95)), b(.21, (0, -.045, 1.15), (1.09, .95, .8)), b(.05, (-.28, .02, 1.22), (.5, .9, 1.1)), b(.05, (.28, .02, 1.22), (.5, .9, 1.1)), t([(0, -.258, 1.275), (0, -.28, 1.215)], .018), b(.033, (0, -.286, 1.205), (1.15, .9, .82)), t([(0, 0, .93), (0, 0, 1.08)], .078)], skin, voxel=.0075, smooth=7); sf = Surface(face)
    hp = [face] + features(sf, .102, 1.258, (1.127, .086, .05, .032), clay('#b84a50', rough=.4, coat=.15), (((.052, 1.36), (.105, 1.373), (.166, 1.345)), .0095, clay('#33221c', sss=0)), clay('#d97a5c'), hair)
    hp += [ball('stud', .0115, glow('#eef6ff', 1.1), (s * .294, -.03, 1.172), sub=2, amp=0) for s in (-1, 1)]
    on = lambda d, r: c0 + Vector((0, .008, .01)) + d.normalized() * r; hp.append(ball('hair_cap', .284, hair, (0, .05, 1.3), (1.02, .97, .95), amp=0, sub=5)); crown = way(180, 28)
    for k in range(35):      # combed straight back from a high hairline
        a = -102 + k * 6; e = 49 if abs(a) < 30 else 49 - (abs(a) - 30) * .66; d0 = way(a, e); q = way(180 - 46 * math.sin(R(a * .9)) ** 1, 14)
        hp.append(tube('strand', [on(d0.slerp(q, v), .291 + .024 * math.sin(math.pi * min(1, .1 + v * .8)) + .004 * (k % 2)) for v in (0, .15, .36, .6, .82, 1)], .0265, hair, n=10, res=6, taper=lambda v: .55 + .65 * math.sin(math.pi * min(1, .12 + v * .7)) ** .7))
    fall = lambda pts, r0, r1: t(pts, r0, taper=lambda u: 1 - (1 - r1 / r0) * u)      # her hair hangs from the back of the head: one soft mass, then waves laid over it
    parts.append(merge('her_hair_back', [fall([(0, .13, 1.27), (0, .22, 1.05), (0, .26, .8), (0, .24, .54)], .15, .08), fall([(-.13, .1, 1.24), (-.19, .16, 1.02), (-.2, .2, .82), (-.14, .22, .6)], .1, .05), fall([(.13, .1, 1.24), (.2, .13, 1.02), (.2, .18, .82), (.13, .22, .58)], .1, .05), fall([(.2, .06, 1.22), (.262, .0, 1.06), (.25, -.085, .95), (.215, -.14, .83), (.2, -.165, .72), (.19, -.185, .63)], .07, .034)], hair, voxel=.009, smooth=5))
    for k in range(13):      # waves down her back
        x = -.24 + k * .04; y = .1 + .2 * (1 - (x / .3) ** 2); parts.append(tube('wave', [(x * .86, y - .04, 1.24), (x * 1.02 + .014, y + .03, 1.02), (x * 1.0 - .022, y + .055, .84), (x * .88 + .02, y + .06, .67), (x * .7 - .012, y + .05, .5 + .03 * (k % 3))], .034, hair, n=10, res=6, taper=lambda v: 1.1 - .72 * v ** 2))
    for k in range(7):      # and over one shoulder
        a = TAU * k / 7; dx, dy = .05 * math.cos(a), .042 * math.sin(a); w = .016 * (1 if k % 2 else -1); parts.append(tube('lock', [(.205 + dx * .8, .05 + dy, 1.23), (.268 + dx + w, -.005 + dy, 1.06), (.256 + dx - w, -.09 + dy, .95), (.222 + dx + w * 1.3, -.145 + dy, .83), (.208 + dx * .9 - w * 1.3, -.17 + dy, .72), (.192 + dx * .7 + w * 1.4, -.19 + dy * .8, .62), (.205 + dx * .3 - w, -.2 + dy * .5, .55 + .014 * k)], .03, hair, n=10, res=6, taper=lambda v: 1.05 - .72 * v ** 2.4))
    for k in range(4): parts.append(tube('wisp', [(-.2 - .012 * k, .02 + .04 * k, 1.24), (-.262 - .008 * k, .05 + .035 * k, 1.08), (-.25 + .012 * (k % 2), .09 + .03 * k, .93), (-.262, .1 + .03 * k, .8), (-.225, .13 + .02 * k, .68 + .02 * k)], .033, hair, n=9, taper=lambda v: 1.1 - .72 * v ** 2))
    for o in parts: o.parent = root
    for o in hp: o.parent = head; o.location = o.location - H

def books(at, yaw, size, height):
    """What she sits on: his runbooks."""
    root = empty('books', at, (0, 0, yaw)); z = 0; page = solid('#efe6d3', .9, grain=.2, gscale=900); T = height / 3
    for k, (w, d, col, title) in enumerate(((.62, .52, '#2f5f8f', 'RUNBOOKS'), (.58, .5, '#2f7a62', 'KUBERNETES'), (.55, .47, '#b8472a', 'POSTMORTEMS'))):
        w, d = w * size, d * size; g = empty('book', (0, 0, z), (0, 0, R((-5, 4, -2)[k])), parent=root); cover = solid(col, .6, grain=.1); c = T * .1
        rbox('pages', (w * .95, d * .93, T - 2 * c), page, (0, .002, T / 2), r=.0004, parent=g)
        for zz in (c / 2, T - c / 2): rbox('cover', (w, d, c), cover, (0, 0, zz), r=.0006, parent=g)
        rbox('spine', (w, c * 1.2, T), cover, (0, -d / 2 + c * .4, T / 2), r=.0006, parent=g); text('title', title, T * .52, .0006, solid('#f3e7cc', .5), FONT, (0, -d / 2 - c * .25, T / 2), bevel=0, parent=g); z += T
    return root

def watchdog(at, yaw, size):
    clay = lambda c, **k: _clay(c, scale=1 / size, lump=.55, **k); d = empty('watchdog', at, (0, 0, yaw)); d.scale = (size,) * 3; fur = clay('#c4894f', print_=.3); dark = clay('#6e4430', print_=.3); eye = clay('#17111a', rough=.08, sss=0, coat=.6)
    b = lambda r, loc, s=(1, 1, 1): ball('p', r, None, loc, s, amp=.008, sub=5); t = lambda pts, r: tube('p', pts, r, None, n=16)
    parts = [merge('dog_body', [b(.18, (.16, .05, .16), (1.15, .95, .88)), b(.165, (-.04, .03, .17), (1.2, .92, .9)), b(.11, (.2, -.1, .1), (1.4, .8, .85)), t([(-.12, .01, .2), (-.19, -.015, .29)], .095),
        t([(-.1, -.06, .14), (-.17, -.2, .06), (-.21, -.31, .045)], .046), t([(.0, -.08, .12), (-.05, -.23, .055), (-.09, -.33, .045)], .046)], fur, voxel=.0072, smooth=9),
        ring('collar', .108, .016, solid(ORANGE, .5), k=16, loc=(-.175, -.015, .275), rot=(R(12), R(-24), 0)), ball('tag', .022, glow('#4fe0a0', 4), (-.215, -.125, .235), (1, .5, 1), sub=3, amp=0)]
    neck = Vector((-.2, -.02, .31)); hd = empty('dog_head', neck, parent=d)
    head = [merge('dog_face', [b(.135, (-.235, -.045, .385), (1, .95, .95)), b(.07, (-.31, -.13, .345), (1.05, 1.15, .82))], fur, voxel=.0072, smooth=9),
        tube('ear', [(-.15, .03, .47), (-.105, .03, .42), (-.1, .01, .33)], .052, dark, flat=.42, taper=lambda u: .7 + .5 * u, n=14), tube('ear', [(-.3, .055, .485), (-.355, .075, .44), (-.375, .06, .35)], .052, dark, flat=.42, taper=lambda u: .7 + .5 * u, n=14),
        ball('dog_nose', .024, eye, (-.352, -.203, .365), (1.15, .8, .8), amp=0), ball('dog_eye', .0185, eye, (-.245, -.17, .42), (1, .6, 1.2), amp=0, sub=4), ball('dog_eye', .0185, eye, (-.348, -.118, .42), (1, .6, 1.2), amp=0, sub=4)]
    tl = Vector((.32, .1, .15)); tail = empty('dog_tail', tl, parent=d); w = tube('tail', [(.32, .1, .15), (.45, .08, .18), (.5, -.01, .26), (.47, -.08, .33)], .034, fur, taper=lambda u: 1 - .45 * u, n=14); w.parent = tail; w.location = w.location - tl
    for o in parts: o.parent = d
    for o in head: o.parent = hd; o.location = o.location - neck
