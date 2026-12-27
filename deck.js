// The deck: a desk you can look around. Shapes and light come from scene/bake.py; everything that moves is lit and posed here.
// x is right, y is away from you, z is up, in metres. app.js owns the page and calls start().
import * as THREE from 'three';
import { LineSegments2 } from 'three/addons/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/addons/lines/LineSegmentsGeometry.js';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';
import { paintLive, paintLab, paintShipped, NIGHT } from '/screens.js';

const { PI, sin, cos, abs, min, max, floor, hypot } = Math, TAU = PI * 2, RAD = PI / 180;
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), mix = (a, b, t) => a + (b - a) * t, clamp = (x, a = 0, b = 1) => min(b, max(a, x)), smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const still = matchMedia('(prefers-reduced-motion: reduce)');

// Where the camera goes for each thing: yaw and pitch in degrees, and how much air to leave round it.
const VIEWS = {
  screen_live: [13, 2, 1.12], screen_lab: [-1, 2, 1.12], screen_ship: [-17, 2, 1.14], id_rail: [-6, 0, 1.16], medal_rail: [4, 0, 1.3], hologram: [-6, 9, 1.2], servers: [-21, 13, 1.22], scratchpad: [8, 74, 1.12], resume: [-9, 74, 1.12],
  coffee: [6, 26, 1.7], switch: [-9, 32, 1.8], het: [2, 8, 1.12], her: [-2, 8, 1.12], watchdog: [12, 14, 1.4], keyboard: [2, 44, 1.2], note_1: [0, 0, 1.5], note_2: [0, 0, 1.5], note_3: [0, 0, 1.5], sign: [0, 0, 1.25], window: [0, 2, 1.1], waste: [0, 76, 1.25],
};
const HERO = { target: V(0, .2, .335), yaw: 0, pitch: 10.9, dist: 2.139 }, FOV = 36.2, FREE = { yaw: 58, low: 2, high: 58, near: .32, far: 2.7 };

// The logo is the biggest status light in the room: green, orange while something is being fixed (or only the lab is broken), red when something is down.
// The paint is a shade darker than the brand green #10b981, because the desk lamp and its own glow lift it.
const LOGO = ['#067f53', '#f26a12', '#e01f0c'].map((c) => new THREE.Color(c)), GLOW = [['#0fd07f', 3.2], ['#ff5a10', 2.8], ['#ff2410', 3]].map(([c, k]) => new THREE.Color(c).multiplyScalar(k));

// Blender's AgX view with its high-contrast look, fitted to 512 colours rendered by Blender: 2% off on average.
THREE.ShaderChunk.tonemapping_pars_fragment = THREE.ShaderChunk.tonemapping_pars_fragment.replace('vec3 CustomToneMapping( vec3 color ) { return color; }', `
vec3 CustomToneMapping( vec3 c ) {
  const mat3 A = mat3(.6274,.0691,.0164,.3293,.9195,.0880,.0433,.0113,.8956), B = mat3(1.6605,-.1246,-.0182,-.5876,1.1329,-.1006,-.0728,-.0083,1.1187);
  const mat3 I = mat3(.856627153,.137318973,.111898213,.095121241,.761241991,.076799419,.048251606,.101439036,.811302368), O = mat3(1.127100582,-.141329763,-.141329763,-.110606643,1.157823702,-.110606643,-.016493939,-.016493939,1.251936407);
  c = log2( max( I * ( A * ( c * toneMappingExposure ) ), 1e-10 ) );
  float l = dot( c, vec3( .2126, .7152, .0722 ) ); c = ( l + ( c - l ) * .95 + 1.65 ) * 1.4 - 1.65;
  c = clamp( ( c + 12.47393 ) / 16.5, 0., 1. ); vec3 q = c * c, r = q * q;
  c = 15.5 * r * q - 40.14 * r * c + 31.96 * r - 6.868 * q * c + .4298 * q + .1191 * c - .00232;
  return clamp( B * pow( max( O * c, 0. ), vec3( 2.2 ) ), 0., 1. );
}`);

export async function start({ canvas, onPick = () => {}, onHover = () => {}, onPhase = () => {}, onPage = () => {}, onReady = () => {} }) {
  const gl = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  gl.toneMapping = THREE.CustomToneMapping; gl.toneMappingExposure = 2 ** .4; gl.setClearColor('#04070c'); gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFSoftShadowMap; gl.shadowMap.autoUpdate = false;
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(FOV, 1, .02, 14); cam.up.set(0, 0, 1);
  const url = (f) => `/assets/deck/${f}`, load = new THREE.TextureLoader();
  const pic = async (f, { srgb = true, repeat = false, mips = true, flip = true } = {}) => {
    const t = await load.loadAsync(url(f)); t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.flipY = flip; t.anisotropy = mips ? min(8, gl.capabilities.getMaxAnisotropy()) : 1; t.generateMipmaps = mips; if (!mips) t.minFilter = THREE.LinearFilter; if (repeat) { t.wrapS = THREE.MirroredRepeatWrapping; t.wrapT = THREE.RepeatWrapping; } return t;
  };
  const lightmap = (f) => pic(f, { srgb: false, mips: false });
  const [info, bin, prints, wood, city, roomLo, thingsLo, roomSign, thingsSign] = await Promise.all([fetch(url('deck.json')).then((r) => r.json()), fetch(url('deck.bin')).then((r) => r.arrayBuffer()), pic('prints.webp'), pic('wood.webp', { repeat: true }), pic('city.webp'), lightmap('light-night-room-lo.webp'), lightmap('light-night-things-lo.webp'), lightmap('light-sign-room.webp'), lightmap('light-sign-things.webp')]);

  // ---------- shapes ----------
  const bytes = new Uint8Array(bin);
  /** Undo bake.py's put(): columns of differences, low bytes first. */
  function read(at, n, comps, size, Out, step = comps) {
    const out = new Out(n * step), mask = size === 4 ? -1 : (1 << 8 * size) - 1;
    for (let c = 0; c < comps; c++, at += n * size) for (let i = 0, sum = 0; i < n; i++) { let d = 0; for (let b = 0; b < size; b++) d |= bytes[at + b * n + i] << 8 * b; sum = (sum + d) & mask; out[i * step + c] = sum; }
    return out;
  }
  const shape = {};
  for (const m of info.meshes) {
    const g = new THREE.BufferGeometry(), n = m.verts, p = new Float32Array(read(m.position, n, 3, 2, Uint16Array)), uv = new Float32Array(read(m.uv, n, 2, 2, Uint16Array)), c = read(m.color, n, 3, 1, Uint8Array), lin = new Uint16Array(n * 4);
    for (let i = 0; i < n * 3; i++) p[i] = m.lo[i % 3] + p[i] / 65535 * m.span;
    for (let i = 0; i < n * 2; i++) uv[i] *= m.wrap / 65535;
    for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) lin[i * 4 + k] = (c[i * 3 + k] / 255) ** 2 * 65535;
    const set = (k, a, s, norm) => g.setAttribute(k, new THREE.BufferAttribute(a, s, norm));
    set('position', p, 3); set('normal', read(m.normal, n, 3, 1, Int8Array, 4), 4, true); set('uv', uv, 2); set('light', read(m.uv1, n, 2, 2, Uint16Array), 2, true); for (let i = 3; i < lin.length; i += 4) lin[i] = 65535; set('color', lin, 4, true); set('kind', read(m.kind, n, 3, 1, Uint8Array, 4), 4, true);
    const idx = read(m.index, m.tris * 3, 1, 4, Uint32Array); g.setIndex(new THREE.BufferAttribute(n < 65536 ? new Uint16Array(idx) : idx, 1)); shape[m.name] = { g, m };
  }
  const place = (o, m) => { new THREE.Matrix4().fromArray(m).decompose(o.position, o.quaternion, o.scale); o.userData.rest = o.quaternion.clone(); o.userData.at = o.position.clone(); return o; };

  // ---------- surfaces ----------
  const U = { uMix: { value: V(1, 0, 0) }, uPhase: { value: 0 }, uHot: { value: 0 }, uHotA: { value: V() }, uHotB: { value: V() }, uBeacon: { value: V(1.01, .16, .36) }, uLogo: { value: LOGO[0].clone() }, uGlow: { value: GLOW[0].clone() }, uSignA: { value: V(...info.hits.sign.slice(0, 3)) }, uSignB: { value: V(...info.hits.sign.slice(3)) } }, tops = info.tops, black = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); black.needsUpdate = true;
  const sheet = (n) => ({ uN: { value: n === 'room' ? roomLo : thingsLo }, uA: { value: black }, uD: { value: black }, uS: { value: n === 'room' ? roomSign : thingsSign }, uSTop: { value: tops[`sign-${n}`] }, uTop: { value: V(tops[`night-${n}`], tops[`alarm-${n}`] || 1, tops[`dawn-${n}`] || 1) } }), sheets = { room: sheet('room'), things: sheet('things') };
  const HEAD_V = '#include <common>\nattribute vec4 kind; attribute vec2 light; varying vec3 vKind; varying vec2 vL; varying vec3 vW;', BODY_V = '#include <project_vertex>\nvKind = kind.xyz; vL = light; vW = ( modelMatrix * vec4( transformed, 1. ) ).xyz;';
  const HEAD_F = `#include <common>
    varying vec3 vKind; varying vec2 vL; varying vec3 vW; uniform vec3 uMix, uHotA, uHotB, uBeacon, uLogo, uGlow, uSignA, uSignB; uniform float uPhase, uHot;
    float hash( vec3 p ) { p = fract( p * .3183099 + .1 ); p *= 17.; return fract( p.x * p.y * p.z * ( p.x + p.y + p.z ) ); }
    float grain( vec3 p ) { vec3 i = floor( p ), f = fract( p ); f = f * f * ( 3. - 2. * f ); return mix( mix( mix( hash( i ), hash( i + vec3( 1, 0, 0 ) ), f.x ), mix( hash( i + vec3( 0, 1, 0 ) ), hash( i + vec3( 1, 1, 0 ) ), f.x ), f.y ), mix( mix( hash( i + vec3( 0, 0, 1 ) ), hash( i + vec3( 1, 0, 1 ) ), f.x ), mix( hash( i + vec3( 0, 1, 1 ) ), hash( i + 1. ), f.x ), f.y ), f.z ); }
    float hot() { vec3 d = max( uHotA - vW, vW - uHotB ); return uHot * ( 1. - smoothstep( 0., .012, max( d.x, max( d.y, d.z ) ) ) ); }`;
  /** Standing still: its light is baked, and lamps only add their shine. */
  const baked = (name, opts, grainy = '', pick = '') => {
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, metalness: 1, envMapIntensity: 1, dithering: true, ...opts });
    m.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, U, sheets[name]); s.vertexShader = s.vertexShader.replace('#include <common>', HEAD_V).replace('#include <project_vertex>', BODY_V);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', HEAD_F + '\nuniform sampler2D uN, uA, uD, uS; uniform vec3 uTop; uniform float uSTop; vec3 lit( sampler2D t, float k ) { return pow( texture2D( t, vL ).rgb, vec3( 2.2 ) ) * k; }')
        .replace('#include <map_fragment>', pick || '#include <map_fragment>').replace('#include <color_fragment>', '#include <color_fragment>\n' + grainy).replace('#include <roughnessmap_fragment>', 'float roughnessFactor = roughness * vKind.x;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = metalness * vKind.y;')
        .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
          float turn = atan( vW.y - uBeacon.y, vW.x - uBeacon.x ) - uPhase; vec3 red = uMix.y > 0. ? lit( uA, uTop.y ) * uMix.y * ( .28 + 2.4 * pow( .5 + .5 * cos( turn ), 9. ) ) : vec3( 0. );
          vec3 night = lit( uN, uTop.x ) * uMix.x, bakedLight = night + red + lit( uS, uSTop ) * uGlow + ( uMix.z > 0. ? lit( uD, uTop.z ) * uMix.z : vec3( 0. ) ); float seen = clamp( dot( bakedLight, vec3( .3, .5, .2 ) ) * 2.6, 0., 1. );
          reflectedLight.directDiffuse = vec3( 0. ); reflectedLight.indirectDiffuse = bakedLight * material.diffuseColor * ( 1. + .9 * hot() ); reflectedLight.directSpecular *= seen * seen; reflectedLight.indirectSpecular *= .25 + .75 * seen;`);
    }; m.customProgramCacheKey = () => name + grainy + pick; return m;
  };
  /** Moving: lit by real lamps, set to match the bake. */
  const moving = (opts = {}, ink = '') => {
    const m = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 1, envMapIntensity: .8, dithering: true, ...opts });
    m.onBeforeCompile = (s) => { Object.assign(s.uniforms, U); s.vertexShader = s.vertexShader.replace('#include <common>', HEAD_V).replace('#include <project_vertex>', BODY_V); s.fragmentShader = s.fragmentShader.replace('#include <common>', HEAD_F).replace('#include <roughnessmap_fragment>', 'float roughnessFactor = roughness * vKind.x;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = metalness * vKind.y;').replace('#include <color_fragment>', '#include <color_fragment>\n' + ink).replace('#include <opaque_fragment>', 'outgoingLight += diffuseColor.rgb * .35 * hot(); if ( vKind.z > .9 ) outgoingLight = diffuseColor.rgb * 3.;\n#include <opaque_fragment>'); };
    m.customProgramCacheKey = () => 'moving' + ink; return m;
  };
  const FINE = 'float g1 = grain( vW * 700. ); diffuseColor.rgb *= mix( 1., .9 + .2 * g1, 1. - smoothstep( .5, 1.4, length( vViewPosition ) ) );';
  const PRINTED = 'if ( vKind.z > .5 ) diffuseColor *= texture2D( map, vMapUv );';      // only what has a picture on it
  const SIGN = 'if ( vKind.y < .5 && all( greaterThan( vW, uSignA ) ) && all( lessThan( vW, uSignB ) ) ) { diffuseColor.rgb = uLogo; totalEmissiveRadiance += uLogo * .3; }';      // the painted H, a little lit from inside
  const mats = {
    things: baked('things', { map: prints }, FINE + SIGN, PRINTED), wood: baked('things', { map: wood }), desk: baked('room', { map: wood }),
    wall: baked('room', {}, 'float w1 = grain( vW * vec3( 9., 1., 5. ) ), w2 = grain( vW * vec3( 70., 1., 130. ) ), w3 = grain( vW * 420. ); diffuseColor.rgb *= .84 + .2 * w1 + .09 * w2 + .07 * w3;'),
    clay: moving({ vertexColors: true }, 'float c1 = grain( vW * 260. ), c2 = grain( vW * 1300. ); diffuseColor.rgb *= .92 + .1 * c1 + .06 * c2;'),
    glow: new THREE.MeshBasicMaterial({ vertexColors: true }),
  };
  mats.glow.onBeforeCompile = (s) => { Object.assign(s.uniforms, U); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 kind; varying float vS; varying vec3 vW;').replace('#include <project_vertex>', '#include <project_vertex>\nvS = kind.x * 32.; vW = transformed;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vS; varying vec3 vW; uniform vec3 uMix, uGlow, uSignA, uSignB;').replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb *= vS * ( .15 + .85 * uMix.x ); if ( vS > 5. && all( greaterThan( vW, uSignA ) ) && all( lessThan( vW, uSignB ) ) ) diffuseColor.rgb = uGlow * 4.;'); };
  for (const n of ['wall', 'desk', 'things', 'wood', 'glow']) scene.add(new THREE.Mesh(shape[n].g, mats[n]));

  // ---------- figures ----------
  const body = {}, cast = (o) => { o.castShadow = o.receiveShadow = true; return o; };
  for (const { m, g } of Object.values(shape)) if (m.clay) body[m.name] = place(cast(new THREE.Mesh(g, mats.clay)), m.matrix);
  for (const { m } of Object.values(shape)) if (m.clay) (m.parent ? body[m.parent] : scene).add(body[m.name]);
  const seat = new THREE.Group(); seat.position.copy(body.het.position); scene.add(seat); for (const n of ['het', 'chair']) { seat.attach(body[n]); body[n].userData.rest = body[n].quaternion.clone(); body[n].userData.at = body[n].position.clone(); }
  body.her.userData.tall = body.her.scale.z;
  const Q = new THREE.Quaternion(), E = new THREE.Euler(), pose = (o, x = 0, y = 0, z = 0) => o.quaternion.copy(o.userData.rest).multiply(Q.setFromEuler(E.set(x, y, z)));
  // a small clay heart, for when the two of them look at each other
  const hs = new THREE.Shape(); hs.moveTo(0, -1); hs.bezierCurveTo(-.5, -.55, -1.15, -.1, -1.02, .5); hs.bezierCurveTo(-.9, 1.02, -.25, 1.05, 0, .52); hs.bezierCurveTo(.25, 1.05, .9, 1.02, 1.02, .5); hs.bezierCurveTo(1.15, -.1, .5, -.55, 0, -1);
  const heart = new THREE.Mesh(new THREE.ExtrudeGeometry(hs, { depth: .28, bevelThickness: .3, bevelSize: .16, bevelSegments: 5, curveSegments: 14 }).translate(0, 0, -.14).rotateX(PI / 2), new THREE.MeshStandardMaterial({ color: '#d8412f', roughness: .5, envMapIntensity: .8 })), between = body.het.getWorldPosition(V()).lerp(body.her.getWorldPosition(V()), .5); heart.visible = false; scene.add(heart);
  const button = place(new THREE.Mesh(shape.switch_button.g, new THREE.MeshStandardMaterial({ color: '#cf1f17', roughness: .28, envMapIntensity: 1.2 })), shape.switch_button.m.matrix), dome = place(new THREE.Mesh(shape.beacon_dome.g, new THREE.MeshStandardMaterial({ color: '#8f100b', roughness: .12, emissive: '#ff1a0d', emissiveIntensity: 0 })), shape.beacon_dome.m.matrix), brew = place(new THREE.Mesh(shape.coffee_top.g, new THREE.MeshStandardMaterial({ color: '#1a0c06', roughness: .09 })), shape.coffee_top.m.matrix); scene.add(button, dome, brew);

  // ---------- lamps, for whatever moves (watts and places as in scene/deck.py) ----------
  const lamps = [], lamp = (l, w, layer, at, to, col) => { l.color.setRGB(...col); l.position.set(...at); if (l.target) { l.target.position.set(...to); scene.add(l.target); } l.userData = { w, layer }; lamps.push(l); scene.add(l); return l; }, sun = () => new THREE.DirectionalLight();
  const key = lamp(new THREE.SpotLight('#fff', 1, 0, 79 * RAD, .35, 2), 56 / (4 * PI), 0, info.lights.key, [-.52, .2, .06], [1, .74, .47]); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.camera.near = .3; key.shadow.camera.far = 2; key.shadow.bias = -.0009; key.shadow.normalBias = .0032; key.shadow.radius = 2.5;
  lamp(sun(), 1.2, 0, info.lights.moon, [.1, -.4, 0], [.55, .72, 1]); lamp(sun(), .58, 0, info.lights.fill, [0, .2, .25], [.5, .66, 1]); lamp(sun(), .8, 0, info.lights.bounce, [-.1, .1, .1], [1, .82, .64]); lamp(sun(), 1.5, 0, [-.55, -1.3, .55], [-.14, 0, .12], [1, .88, .76]);      // the last one is only for the figures: a soft front light for faces
  const siren = lamp(new THREE.PointLight('#fff', 1, 0, 2), 9 / (4 * PI), 1, info.lights.alarm_beacon, null, [1, .05, .03]); lamp(sun(), .8, 1, info.lights.alarm_top, [0, .2, .1], [1, .07, .05]); lamp(sun(), 2.4, 2, info.lights.dawn_window, [-.4, -.3, .1], [1, .58, .32]); lamp(sun(), .88, 2, info.lights.dawn_sky, [0, .2, .2], [1, .8, .7]);

  // ---------- window ----------
  const [cw, , ch] = info.nodes.city.size, view = new THREE.Mesh(new THREE.PlaneGeometry(cw, ch).rotateX(PI / 2), new THREE.ShaderMaterial({ uniforms: { t: { value: city }, w: U.uMix }, vertexShader: 'varying vec2 v; void main() { v = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1. ); }',
    fragmentShader: `uniform sampler2D t; uniform vec3 w; varying vec2 v; void main() { vec3 c = texture2D( t, v ).rgb; float lamps = smoothstep( .32, .6, max( c.r, c.g * .9 ) ), up = smoothstep( .12, .95, v.y ); vec3 sky = mix( vec3( 1.5, .62, .24 ), vec3( .16, .3, .62 ), up ); float d = w.z, far = smoothstep( .02, .16, c.b ) ;
      vec3 day = mix( sky * .16, sky, smoothstep( .3, .75, v.y + ( c.b - .12 ) * 2. ) ); gl_FragColor = vec4( c * .9 * ( 1. - d * mix( .55, .85, lamps ) ) * ( .35 + .65 * max( w.x, d ) ) + day * d * ( 1. - lamps * .6 ), 1. );
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }` })); scene.add(place(view, info.nodes.city.matrix));

  // ---------- screens ----------
  const screens = {}, D = { live: null, lab: null, shipped: null, drill: null };
  for (const [n, w, h, paint] of [['live', 1200, 675, paintLive], ['lab', 1200, 675, paintLab], ['ship', 620, 1080, paintShipped]]) {
    const c = document.createElement('canvas'); c.width = w; c.height = h; const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = min(8, gl.capabilities.getMaxAnisotropy()); const node = info.nodes[`screen_${n}_screen`];
    const mesh = place(new THREE.Mesh(new THREE.PlaneGeometry(node.size[0], node.size[2]).rotateX(PI / 2), new THREE.MeshStandardMaterial({ color: '#020304', roughness: .14, emissive: '#fff', emissiveMap: t, emissiveIntensity: 1.6, envMapIntensity: .55 })), node.matrix); scene.add(mesh);
    screens[n] = { mesh, draw(time = 0) { paint(c.getContext('2d'), D, time); t.needsUpdate = true; } };
  }
  const repaint = (time) => { for (const s of Object.values(screens)) s.draw(time); };
  await Promise.all(['600 30px Archivo', '500 24px "JetBrains Mono"'].map((f) => document.fonts.load(f))); repaint(0);

  // ---------- paper ----------
  const sheetGeo = (nx, ny, w, h) => new THREE.PlaneGeometry(w, h, nx, ny), quiet = (g, rough = .85) => { const n = g.attributes.position.count, k = new Uint8Array(n * 4); for (let i = 0; i < n; i++) k[i * 4] = rough * 255; g.setAttribute('kind', new THREE.BufferAttribute(k, 4, true)); g.setAttribute('light', new THREE.BufferAttribute(new Uint16Array(n * 2), 2, true)); return g; };
  const TWO = 'if ( ! gl_FrontFacing ) diffuseColor.rgb = vec3( .82, .77, .66 ); diffuseColor.rgb *= .8;', papers = [];
  for (let i = 1; i <= 6; i++) {
    const n = info.nodes[`waste-${i}`], count = (n.nx + 1) * (n.ny + 1), flat = read(n.flat, count, 3, 2, Int16Array), ball = read(n.ball, count, 3, 2, Int16Array), g = new THREE.BufferGeometry(), pos = new Float32Array(count * 3), uv = new Float32Array(count * 2), idx = [], shade = new Float32Array(count * 3);
    for (let j = 0; j < count; j++) { const [x, y, w, h] = n.print; uv[j * 2] = x + (j % (n.nx + 1)) / n.nx * w; uv[j * 2 + 1] = 1 - y - h + floor(j / (n.nx + 1)) / n.ny * h; }
    for (let y = 0; y < n.ny; y++) for (let x = 0; x < n.nx; x++) { const a = y * (n.nx + 1) + x, b = a + n.nx + 1; idx.push(a, a + 1, b + 1, a, b + 1, b); }
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setAttribute('color', new THREE.BufferAttribute(shade, 3)); g.setIndex(idx); quiet(g);
    const mesh = place(cast(new THREE.Mesh(g, moving({ map: prints, side: THREE.DoubleSide, metalness: 0, vertexColors: true }, TWO))), n.matrix); mesh.frustumCulled = false; scene.add(mesh);
    const p = { i, mesh, open: n.open ? .82 : 0, rest: n.open ? .82 : 0, want: n.open ? .82 : 0, lift: 0, up: false, sharp: false, fold(t) {
      let reach = 0; for (let k = 0; k < count * 3; k += 3) { const fx = flat[k] / 32767 * .15, fy = flat[k + 1] / 32767 * .15, late = hypot(fx, fy) / .13, u = smooth(late * .45, .55 + late * .45, t), bx = ball[k] / 32767 * .15, by = ball[k + 1] / 32767 * .15, bz = ball[k + 2] / 32767 * .15, hump = sin(u * PI) * .02; pos[k] = mix(bx, fx, u); pos[k + 1] = mix(by, fy, u); pos[k + 2] = mix(bz, flat[k + 2] / 32767 * .15 * mix(1, .35, smooth(.85, 1, t)), u) + hump; const deep = mix(clamp(.18 + hypot(bx, by, bz) / .036, 0, 1), 1, u); shade[k] = shade[k + 1] = shade[k + 2] = deep; reach = min(reach, pos[k + 2]); }
      p.low = -reach; g.attributes.position.needsUpdate = g.attributes.color.needsUpdate = true; g.computeVertexNormals();
    } }; p.fold(p.open); papers.push(p);
  }
  // the pad: the top page bends over its wire and away; the next one is already under it
  const PW = .297, PH = .2138, SEG = 22, pad = place(new THREE.Group(), info.nodes.scratchpad.matrix), padTex = {}, padPic = (k) => padTex[k] ||= pic(`pad-${k}.webp`), PAGES = 10; scene.add(pad);
  const pageGeo = () => quiet(sheetGeo(12, SEG, PW, PH), .82), leaf = () => { const m = cast(new THREE.Mesh(pageGeo(), moving({ side: THREE.DoubleSide, metalness: 0 }, 'if ( ! gl_FrontFacing ) diffuseColor.rgb = vec3( .87, .84, .75 ); diffuseColor.rgb *= .82;'))); m.frustumCulled = false; pad.add(m); return m; }, page = leaf(), under = leaf(), flip = { k: 1, t: 0, to: 0, busy: false };
  function bend(mesh, t, z) {      // t 0 lies flat with one corner up; t 1 is over the back
    const p = mesh.geometry.attributes.position, row = 13, seg = PH / SEG; let y = PH / 2, h = z;
    for (let j = 0; j <= SEG; j++) { const v = j / SEG, a = PI * 1.03 * smooth(v * .34, .66 + v * .34, t); if (j) { y -= cos(a) * seg; h += sin(a) * seg; } for (let i = 0; i < row; i++) { const c = max(0, (i / 12 + v) / 2 - .55) ** 2 * .225 * (1 - t); p.setXYZ(j * row + i, (i / 12 - .5) * PW, y, h + c); } }
    p.needsUpdate = true; mesh.geometry.computeVertexNormals();
  }
  const wear = async (mesh, k) => { mesh.visible = k <= PAGES; if (!mesh.visible) return; const t = await padPic(k); mesh.material.map = t; mesh.material.needsUpdate = true; };
  bend(page, 0, .0112); bend(under, 0, .0108); wear(page, 1); under.visible = false;
  async function turn(step) {
    const k = flip.k + step; if (flip.busy || k < 1 || k > PAGES) return false; flip.busy = true;
    if (step > 0) { await wear(under, k); bend(under, 0, .0108); flip.t = 0; flip.to = 1; } else { await wear(under, flip.k); await wear(page, k); flip.t = 1; flip.to = 0; bend(page, 1, .0112); }
    flip.k = k; onPage(k, PAGES); padPic(min(PAGES, k + 1)); if (still.matches) flip.t = flip.to; return true;
  }

  // ---------- hologram ----------
  const holo = place(new THREE.Group(), info.nodes.hologram.matrix); scene.add(holo); const seg = (list) => { const a = []; for (const pts of list) for (let i = 1; i < pts.length; i++) a.push(...pts[i - 1], ...pts[i]); return a; }, circle = (r, z = 0, n = 48, f = (x, y, h) => [x, y, h]) => Array.from({ length: n + 1 }, (_, i) => f(r * cos(TAU * i / n), r * sin(TAU * i / n), z)), S = .072;
  const FIGURE = {
    globe() { const thin = [], bold = [], pt = [[22, -110], [48, -60], [10, -40], [-20, -85], [35, -150], [-5, -130]].map(([la, lo]) => V(cos(la * RAD) * cos(lo * RAD), cos(la * RAD) * sin(lo * RAD), sin(la * RAD)).multiplyScalar(S)); for (let a = -75; a <= 75; a += 15) (a ? thin : bold).push(circle(S * cos(a * RAD), S * sin(a * RAD))); for (let a = 0; a < 180; a += 15) thin.push(circle(S, 0, 48, (x, y) => [x * cos(a * RAD), x * sin(a * RAD), y]));
      for (const [a, b] of [[0, 1], [0, 2], [0, 3], [1, 4], [3, 5], [2, 3], [4, 5]]) bold.push(Array.from({ length: 13 }, (_, i) => pt[a].clone().lerp(pt[b], i / 12).setLength(S * (1 + .3 * sin(PI * i / 12) * pt[a].distanceTo(pt[b]) / S * .5)).toArray())); for (const p of pt) { const q = new THREE.Quaternion().setFromUnitVectors(V(0, 0, 1), p.clone().normalize()); bold.push(circle(.005, 0, 12, (x, y) => V(x, y).applyQuaternion(q).add(p).toArray())); } return [thin, bold]; },
    vault() { const thin = [], bold = []; for (let i = 0; i < 4; i++) (i % 3 ? thin : bold).push(circle(.052, -.062 + i * .024)); for (let a = 0; a < 12; a++) thin.push([[.052 * cos(TAU * a / 12), .052 * sin(TAU * a / 12), -.062], [.052 * cos(TAU * a / 12), .052 * sin(TAU * a / 12), .010]]); for (const [x, y, z, w] of [[-.026, -.01, .046, .03], [.024, .012, .066, .026], [-.004, .0, .028, .022]]) { bold.push([[x - w, y, z - .007], [x + w, y, z - .007], [x + w, y, z + .009], [x - w, y, z + .009], [x - w, y, z - .007]], [[x - w * .5, y, z - .007], [x - w * .62, y, z - .014], [x - w * .2, y, z - .007]]); thin.push([[x - w * .7, y, z + .003], [x + w * .6, y, z + .003]], [[x - w * .7, y, z - .002], [x + w * .2, y, z - .002]]); } return [thin, bold]; },
    radar() { const thin = [], bold = [circle(.078, -.02)]; for (const r of [.026, .052]) thin.push(circle(r, -.02)); for (let a = 0; a < 12; a++) thin.push([[0, 0, -.02], [.078 * cos(TAU * a / 12), .078 * sin(TAU * a / 12), -.02]]); for (let i = 0; i < 9; i++) thin.push([[0, 0, -.02], [.078 * cos(i * .05), .078 * sin(i * .05), -.02], [.074 * cos(i * .05), .074 * sin(i * .05), -.02 + .05 * (1 - i / 9)], [0, 0, -.02]]); for (const [a, r] of [[1.2, .05], [2.6, .066], [4.4, .034], [5.3, .06]]) { const x = r * cos(a), y = r * sin(a); bold.push(circle(.005, -.02, 12, (u, v, h) => [x + u, y + v, h]), [[x, y, -.02], [x, y, .02]], circle(.0025, .02, 8, (u, v, h) => [x + u, y + v, h])); } return [thin, bold]; },
    drill() { const thin = [], bold = []; for (let i = 0; i < 4; i++) (i % 3 ? thin : bold).push(circle(.036, -.036 + i * .024)); for (let a = 0; a < 10; a++) thin.push([[.036 * cos(TAU * a / 10), .036 * sin(TAU * a / 10), -.036], [.036 * cos(TAU * a / 10), .036 * sin(TAU * a / 10), .036]]); for (const o of [0, PI]) for (const r of [.066, .072]) { const arc = Array.from({ length: 25 }, (_, i) => { const a = o + i / 24 * 2.5; return [r * cos(a), r * sin(a), 0]; }); bold.push(arc); const e = o + 2.5; bold.push([[(r - .008) * cos(e), (r - .008) * sin(e), 0], [r * cos(e + .16), r * sin(e + .16), 0], [(r + .008) * cos(e), (r + .008) * sin(e), 0]]); } bold.push([[-.014, -.037, 0], [-.004, -.037, -.011], [.017, -.037, .014]]); return [thin, bold]; },
    kit() { const cube = (r) => { const c = [[-r, -r], [r, -r], [r, r], [-r, r], [-r, -r]]; return [c.map(([x, y]) => [x, y, -r]), c.map(([x, y]) => [x, y, r]), ...c.slice(0, 4).map(([x, y]) => [[x, y, -r], [x, y, r]])]; }, bold = cube(.05), thin = []; for (const x of [-1, 0, 1]) for (const y of [-1, 0, 1]) for (const z of [-1, 0, 1]) if (abs(x) + abs(y) + abs(z) > 1) for (const l of cube(.0115)) thin.push(l.map((p) => [p[0] + x * .0335, p[1] + y * .0335, p[2] + z * .0335])); return [thin, bold]; },
    helm() { const flat = (r, n, z) => circle(r, z, n, (x, y, h) => [x, h, y]), thin = [flat(.05, 56, -.006), flat(.05, 56, .006)], bold = [flat(.056, 56, -.006), flat(.056, 56, .006), flat(.014, 7, 0)]; for (let a = 0; a < 7; a++) { const t = TAU * a / 7 + PI / 2, u = [cos(t), sin(t)], n = [-sin(t) * .0035, cos(t) * .0035]; for (const s of [-1, 1]) thin.push([[u[0] * .014 + n[0] * s, 0, u[1] * .014 + n[1] * s], [u[0] * .05 + n[0] * s, 0, u[1] * .05 + n[1] * s]]); bold.push([[u[0] * .056, 0, u[1] * .056], [u[0] * .078, 0, u[1] * .078]], circle(.0045, 0, 10, (x, y) => [u[0] * .082 + x, 0, u[1] * .082 + y])); } return [thin, bold]; },
  };
  const line = (w, col) => new LineMaterial({ color: col, linewidth: w, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }), thinMat = line(1.1, '#2fbf98'), boldMat = line(2, '#a6ffe6'), spin = new THREE.Group(); spin.position.z = .206; holo.add(spin);
  const beam = new THREE.Mesh(new THREE.CylinderGeometry(.092, .046, .286, 64, 1, true).rotateX(PI / 2).translate(0, 0, .177), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { t: { value: 0 }, k: { value: 1 } }, vertexShader: 'varying float h; varying vec3 n, e; void main() { h = uv.y; vec4 p = modelViewMatrix * vec4( position, 1. ); n = normalize( normalMatrix * normal ); e = normalize( -p.xyz ); gl_Position = projectionMatrix * p; }',
    fragmentShader: 'uniform float t, k; varying float h; varying vec3 n, e; void main() { float f = pow( abs( dot( normalize( n ), e ) ), .7 ), s = .82 + .18 * sin( h * 170. - t * 7. ); gl_FragColor = vec4( vec3( .1, .62, .46 ) * f * s * pow( 1. - h, 1.6 ) * .34 * k, 1. ); }' })); holo.add(beam);
  const tag = document.createElement('canvas'); tag.width = 1024; tag.height = 256; const tagTex = new THREE.CanvasTexture(tag); tagTex.colorSpace = THREE.SRGBColorSpace; const label = new THREE.Mesh(new THREE.PlaneGeometry(.236, .059), new THREE.MeshBasicMaterial({ map: tagTex, transparent: true, depthWrite: false, toneMapped: false })); label.position.set(.018, 0, .342);      // between the tall screen and the rack, over neither
  label.renderOrder = 3; holo.add(label);
  let products = [], shown = -1, figure = null, since = 0;
  function project(i) {
    if (!products.length) return; shown = (i + products.length) % products.length; since = 0; const p = products[shown]; if (figure) { spin.remove(figure); figure.children.forEach((c) => c.geometry.dispose()); }
    figure = new THREE.Group(); for (const [list, m] of FIGURE[p.figure]().map((l, k) => [l, k ? boldMat : thinMat])) { const o = new LineSegments2(new LineSegmentsGeometry().setPositions(seg(list)), m); o.frustumCulled = false; figure.add(o); } spin.add(figure);
    const x = tag.getContext('2d'); x.clearRect(0, 0, 1024, 256); x.textAlign = 'center'; x.font = '500 46px Archivo'; const wide = max(x.measureText(p.line).width, 520) + 90; x.fillStyle = '#04101acc'; x.beginPath(); x.roundRect(512 - wide / 2, 12, wide, 210, 34); x.fill(); x.fillStyle = '#c4fff0'; x.font = '640 92px Archivo'; x.fillText(p.name, 512, 112); x.fillStyle = '#7df0d3'; x.font = '500 46px Archivo'; x.fillText(p.line, 512, 184); tagTex.needsUpdate = true;
  }

  // ---------- looking around ----------
  const now = { target: HERO.target.clone(), yaw: 0, pitch: HERO.pitch, dist: HERO.dist, shift: 0, rise: 0 }, goal = { ...now, target: now.target.clone() }, size = { w: 1, h: 1 }; let focus = null, room = { right: 0, bottom: 0 }, home = { ...HERO }, sway = V();
  const box = (n) => { const b = info.hits[n]; return new THREE.Box3(V(b[0], b[1], b[2]), V(b[3], b[4], b[5])); }, boxes = Object.fromEntries(Object.keys(info.hits).filter((n) => n !== 'lamp_head').map((n) => [n, box(n).expandByScalar(n.startsWith('waste') ? .012 : .004)]));
  function fit(b, yaw, pitch, air) {      // how far back to stand so the box fills the free part of the picture
    const c = b.getCenter(V()), s = b.getSize(V()).multiplyScalar(.5), y = yaw * RAD, p = pitch * RAD, right = V(cos(y), sin(y), 0), up = V(-sin(y) * sin(p), cos(y) * sin(p), cos(p)), out = V(sin(y) * cos(p), -cos(y) * cos(p), sin(p)), reach = (a) => abs(a.x) * s.x + abs(a.y) * s.y + abs(a.z) * s.z, th = Math.tan(cam.fov * RAD / 2), free = { w: 1 - room.right / size.w, h: 1 - room.bottom / size.h };
    return { target: c, yaw, pitch, dist: max(reach(up) / (th * free.h), reach(right) / (th * size.w / size.h * free.w)) * air + reach(out) * .6 };
  }
  function heroFor() { const a = size.w / size.h, want = mix(.7, 1.2, smooth(.6, 1.6, a)); cam.fov = mix(44, FOV, smooth(.6, 1.3, a)); return { ...HERO, dist: max(HERO.dist, want / (Math.tan(cam.fov * RAD / 2) * a)) }; }
  function aim(v, jump) { goal.target.copy(v.target); goal.yaw = v.yaw; goal.pitch = v.pitch; goal.dist = v.dist; goal.shift = room.right / 2; goal.rise = room.bottom / 2; if (jump || still.matches) { now.target.copy(goal.target); Object.assign(now, { yaw: goal.yaw, pitch: goal.pitch, dist: goal.dist, shift: goal.shift, rise: goal.rise }); } }
  const kindOf = (n) => n.startsWith('waste') ? 'waste' : n;
  function go(name, free = {}) {
    room = { right: 0, bottom: 0, ...free }; for (const p of papers) if (`waste-${p.i}` !== name && p.up) { p.up = false; p.want = p.rest; }
    if (!name || !VIEWS[kindOf(name)]) { focus = null; aim(home = heroFor()); return; }
    focus = name; const [yaw, pitch, air] = VIEWS[kindOf(name)]; let b = boxes[name];
    if (kindOf(name) === 'waste') { const p = papers[+name.slice(6) - 1]; p.up = true; p.want = 1; if (still.matches) p.open = 1; const o = p.mesh.userData.at; b = new THREE.Box3(V(o.x - .074, o.y - .105, .1), V(o.x + .074, o.y + .105, .11)); if (!p.sharp) { p.sharp = true; pic(`waste-${p.i}.webp`).then((t) => { const [x, y, w, h] = info.nodes[name].print, u = p.mesh.geometry.attributes.uv; for (let i = 0; i < u.count; i++) u.setXY(i, (u.getX(i) - x) / w, (u.getY(i) - (1 - y - h)) / h); u.needsUpdate = true; p.mesh.material.map = t; p.mesh.material.needsUpdate = true; }); } }
    if (name === 'id_rail') { b = b.clone(); b.min.x += .075; b.max.x -= .055; b.max.z -= .1; }      // the cards, not the bare ends of the rail
    if (name === 'het' || name === 'her') b = boxes.het.clone().union(boxes.her);      // never one without the other
    if (name === 'hologram') b = b.clone().expandByVector(V(.02, .02, 0)).set(b.min, V(b.max.x, b.max.y, .39)); aim(fit(b, yaw, pitch, air));
  }
  function resize() { const r = canvas.getBoundingClientRect(); if (!r.width) return; size.w = r.width; size.h = r.height; gl.setPixelRatio(min(devicePixelRatio, quality)); gl.setSize(r.width, r.height, false); cam.aspect = r.width / r.height; home = heroFor(); for (const m of [thinMat, boldMat]) m.resolution.set(r.width, r.height); if (!focus) aim(home, true); else go(focus, room); }
  let quality = matchMedia('(pointer: coarse)').matches ? 1.75 : 2; new ResizeObserver(resize).observe(canvas); resize();

  const ray = new THREE.Raycaster(), mouse = new THREE.Vector2(9, 9), hit = V(), touch = new Map(); let hover = null, moved = 0, gap = 0;
  function pick() { if (abs(mouse.x) > 1.2) return null; ray.setFromCamera(mouse, cam); let best = null, near = 9; for (const [n, b] of Object.entries(boxes)) { const p = ray.ray.intersectBox(b, hit); if (p) { const d = p.distanceTo(cam.position) + (n === 'window' ? 1 : n === 'keyboard' ? .02 : 0); if (d < near) { near = d; best = n; } } } return best; }
  const place2d = (n) => { const b = boxes[n], c = b.getCenter(V()); c.z = b.max.z; c.project(cam); return { x: (c.x + 1) / 2 * size.w, y: (1 - c.y) / 2 * size.h }; };
  const setMouse = (e) => { const r = canvas.getBoundingClientRect(); mouse.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2); };
  const limit = () => { const f = focus ? VIEWS[kindOf(focus)] : null; goal.yaw = clamp(goal.yaw, (f ? f[0] - 32 : -FREE.yaw), (f ? f[0] + 32 : FREE.yaw)); goal.pitch = clamp(goal.pitch, FREE.low, f ? max(f[1] + 25, 40) : FREE.high); goal.pitch = min(goal.pitch, 82); goal.dist = clamp(goal.dist, FREE.near, max(FREE.far, home.dist)); goal.target.clamp(V(-1.15, -.35, .03), V(1.15, .5, .95)); };
  const pan = (dx, dy) => { const k = goal.dist * Math.tan(cam.fov * RAD / 2) * 2 / size.h, y = goal.yaw * RAD; goal.target.add(V(-cos(y) * dx * k, -sin(y) * dx * k, dy * k)); limit(); };
  canvas.addEventListener('pointerdown', (e) => { touch.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; canvas.setPointerCapture(e.pointerId); setMouse(e); canvas.classList.add('held'); });
  canvas.addEventListener('pointermove', (e) => {
    setMouse(e); const was = touch.get(e.pointerId); if (!was) return; const dx = e.clientX - was[0], dy = e.clientY - was[1]; moved += abs(dx) + abs(dy); touch.set(e.pointerId, [e.clientX, e.clientY]);
    if (touch.size === 2) { const [a, b] = [...touch.values()], g = hypot(a[0] - b[0], a[1] - b[1]); if (gap) goal.dist *= gap / g; gap = g; pan(dx / 2, dy / 2); }
    else if (e.buttons & 2 || e.shiftKey) pan(dx, dy); else { goal.yaw -= dx * .16; goal.pitch += dy * .13; limit(); }
  });
  const lift = (e) => { const tap = touch.has(e.pointerId) && moved < 7 && e.type === 'pointerup' && e.button === 0; touch.delete(e.pointerId); gap = 0; if (!touch.size) canvas.classList.remove('held'); if (tap) { setMouse(e); const n = pick(); if (n === 'scratchpad' && focus === n) { pad.updateMatrixWorld(); ray.setFromCamera(mouse, cam); const t = ray.ray.intersectPlane(new THREE.Plane(V(0, 0, 1), -.011), V()); if (t) turn(pad.worldToLocal(t).x < -.05 ? -1 : 1); } else onPick(n); } if (e.pointerType !== 'mouse') mouse.set(9, 9); };
  canvas.addEventListener('pointerup', lift); canvas.addEventListener('pointercancel', lift); canvas.addEventListener('pointerleave', () => { if (!touch.size) mouse.set(9, 9); }); canvas.addEventListener('contextmenu', (e) => e.preventDefault());
  canvas.addEventListener('wheel', (e) => { e.preventDefault(); const k = Math.exp(clamp(e.deltaY, -120, 120) * .0011), before = goal.dist; goal.dist *= k; limit(); if (k < 1 && !focus) { ray.setFromCamera(mouse, cam); const p = ray.ray.at(now.dist, V()); goal.target.lerp(p, (1 - goal.dist / before) * .9); limit(); } if (k > 1 && !focus) goal.target.lerp(home.target, .06); }, { passive: false });

  // ---------- the night shift: every moment is worked out from the seconds since the button was pressed ----------
  let shift = null, dawn = 0, tint = 0; const mood = { night: 0, alarm: 0, dawn: 0 }, lit = GLOW[0].clone(); let real = 0;      // real: 0 all well, 1 the lab is being broken, 2 a service is down
  const nightShift = () => { shift = 0; onPhase('start'); }, stop = () => { shift = null; D.drill = null; dawn = 0; onPhase('idle'); repaint(clock); };

  // ---------- each frame ----------
  let clock = 0, last = 0, tick = -1, raf = 0, paused = false, slow = 0, frames = 0, born = 0, waving = 2.4, shadowDirty = true, lastHover = 0;
  function animate(t, dt) {
    const s = floor(t * 12) / 12, step = s !== tick; tick = s; born += dt;
    // light: the lamp flickers on, the alarm pulses, the sun comes up
    const boot = still.matches ? 1 : born < .5 ? .03 : born < .58 ? .8 : born < .68 ? .12 : smooth(.66, 1.0, born) * .9 + .1, alarm = shift !== null && shift < NIGHT.fixed || real ? 1 : 0, day = shift !== null && shift > NIGHT.dawn ? smooth(NIGHT.dawn, NIGHT.dawn + 5, shift) * (1 - smooth(NIGHT.end - 3, NIGHT.end, shift)) : dawn;
    mood.alarm += (alarm - mood.alarm) * (1 - Math.exp(-dt * 7)); mood.dawn = day; mood.night = boot * mix(1, .34, mood.alarm) * mix(1, .5, day); U.uMix.value.set(mood.night, mood.alarm * 1.15, mood.dawn); U.uPhase.value = still.matches ? 2.4 : t * 5.2; dome.material.emissiveIntensity = mood.alarm * (still.matches ? 2.5 : 2.2 + 1.4 * sin(t * 10)); for (const l of lamps) l.intensity = l.userData.w * [mood.night, mood.alarm, mood.dawn][l.userData.layer]; siren.intensity *= .3 + 1.5 * (.5 + .5 * cos(t * 5.2 + 2.6)) ** 6; scene.environmentIntensity = max(mood.night, mood.dawn * .9) ;
    const trouble = max(real, shift === null || shift >= NIGHT.fixed ? 0 : /pull|probe/.test(NIGHT.at(shift)) ? 1 : 2), fade = 1 - Math.exp(-dt * 6); U.uLogo.value.lerp(LOGO[trouble], fade); lit.lerp(GLOW[trouble], fade); U.uGlow.value.copy(lit).multiplyScalar(boot);
    if (shift !== null) { shift += dt; const phase = NIGHT.at(shift); if (phase !== D.drill?.phase) { onPhase(phase); } D.drill = { phase, t: shift }; if (step) { screens.lab.draw(t); screens.live.draw(t); } button.position.z = button.userData.at.z - .0035 * (1 - smooth(.2, .5, shift)); if (shift > NIGHT.end) stop(); }
    // stop motion: figures move twelve times a second, like clay on film
    if (step) {
      const busy = shift !== null && shift > 1.2 && shift < NIGHT.fixed + .6 || real, look = clamp(mouse.x > 2 ? 0 : (mouse.x - .1) * .9, -.7, .7), nod = mouse.x > 2 ? 0 : clamp(-mouse.y * .28, -.2, .2), wave = waving > 0 || hover === 'het' ? 1 : 0, us = !busy && (hover === 'het' || hover === 'her' || focus === 'het' || focus === 'her' || shift > NIGHT.dawn); waving -= 1 / 12;
      seat.userData.turn = mix(seat.userData.turn || 0, busy ? PI * .93 : 0, .32); seat.rotation.z = seat.userData.turn; const jig = busy ? sin(s * 26) * .05 : 0;
      pose(body.het, 0, 0, 0); body.het.scale.z = body.chair.scale.z * (1 + .006 * sin(s * 2.1)); const ease = (k, to, by = .3) => seat.userData[k] = mix(seat.userData[k] || 0, to, by); pose(body.het_head, busy ? .1 + jig * .4 : nod, sin(s * 1.3) * .02, ease('hisLook', busy ? 0 : us ? .5 : look) + (busy ? jig : 0));
      pose(body.her, 0, 0, 0); body.her.scale.z = body.her.userData.tall * (1 + .005 * sin(s * 1.9 + 1)); pose(body.her_head, ease('herNod', busy ? -.12 : nod * .6), ease('herTilt', us ? -.06 : 0) + sin(s * 1.1 + 2) * .025, ease('herLook', busy ? .55 : us ? -.42 : look * .7));
      const beat = us ? (seat.userData.beat = (seat.userData.beat ?? 0) + 1 / 12) % 2.6 / 2.6 : seat.userData.beat = 0; heart.visible = us && beat > .06; heart.position.set(between.x + sin(beat * 9) * .006, between.y - .02, between.z + .19 + beat * .1); heart.rotation.z = sin(beat * 7) * .35; heart.scale.setScalar(.0125 * smooth(.06, .2, beat) * (1 - smooth(.8, 1, beat)) + 1e-5); seat.userData.arm = mix(seat.userData.arm || 0, wave ? 1 : 0, .4); pose(body.arm_wave, busy ? 1.1 + jig : -.12 * (1 - seat.userData.arm), wave ? sin(s * 11) * .2 : mix(.0, -.06, .5 + .5 * sin(s * 1.7)), 0); pose(body.arm_rest, busy ? -.25 - jig : 0, 0, 0);
      const bark = (shift !== null && shift > .5 && shift < 4.5) || hover === 'watchdog'; pose(body.dog_head, bark ? -.22 * abs(sin(s * 13)) - .1 : sin(s * .9) * .05, 0, bark ? .1 : -look * .8); pose(body.dog_tail, 0, 0, sin(s * (mood.dawn > .1 || hover === 'watchdog' ? 17 : 5)) * (mood.dawn > .1 || hover === 'watchdog' ? .55 : .2)); shadowDirty = true;
    }
    for (const p of papers) {
      const lifted = p.up ? 1 : 0; if (abs(p.want - p.open) > .002 || abs(p.lift - lifted) > .002) { p.open += clamp(p.want - p.open, -dt * 1.5, dt * 1.25); p.lift += (lifted - p.lift) * (1 - Math.exp(-dt * 6)); if (step || still.matches) p.fold(p.open); const o = p.mesh.userData; p.mesh.position.set(o.at.x, o.at.y, mix(p.low + .0006, .105, p.lift)); p.mesh.quaternion.copy(o.rest).slerp(Q.identity(), p.lift); shadowDirty = true; }
    }
    if (flip.busy) { flip.t += clamp(flip.to - flip.t, -dt * 1.7, dt * 1.7); bend(page, flip.t, .0112); shadowDirty = true; if (flip.t === flip.to) { flip.busy = false; if (flip.to) { page.material.map = under.material.map; page.material.needsUpdate = true; bend(page, 0, .0112); } under.visible = false; } }
    // hologram
    since += dt; if (since > 5.2 && shift === null && focus !== 'hologram' || shown < 0) project(shown + 1); spin.rotation.z = still.matches ? .35 : t * .42; spin.rotation.x = .24; const rise = still.matches ? 1 : smooth(0, .5, since), blink = since < .5 ? .5 + .5 * abs(sin(since * 47)) : 1; spin.scale.set(1, 1, max(.02, rise)); const glow = blink * (.4 + .6 * boot) * (shift !== null && shift < NIGHT.fixed ? .55 : 1); thinMat.opacity = .55 * glow; boldMat.opacity = glow; label.material.opacity = smooth(.15, .5, since) * glow; beam.material.uniforms.t.value = still.matches ? 0 : t; beam.material.uniforms.k.value = glow; label.rotation.set(PI / 2, 0, now.yaw * RAD - holo.rotation.z, 'ZYX');
    // pointer
    if (t - lastHover > .06) { lastHover = t; const h = touch.size ? null : pick(); if (h !== hover) { hover = h; canvas.style.cursor = h ? 'pointer' : ''; if (h) { U.uHotA.value.copy(boxes[h].min); U.uHotB.value.copy(boxes[h].max); } } onHover(hover && hover !== focus ? hover : null, hover ? place2d(hover) : null); } const warm = hover && hover !== focus && hover !== 'window' ? 1 : 0; tint += (warm - tint) * (1 - Math.exp(-dt * 12)); U.uHot.value = tint * .55;
    // camera
    const k = 1 - Math.exp(-dt * 4.6); now.target.lerp(goal.target, k); for (const n of ['yaw', 'pitch', 'shift', 'rise']) now[n] = mix(now[n], goal[n], k); now.dist = now.dist * (goal.dist / now.dist) ** k; if (!still.matches) { sway.x += ((mouse.x > 2 ? 0 : mouse.x) - sway.x) * (1 - Math.exp(-dt * 2.5)); sway.y += ((mouse.x > 2 ? 0 : mouse.y) - sway.y) * (1 - Math.exp(-dt * 2.5)); }
    const y = (now.yaw + sway.x * (focus ? 1.2 : 2.2)) * RAD, p = clamp(now.pitch - sway.y * (focus ? .6 : 1.1), 1, 86) * RAD; cam.position.set(now.target.x + sin(y) * cos(p) * now.dist, min(.5, now.target.y - cos(y) * cos(p) * now.dist), max(.03, now.target.z + sin(p) * now.dist)); cam.lookAt(now.target);
    if (now.shift > .5 || now.rise > .5) cam.setViewOffset(size.w, size.h, now.shift, now.rise, size.w, size.h); else if (cam.view?.enabled) cam.clearViewOffset(); cam.updateProjectionMatrix();
  }
  function frame(ms) {
    raf = paused || document.hidden ? 0 : requestAnimationFrame(frame); const dt = clamp((ms - last) / 1000, 0, .1); last = ms; clock += dt; animate(clock, dt); if (shadowDirty) { gl.shadowMap.needsUpdate = true; shadowDirty = false; } gl.render(scene, cam);
    if (++frames > 40 && frames < 400) { slow += dt > .026 ? 1 : dt < .02 ? -.5 : 0; slow = max(0, slow); if (slow > 45 && quality > 1) { quality = max(1, quality - .5); slow = 0; resize(); } }      // drop sharpness before smoothness
  }
  const wake = () => { if (!raf && !paused && !document.hidden) { last = performance.now(); raf = requestAnimationFrame(frame); } }; document.addEventListener('visibilitychange', wake);

  // reflections: the room as seen from the middle of the desk
  scene.position.set(0, .15, -.34); scene.updateMatrixWorld(true); for (const l of lamps) l.intensity = 0; holo.visible = false; seat.visible = false; const pm = new THREE.PMREMGenerator(gl); scene.environment = pm.fromScene(scene, .015, .02, 8).texture; pm.dispose(); scene.position.set(0, 0, 0); scene.updateMatrixWorld(true); holo.visible = seat.visible = true;
  animate(0, 0); gl.shadowMap.needsUpdate = true; gl.render(scene, cam); wake(); onReady();
  // the sharp light, then the red and the dawn
  (async () => { for (const [l, u] of [['night', 'uN'], ['alarm', 'uA'], ['dawn', 'uD']]) await Promise.all(['room', 'things'].map(async (n) => { sheets[n][u].value = await lightmap(`light-${l}-${n}.webp`); })); })();
  return {
    go, turn, night: nightShift, stop, boxes, product: (i) => project(i), get shown() { return shown; }, get focus() { return focus; }, get page() { return flip.k; }, get running() { return shift !== null; },
    data(d) { Object.assign(D, d); repaint(clock); }, products(p) { products = p; project(0); }, outage(level) { if (level !== real) { real = level; repaint(clock); } }, pause(on) { paused = on; wake(); },
    // for tests and for the poster picture
    debug: { gl, scene, cam, now, goal, U, info, papers, still(t = 3) { paused = true; cancelAnimationFrame(raf); raf = 0; born = 9; waving = 9; animate(t, 0); aim(home, true); animate(t, 0); gl.shadowMap.needsUpdate = true; gl.render(scene, cam); }, at(sec) { shift = sec; }, run(sec) { paused = true; cancelAnimationFrame(raf); raf = 0; for (let i = 0; i < sec * 30; i++) animate(clock += 1 / 30, 1 / 30); gl.shadowMap.needsUpdate = true; gl.render(scene, cam); }, wake() { paused = false; wake(); } },
  };
}
