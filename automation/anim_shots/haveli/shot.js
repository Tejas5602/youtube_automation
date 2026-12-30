// Haveli — eight looks from one file. q=look=gate| courtyard|room|stairs|well|roof|path|door
// Own shot code for the 3d-animator-lite engine (engine cloned at build time, never
// committed: its licence forbids redistribution. Everything rendered is ours).
import { THREE, V, hash } from 'lite/engine.js';

const SECONDS = 8;
const TURN = Math.PI * 2;
const wave = (t, turns, start = 0) => Math.sin((t / SECONDS) * TURN * turns + start);

export default async function (stage, q) {
  const look = (q && q.get('look')) || 'gate';
  const v = Number((q && q.get('v')) || 0);

  // ---------------------------------------------------------------- sky
  const indoor = look === 'room' || look === 'stairs' || look === 'door';
  stage.sky({
    sun: V(-0.42, 0.16, -1),
    zenith: [0.020, 0.030, 0.072],
    horizon: [0.058, 0.058, 0.088],
    glow: [0.20, 0.115, 0.055],
    disc: indoor ? 0 : 0.9,
    lit: [0.17, 0.19, 0.27],
    shade: [0.020, 0.026, 0.045],
    ground: [0.016, 0.015, 0.019],
    cover: 0.40,
    thick: 0.95,
    stars: indoor ? 0 : 2.2,
    seed: 0.37 + 0.11 * v,
  });

  stage.setAir({ haze: indoor ? [0.014, 4.5, 0.55] : [0.026, 5.5, 0.86] });

  // ---------------------------------------------------------------- materials
  const stone = stage.weather(new THREE.MeshStandardMaterial({ color: '#3b352c', roughness: 0.98, metalness: 0 }));
  const stoneDark = stage.weather(new THREE.MeshStandardMaterial({ color: '#241f19', roughness: 1, metalness: 0 }));
  const ground = stage.weather(new THREE.MeshStandardMaterial({ color: '#211d17', roughness: 0.62, metalness: 0.06 }), { mix: 0.35 });
  const mud = stage.weather(new THREE.MeshStandardMaterial({ color: '#2a2118', roughness: 0.9, metalness: 0.02 }), { mix: 0.5 });
  const bark = new THREE.MeshStandardMaterial({ color: '#16130f', roughness: 1 });
  const black = new THREE.MeshBasicMaterial({ color: '#04050a' });
  const glow = (r, g, b) => new THREE.MeshBasicMaterial({ color: new THREE.Color(r, g, b) });

  const box = (w, h, d, mat, x, y, z, ry = 0, rx = 0) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
    m.position.set(x, y, z);
    m.rotation.y = ry;
    m.rotation.x = rx;
    stage.scene.add(m);
    return m;
  };
  const plane = (w, h, mat, x, y, z, rx = -Math.PI / 2, ry = 0) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat);
    m.position.set(x, y, z);
    m.rotation.x = rx;
    m.rotation.y = ry;
    stage.scene.add(m);
    return m;
  };
  const lamp = (x, y, z, intensity, dist, color = '#ffab5e') => {
    const l = new THREE.PointLight(color, intensity, dist, 1.35);
    l.position.set(x, y, z);
    stage.scene.add(l);
    const s = new THREE.Mesh(new THREE.SphereGeometry(0.14, 14, 10), glow(3.6, 2.1, 0.85));
    s.position.set(x, y, z);
    stage.scene.add(s);
    return { light: l, ball: s, base: new THREE.Vector3(x, y, z) };
  };

  const moonLight = () => {
    const m = new THREE.DirectionalLight('#93a7d6', 1.5);
    m.position.copy(stage.shared.uSun.value);
    stage.scene.add(m);
    const fill = new THREE.DirectionalLight('#2b3550', 0.25);
    fill.position.set(1, 3, 12);
    stage.scene.add(fill);
    return m;
  };

  // lightning, far behind the roof
  const flash = new THREE.DirectionalLight('#dfe9ff', 0);
  flash.position.set(6, 14, -46);
  stage.scene.add(flash);
  const pulse = (t, at, w) => Math.max(0, 1 - Math.abs(t - at) / w);
  const strike = (t) => pulse(t, 4.30, 0.15) + 0.55 * pulse(t, 4.56, 0.09) + 0.30 * pulse(t, 6.85, 0.12);

  // ---------------------------------------------------------------- shared buildings
  const facade = (z0 = -15.5) => {
    box(34, 0.8, 10, stoneDark, 0, 0.4, z0 + 2);
    box(30, 10.5, 1.5, stone, 0, 5.65, z0);
    box(32, 0.9, 2.2, stone, 0, 11.3, z0);
    for (let i = 0; i < 15; i++) box(0.7, 0.75, 0.9, stone, -14.5 + i * 2.07, 12.0, z0);
    // windows
    const win = (x, y, k) => {
      box(1.75, 2.3, 0.30, black, x, y, z0 + 0.85);
      plane(1.30, 1.85, glow(1.0 * k, 0.60 * k, 0.24 * k), x, y, z0 + 1.045, 0, 0);
      for (let j = -1; j <= 1; j++) box(0.075, 1.9, 0.12, stoneDark, x + j * 0.44, y, z0 + 1.10);
      box(1.85, 0.10, 0.16, stoneDark, x, y + 0.98, z0 + 1.10);
      box(1.85, 0.10, 0.16, stoneDark, x, y - 0.98, z0 + 1.10);
      box(1.95, 0.22, 0.42, stone, x, y - 1.16, z0 + 0.95);
    };
    win(-11.4, 7.9, 1.35); win(-8.1, 8.3, 0.85); win(2.2, 9.2, 0.40);
    win(7.6, 7.7, 1.6); win(11.0, 8.5, 0.7);
    // verandah
    for (let i = 0; i < 6; i++) {
      const x = -9.4 + i * 3.76;
      if (Math.abs(x) < 2.6) continue;
      const c = new THREE.Mesh(new THREE.CylinderGeometry(0.33, 0.40, 4.7, 14), stone);
      c.position.set(x, 2.9, z0 + 5.1);
      stage.scene.add(c);
      box(1.05, 0.30, 1.05, stone, x, 5.35, z0 + 5.1);
      box(1.05, 0.30, 1.05, stone, x, 0.6, z0 + 5.1);
    }
    box(24, 0.55, 1.4, stone, 0, 5.65, z0 + 5.1);
  };

  const gateAt = (z0 = -14.4) => {
    box(3.2, 5.4, 1.8, black, 0, 2.7, z0);
    box(4.4, 0.42, 2.4, stone, 0, 5.6, z0 + 0.1);
    box(0.55, 5.2, 2.4, stone, -2.0, 2.6, z0 + 0.1);
    box(0.55, 5.2, 2.4, stone, 2.0, 2.6, z0 + 0.1);
    box(4.8, 0.5, 2.6, stone, 0, 0.55, z0 + 0.1);
    box(1.45, 4.9, 0.16, stoneDark, -0.95, 3.1, z0 + 0.55, 0.42);
  };

  const banyan = (x, z) => {
    const t = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 1.0, 9.5, 10), bark);
    t.position.set(x, 4.75, z);
    stage.scene.add(t);
    for (let i = 0; i < 6; i++) {
      const a = i * 2.1;
      const br = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.24, 7.0, 7), bark);
      br.position.set(x + Math.cos(a) * 2.6, 9.2, z + Math.sin(a) * 2.6);
      br.rotation.set(0.55 * Math.cos(a * 1.7), i, 0.55 * Math.sin(a * 1.7));
      stage.scene.add(br);
    }
  };

  const rubble = (n, spread, zf, seedOff = 0) => {
    for (let i = 0; i < n; i++) {
      const r = 0.07 + 0.17 * hash(i + seedOff, 3);
      const m = new THREE.Mesh(new THREE.BoxGeometry(r, r * 0.42, r * 1.25), stoneDark);
      m.position.set(-spread + 2 * spread * hash(i + seedOff, 1), r * 0.16, zf - 9 * hash(i + seedOff, 2));
      m.rotation.set(hash(i, 4) * 0.3, hash(i + seedOff, 5) * TURN, hash(i, 6) * 0.25);
      stage.scene.add(m);
    }
  };

  // Drifting motes. Loop-safe: k whole cycles across SECONDS, so frame 0 and the
  // frame after the end agree. This is the cheapest way to make a still frame move.
  const motes = (n, w, hgt, zNear, zFar, bright, k = 2) => {
    const g = new THREE.SphereGeometry(0.018, 6, 4);
    const mat = new THREE.MeshBasicMaterial({ color: bright });
    const arr = [];
    for (let i = 0; i < n; i++) {
      const m = new THREE.Mesh(g, mat);
      m.userData = {
        x: (hash(i, 11) - 0.5) * w,
        y: hash(i, 12) * hgt,
        z: zNear - (zNear - zFar) * hash(i, 13),
        k: 1 + (i % k),
        sp: 0.35 + 0.5 * hash(i, 14),
      };
      stage.scene.add(m);
      arr.push(m);
    }
    return arr;
  };
  const driftMotes = (arr, t, hgt) => {
    for (const m of arr) {
      const u = m.userData;
      const y = (u.y + hgt * ((t / SECONDS) * u.k)) % hgt;
      m.position.set(u.x + 0.15 * Math.sin((t / SECONDS) * TURN * u.k + u.x), y, u.z);
    }
  };

  function put2(x, y, z) {
    const c = new THREE.Mesh(new THREE.CylinderGeometry(0.30, 0.36, 4.4, 12), stone);
    c.position.set(x, y, z);
    stage.scene.add(c);
    box(0.9, 0.26, 0.9, stone, x, y + 2.3, z);
  }

  // ---------------------------------------------------------------- looks
  let camera, at = () => {}, look_set = { exposure: 1.30, contrast: 1.24, grain: 0.015, corner: 0.28 };

  if (look === 'gate') {
    plane(220, 220, ground, 0, 0, 0);
    plane(3.4, 26, stoneDark, 0.4, 0.012, -1);
    facade();
    gateAt();
    banyan(-20.5, -7);
    rubble(34, 6, 4);
    moonLight();
    const dust = motes(70, 16, 7, 4, -14, '#8c7a5e', 2);
    const L = lamp(2.35, 3.05, -13.1, 78, 48);
    const inner = new THREE.PointLight('#ff9a4a', 26, 14, 1.6);
    inner.position.set(0.2, 2.4, -14.9);
    stage.scene.add(inner);
    at = (t) => {
      driftMotes(dust, t, 7);
      const sway = 0.17 * wave(t, 2, 0.35);
      L.ball.position.set(L.base.x + sway * 0.8, L.base.y + 0.1 * wave(t, 2, 1), L.base.z + sway * 0.2);
      L.light.position.copy(L.ball.position);
      L.light.intensity = 72 * (0.93 + 0.07 * wave(t, 9, 0)) + 12 * strike(t);
      flash.intensity = 4.2 * strike(t);
    };
    camera = (t) => {
      const k = t / SECONDS, e = k * k * (3 - 2 * k);
      return { eye: V(1.25 - 0.4 * e, 1.72 + 0.1 * e, 10.0 - 3.4 * e), look: V(0.1, 5.05, -15.4), fov: 46, blur: 0.012 };
    };
  } else if (look === 'courtyard') {
    plane(220, 220, ground, 0, 0, 0);
    facade(-19);
    banyan(-13, -4);
    banyan(13.5, -3);
    // a well in the middle of the courtyard
    const rim = new THREE.Mesh(new THREE.CylinderGeometry(1.35, 1.5, 0.95, 26, 1, true), stone);
    rim.position.set(-0.5, 0.48, -6);
    stage.scene.add(rim);
    plane(2.5, 2.5, black, -0.5, 0.06, -6);
    for (let i = 0; i < 5; i++) {
      const a = (i / 5) * TURN;
      box(0.22, 0.22, 2.6, stoneDark, -0.5 + Math.cos(a) * 1.6, 3.2, -6 + Math.sin(a) * 1.6, a, 0.15);
    }
    rubble(40, 9, 2, 7);
    const dust = motes(50, 18, 6, 6, -14, '#7d6f57', 1);
    moonLight();
    lamp(-2.6, 2.5, -8.4, 26, 20);
    // side arcades, so the courtyard feels enclosed
    for (let i = 0; i < 4; i++) {
      put2(-9.4 + i * 0.1, 2.4, -8 + i * 3.4);
    }
    at = (t) => { driftMotes(dust, t, 6); };
    camera = (t) => {
      const k = t / SECONDS, e = k * k * (3 - 2 * k);
      return {
        eye: V(-9.4 + 5.0 * e, 2.35 - 0.25 * e, 8.6 - 4.4 * e),
        look: V(-0.4 + 0.6 * e, 3.1, -13),
        fov: 54, blur: 0.013,
      };
    };
  } else if (look === 'room') {
    const RX = 4.6, RZ = 6.5;
    const wallMat = stage.weather(new THREE.MeshStandardMaterial({
      color: '#4a3f31', roughness: 0.95, side: THREE.DoubleSide,
    }));
    plane(2 * RX, 2 * RZ, mud, 0, 0.02, 0);
    box(2 * RX, 3.7, 0.3, wallMat, 0, 1.85, -RZ);
    box(2 * RX, 3.7, 0.3, wallMat, 0, 1.85, RZ);
    box(0.3, 3.7, 2 * RZ, wallMat, -RX, 1.85, 0);
    box(0.3, 3.7, 2 * RZ, wallMat, RX, 1.85, 0);
    box(2 * RX, 0.3, 2 * RZ, wallMat, 0, 3.7, 0);
    // a doorway out of the room, black, so the eye has somewhere to go
    box(1.5, 2.5, 0.5, black, 2.2, 1.25, -RZ + 0.12);
    box(1.8, 0.22, 0.6, stone, 2.2, 2.6, -RZ + 0.15);
    // a shallow niche and a hanging cloth give the wall something to catch light
    box(1.4, 1.9, 0.25, stoneDark, -2.6, 1.9, -RZ + 0.2);
    box(0.06, 1.7, 0.9, stage.weather(new THREE.MeshStandardMaterial({ color: '#4a2222', roughness: 1, side: THREE.DoubleSide })), 0.4, 2.1, -RZ + 0.5);
    // a window high on the right wall, moonlight coming through
    box(0.34, 2.2, 1.7, black, RX - 0.05, 2.9, -2.2);
    plane(1.55, 2.0, glow(0.13, 0.17, 0.30), RX - 0.24, 2.9, -2.2, 0, -Math.PI / 2);
    const beam = new THREE.DirectionalLight('#9fb4e0', 2.2);
    beam.position.set(14, 8, -8);
    beam.target.position.set(-2, 0, 2);
    stage.scene.add(beam, beam.target);
    // a charpai with a folded quilt, and a trunk
    box(1.7, 0.10, 2.5, stoneDark, -1.5, 0.60, -1.6);
    for (const [dx, dz] of [[-0.72, -1.05], [0.72, -1.05], [-0.72, 1.05], [0.72, 1.05]]) {
      box(0.11, 0.58, 0.11, stoneDark, -1.5 + dx, 0.29, -1.6 + dz);
    }
    box(1.25, 0.20, 0.9, stage.weather(new THREE.MeshStandardMaterial({ color: '#3c2a2a', roughness: 1 })), -1.5, 0.75, -1.9);
    box(1.2, 0.8, 0.7, stoneDark, 2.9, 0.4, 4.2);
    box(1.26, 0.09, 0.76, stone, 2.9, 0.84, 4.2);
    const patch = new THREE.Mesh(new THREE.PlaneGeometry(2.3, 1.7),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(0.10, 0.13, 0.22), transparent: true, opacity: 0.9 }));
    patch.rotation.x = -Math.PI / 2;
    patch.position.set(2.5, 0.03, -4.3);
    stage.scene.add(patch);
    const dust = motes(60, 8, 3.4, 6, -6, '#9a8a63', 2);
    const L = lamp(0.9, 2.55, -0.4, 42, 15, '#ffb469');
    at = (t) => {
      driftMotes(dust, t, 4.2);
      L.light.intensity = 40 * (0.9 + 0.1 * wave(t, 7, 0.3));
      L.ball.position.y = L.base.y + 0.03 * wave(t, 3, 0.6);
      L.light.position.copy(L.ball.position);
    };
    camera = (t) => {
      const k = t / SECONDS;
      const e = k * k * (3 - 2 * k);
      return {
        eye: V(-3.5 + 1.9 * e, 1.62 - 0.06 * e, 4.9 - 1.5 * e),
        look: V(0.3 + 0.9 * e, 1.45, -5.4),
        fov: 56, blur: 0.014,
      };
    };
    look_set = { exposure: 1.65, contrast: 1.18, grain: 0.02, corner: 0.30 };
  } else if (look === 'stairs') {
    plane(160, 160, mud, 0, 0, 0);
    box(8, 0.3, 12, stoneDark, 0, 7.4, -16);
    box(9, 12, 0.4, stone, 0, 6, -21);
    // steps climbing away from the camera
    for (let i = 0; i < 14; i++) {
      box(4.2, 0.34, 1.05, stone, 0, 0.17 + i * 0.34, 2.6 - i * 0.92);
    }
    box(4.6, 0.5, 0.7, stoneDark, 0, 4.9, -10.5);
    box(3.0, 4.2, 0.5, black, 0, 7.2, -14);
    const rail = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 13.4, 8), stoneDark);
    rail.position.set(2.35, 3.0, -3.6);
    rail.rotation.x = 0.36;
    stage.scene.add(rail);
    const dust = motes(45, 7, 5, 4, -11, '#96865f', 1);
    const L = lamp(-2.9, 2.3, 3.4, 30, 26);
    const top = lamp(0, 6.6, -11.2, 12, 14, '#ff8f45');
    at = (t) => {
      driftMotes(dust, t, 5);
      L.light.intensity = 28 * (0.88 + 0.12 * wave(t, 5, 0.1));
      L.ball.position.set(L.base.x + 0.12 * wave(t, 2, 0), L.base.y, L.base.z);
      L.light.position.copy(L.ball.position);
    };
    camera = (t) => {
      const k = t / SECONDS, e = k * k * (3 - 2 * k);
      return { eye: V(1.3 - 0.9 * e, 1.42 + 0.75 * e, 6.6 - 3.2 * e), look: V(0.0, 3.4 + 2.4 * e, -13), fov: 50, blur: 0.012 };
    };
    look_set = { exposure: 1.35, contrast: 1.30, grain: 0.018, corner: 0.32 };
  } else if (look === 'well') {
    plane(120, 120, ground, 0, 0, 0);
    // looking down: a stone rim, water far below with one light in it
    const rim = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 1.62, 1.1, 30, 1, true), stone);
    rim.position.set(0, 0.55, 0);
    stage.scene.add(rim);
    plane(3.0, 3.0, new THREE.MeshBasicMaterial({ color: '#05121a' }), 0, -7.4, 0);
    const wet = new THREE.Mesh(new THREE.SphereGeometry(0.10, 12, 8), glow(0.5, 0.8, 0.9));
    wet.position.set(0.2, -7.25, 0.1);
    stage.scene.add(wet);
    for (let i = 0; i < 4; i++) {
      const a = (i / 4) * TURN + 0.4;
      box(0.2, 0.2, 2.0, stoneDark, Math.cos(a) * 1.7, 2.4, Math.sin(a) * 1.7, a, 0.1);
    }
    stoneDark.side = THREE.DoubleSide;
    moonLight();
    const L = lamp(-1.9, 1.5, 1.9, 16, 12);
    at = (t) => {
      wet.material.color.setRGB(0.45 + 0.35 * wave(t, 3, 0), 0.7 + 0.2 * wave(t, 2, 1), 0.85);
      L.light.intensity = 15 * (0.9 + 0.1 * wave(t, 4, 0));
    };
    // a rope hanging into the dark, so the hole reads as depth
    const rope = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 6.4, 5), stoneDark);
    rope.position.set(0.35, -2.6, 0.2);
    stage.scene.add(rope);
    camera = (t) => {
      const k = t / SECONDS;
      const a = 0.62 + 0.85 * k;
      return {
        eye: V(4.4 * Math.cos(a), 3.15 - 0.35 * k, 4.4 * Math.sin(a)),
        look: V(0, -1.6, 0), fov: 58, blur: 0.014,
      };
    };
    look_set = { exposure: 1.3, contrast: 1.30, grain: 0.018, corner: 0.32 };
  } else if (look === 'roof') {
    plane(220, 220, ground, 0, 0, 0);
    // we stand on the roof: battlements in the foreground, courtyard far below
    box(30, 0.5, 14, stone, 0, 0, -2);
    for (let i = 0; i < 13; i++) box(0.8, 0.85, 0.9, stone, -14.4 + i * 2.4, 0.65, 4.8);
    box(1.4, 3.4, 1.4, stone, -9.5, 1.7, -4);
    box(1.2, 2.6, 1.2, stone, 8.6, 1.3, -6);
    // a second roof behind, lower
    box(24, 0.5, 12, stone, 0, -3.2, -22);
    for (let i = 0; i < 10; i++) box(0.7, 0.7, 0.8, stone, -11 + i * 2.4, -2.65, -16.5);
    banyan(-19, -16);
    moonLight();
    const dust = motes(55, 20, 5, 8, -18, '#7f7590', 2);
    const L = lamp(4.2, 1.3, 2.2, 20, 18);
    at = (t) => { driftMotes(dust, t, 5); L.light.intensity = 18 * (0.9 + 0.1 * wave(t, 6, 0)); };
    camera = (t) => {
      const k = t / SECONDS;
      return {
        eye: V(-9.0 + 14.0 * k, 2.05, 11.5 - 2.2 * k),
        look: V(-2.0 + 5.0 * k, 1.15, -9.0),
        fov: 52, blur: 0.013,
      };
    };
  } else if (look === 'path') {
    plane(300, 300, mud, 0, 0, 0);
    plane(3.6, 90, stage.weather(new THREE.MeshStandardMaterial({ color: '#332a20', roughness: 0.85 }), { mix: 0.4 }), 0, 0.015, -18);
    banyan(-7.5, -6);
    banyan(8.2, -14);
    banyan(-9.5, -26);
    banyan(7.0, -34);
    for (let i = 0; i < 26; i++) {
      const x = -13 + 26 * hash(i, 1);
      if (Math.abs(x) < 3.0) continue;
      const z = -3 - 44 * hash(i, 3);
      const h = 2.6 + 2.2 * hash(i, 2);
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.30, h, 6), bark);
      trunk.position.set(x, h / 2, z);
      stage.scene.add(trunk);
      for (let j = 0; j < 3; j++) {
        const cw = 1.8 + 1.4 * hash(i + j * 7, 6);
        box(cw, 1.5, cw, bark, x + 0.9 * (hash(i + j, 8) - 0.5), h + 0.5 + 0.7 * j, z + 0.9 * (hash(i + j, 9) - 0.5));
      }
    }
    // the haveli at the end of the path, only a shape in the fog
    box(26, 11, 1.5, stoneDark, 0, 5.5, -56);
    box(28, 0.9, 2.0, stoneDark, 0, 11.4, -56);
    for (let i = 0; i < 12; i++) box(0.8, 0.8, 1.0, stoneDark, -12.6 + i * 2.3, 12.3, -56);
    box(3.0, 5.0, 1.0, black, 0, 2.5, -55.2);
    plane(1.1, 1.6, glow(0.9, 0.5, 0.2), -6, 7.4, -55.1, 0, 0);
    plane(1.1, 1.6, glow(0.6, 0.35, 0.14), 7.5, 8.2, -55.1, 0, 0);
    moonLight();
    lamp(-0.4, 2.6, -20, 22, 18);
    rubble(30, 10, 6, 3);
    const dust = motes(70, 22, 6, 8, -40, '#8a7c62', 2);
    at = (t) => { driftMotes(dust, t, 6); };
    camera = (t) => {
      const k = t / SECONDS, e = k * k * (3 - 2 * k);
      return { eye: V(1.2 - 0.9 * e, 1.62 + 0.1 * e, 9.5 - 9.0 * e), look: V(0.0, 4.2, -56), fov: 46, blur: 0.013 };
    };
  } else {  // door
    plane(9, 9, mud, 0, 0.01, 0);
    box(7.2, 5.0, 0.5, stoneDark, 0, 2.5, -1.2);                    // wall
    box(4.6, 4.5, 0.24, stage.weather(new THREE.MeshStandardMaterial({ color: '#2c1d14', roughness: 0.95 })), 0, 2.35, -0.85);
    for (let i = 0; i < 4; i++) box(0.16, 4.4, 0.30, stoneDark, -1.75 + i * 1.17, 2.35, -0.72);  // planks
    box(1.9, 0.16, 0.20, stoneDark, 0, 3.35, -0.66);
    box(1.9, 0.16, 0.20, stoneDark, 0, 1.25, -0.66);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.16, 0.035, 8, 20), stone);
    ring.position.set(1.5, 2.3, -0.6);
    stage.scene.add(ring);
    // a thin shaft of moonlight from a window out of frame, dust in it
    const beam = new THREE.DirectionalLight('#a9bde6', 2.4);
    beam.position.set(3.0, 5.0, 4.0);
    beam.target.position.set(-1.0, 0.4, -0.8);
    stage.scene.add(beam, beam.target);
    const dust = motes(40, 6, 3, 5, -1, '#a08a62', 2);
    const L = lamp(-2.6, 2.9, 2.4, 12, 12, '#ff9e55');
    at = (t) => {
      driftMotes(dust, t, 3);
      ring.rotation.z = 0.10 * wave(t, 1, 0.4);
      L.light.intensity = 11 * (0.85 + 0.15 * wave(t, 11, 0.2));
      L.ball.position.x = L.base.x + 0.10 * wave(t, 2, 1.0);
      L.light.position.copy(L.ball.position);
    };
    camera = (t) => {
      const k = t / SECONDS, e = k * k * (3 - 2 * k);
      return { eye: V(0.8 - 0.6 * e, 1.78 - 0.14 * e, 6.2 - 4.2 * e), look: V(0.15, 2.35, -0.9), fov: 44, blur: 0.016 };
    };
    look_set = { exposure: 1.4, contrast: 1.25, grain: 0.022, corner: 0.36 };
  }

  return {
    seconds: SECONDS,
    look: look_set,
    at: (t) => { at(t); },
    camera,
  };
}
