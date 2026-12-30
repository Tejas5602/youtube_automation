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

  // ---------------------------------------------------------------- characters
  // Scene khaali haveli thi — koi insaan, koi bhoot nahi. Ab har look mein log
  // aur ek bhoot hai, aur wo hamesha halte rehte hain.

  const smooth = (a, b, x) => {
    const k = Math.min(1, Math.max(0, (x - a) / Math.max(0.0001, b - a)));
    return k * k * (3 - 2 * k);
  };

  // ek aadmi ~1.75 m. root pairon par rakha hai, to position zameen se naapo.
  const person = ({ from, to = from, t0 = 0, t1 = SECONDS, ry = 0, scale = 1,
                    walk = true, steps = 2, sari = false, fade = true,
                    body = '#31323c', skinTone = '#6d5541', phase = 0 }) => {
    const root = new THREE.Group();
    stage.scene.add(root);

    const cloth = new THREE.MeshStandardMaterial({
      color: sari ? '#cfcabd' : body, roughness: 0.92, transparent: true, opacity: 1,
      side: sari ? THREE.DoubleSide : THREE.FrontSide,
      emissive: new THREE.Color(sari ? 0.05 : 0.016, sari ? 0.05 : 0.017, sari ? 0.045 : 0.022),
    });
    const skin = new THREE.MeshStandardMaterial({ color: skinTone, roughness: 0.95, transparent: true, opacity: 1 });
    const hairM = new THREE.MeshStandardMaterial({ color: '#0a0908', roughness: 1, transparent: true, opacity: 1 });
    const parts = [cloth, skin, hairM];

    const limb = (len, r, mat, px, py) => {
      const g = new THREE.Group();
      g.position.set(px, py, 0);
      const m = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.8, r, len, 8), mat);
      m.position.y = -len / 2;
      g.add(m);
      root.add(g);
      return g;
    };

    const legL = limb(0.92, 0.105, cloth, -0.11, 0.92);
    const legR = limb(0.92, 0.105, cloth, 0.11, 0.92);
    const armL = limb(0.64, 0.072, cloth, -0.265, 1.40);
    const armR = limb(0.64, 0.072, cloth, 0.265, 1.40);
    for (const [a, sx] of [[armL, -1], [armR, 1]]) {
      const hand = new THREE.Mesh(new THREE.SphereGeometry(0.058, 8, 7), skin);
      hand.position.y = -0.64;
      a.add(hand);
    }

    const torso = new THREE.Mesh(new THREE.BoxGeometry(0.40, 0.56, 0.22), cloth);
    torso.position.y = 1.18;
    root.add(torso);

    const head = new THREE.Mesh(new THREE.SphereGeometry(0.128, 12, 10), skin);
    head.position.y = 1.60;
    root.add(head);

    const hair = new THREE.Mesh(
      new THREE.SphereGeometry(0.125, 12, 10, 0, Math.PI * 2, 0, Math.PI * 0.66), hairM);
    hair.position.set(0, 1.60, -0.012);
    root.add(hair);

    if (sari) {
      const drape = new THREE.Mesh(new THREE.CylinderGeometry(0.235, 0.50, 1.16, 14, 1, true), cloth);
      drape.position.y = 0.58;
      root.add(drape);
      // pallu, kandhe se latakta hua
      const pallu = new THREE.Mesh(new THREE.BoxGeometry(0.20, 0.85, 0.03), cloth);
      pallu.position.set(0.18, 1.10, -0.10);
      pallu.rotation.z = -0.12;
      root.add(pallu);
      // lambe baal, peeche
      const plait = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.62, 0.10), hairM);
      plait.position.set(0, 1.35, -0.13);
      root.add(plait);
    }

    const tick = (t) => {
      const k = Math.min(1, Math.max(0, (t - t0) / Math.max(0.001, t1 - t0)));
      const x = from[0] + (to[0] - from[0]) * k;
      const y = from[1] + (to[1] - from[1]) * k;
      const z = from[2] + (to[2] - from[2]) * k;
      const sw = Math.sin((t / SECONDS) * TURN * steps + phase);
      root.position.set(x, y + (walk ? 0.028 * Math.abs(sw) : 0.008 * wave(t, 2)), z);
      root.rotation.y = ry + (walk ? 0 : 0.045 * wave(t, 1, 0.6));
      const sw2 = walk ? 1 : 0.10;
      legL.rotation.x = 0.42 * sw * sw2;
      legR.rotation.x = -0.42 * sw * sw2;
      armL.rotation.x = -0.34 * sw * sw2;
      armR.rotation.x = 0.34 * sw * sw2;
      if (fade) {
        const op = smooth(0, 0.55, t) * (1 - smooth(SECONDS - 0.75, SECONDS - 0.05, t));
        for (const m of parts) m.opacity = op;
        root.visible = op > 0.02;
      }
    };
    chars.push(tick);
    return root;
  };

  // Tairta bhoot: sir ke neeche dhuaan-jaisa jism, lambe baal, do chamakti aankhein.
  const ghost = ({ from, to = from, t0 = 0, t1 = SECONDS, ry = 0, scale = 1,
                   appear = 0.4, vanish = 6.9, reach = 1.15, eye = 2.6,
                   inTime = 0.95, outTime = 0.85, tint = [0.46, 0.52, 0.64] }) => {
    const root = new THREE.Group();
    stage.scene.add(root);

    const robeMat = new THREE.MeshStandardMaterial({
      color: new THREE.Color(tint[0], tint[1], tint[2]),
      emissive: new THREE.Color(tint[0] * 0.16, tint[1] * 0.18, tint[2] * 0.24),
      roughness: 1, transparent: true, opacity: 0.34, depthWrite: false,
      side: THREE.DoubleSide,
    });
    const headMat = new THREE.MeshStandardMaterial({
      color: new THREE.Color(0.56, 0.60, 0.68), roughness: 1,
      emissive: new THREE.Color(0.03, 0.035, 0.05),
      transparent: true, opacity: 0.60, depthWrite: false,
    });
    const hairM = new THREE.MeshStandardMaterial({
      color: '#07080c', roughness: 1, transparent: true, opacity: 0.85, depthWrite: false,
    });

    // jism: neeche failta hua, pair nahi
    const robe = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.60, 1.45, 14, 1, true), robeMat);
    robe.position.y = 0.95;
    root.add(robe);
    // poonchh dheere-dheere ghayab hoti hai: teen alag opacity, warna paper-cone lagta hai
    const tailMats = [0.22, 0.11, 0.05].map((o) => {
      const m = robeMat.clone();
      m.opacity = o;
      return m;
    });
    const tails = [];
    const tailSpec = [[0.64, 0.80, 0.02], [0.54, 0.78, -0.40], [0.38, 0.74, -0.80]];
    for (let i = 0; i < 3; i++) {
      const [r, h, y] = tailSpec[i];
      const c = new THREE.Mesh(new THREE.ConeGeometry(r, h, 14, 1, true), tailMats[i]);
      c.rotation.x = Math.PI;
      c.position.y = y;
      root.add(c);
      tails.push(c);
    }

    const head = new THREE.Mesh(new THREE.SphereGeometry(0.14, 14, 11), headMat);
    head.position.y = 1.74;
    root.add(head);

    // lambe baal chehre ke dono taraf
    for (let i = 0; i < 7; i++) {
      const front = i >= 5;
      const h = new THREE.Mesh(new THREE.BoxGeometry(0.075, 0.50 + 0.1 * (i % 3), 0.04), hairM);
      if (front) {
        h.position.set(i === 5 ? -0.125 : 0.125, 1.47, 0.108);
        h.scale.set(1.15, 0.86, 1);
        h.rotation.z = (i === 5 ? 0.10 : -0.10);
      } else {
        h.position.set(-0.16 + 0.08 * i, 1.52, -0.05);
        h.rotation.z = (i - 2) * 0.05;
      }
      root.add(h);
    }

    const eyeMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(eye, eye * 0.92, eye * 0.78) });
    const eL = new THREE.Mesh(new THREE.SphereGeometry(0.026, 8, 6), eyeMat);
    eL.position.set(-0.050, 1.752, 0.132);
    root.add(eL);
    const eR = new THREE.Mesh(new THREE.SphereGeometry(0.026, 8, 6), eyeMat);
    eR.position.set(0.050, 1.752, 0.132);
    root.add(eR);

    const mouth = new THREE.Mesh(new THREE.SphereGeometry(0.034, 10, 8),
      new THREE.MeshBasicMaterial({ color: '#05060a', transparent: true, opacity: 0.85 }));
    mouth.scale.set(1.0, 1.5, 0.35);
    mouth.position.set(0, 1.678, 0.128);
    root.add(mouth);
    // haath aage ki taraf
    const arm = (x) => {
      const g = new THREE.Group();
      g.position.set(x, 1.42, 0);
      const m = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.075, 0.78, 8), robeMat);
      m.position.y = -0.39;
      g.add(m);
      root.add(g);
      return g;
    };
    const armL = arm(-0.185);
    const armR = arm(0.185);
    armL.rotation.z = -1.05;
    armR.rotation.z = 1.05;

    // roshni bhoot ke andar nahi, saamne-neeche — warna jism jalkar safed ho jaata hai
    const glowLight = new THREE.PointLight('#8fa8dd', 0, 5, 2);
    glowLight.position.set(0, 0.9, 0.75);
    root.add(glowLight);

    const tick = (t) => {
      const k = Math.min(1, Math.max(0, (t - t0) / Math.max(0.001, t1 - t0)));
      const x = from[0] + (to[0] - from[0]) * k;
      const y = from[1] + (to[1] - from[1]) * k;
      const z = from[2] + (to[2] - from[2]) * k;
      const op = smooth(appear, appear + inTime, t) * (1 - smooth(vanish, vanish + outTime, t));
      root.visible = op > 0.015;
      root.position.set(x + 0.09 * wave(t, 1, 0.3), y + 0.13 * wave(t, 2), z + 0.06 * wave(t, 1, 1.9));
      root.rotation.y = ry + 0.07 * wave(t, 1, 0.9);
      root.rotation.z = 0.045 * wave(t, 1, 2.3);
      robeMat.opacity = 0.34 * op;
      headMat.opacity = 0.60 * op;
      hairM.opacity = 0.80 * op;
      const sc = 1 + 0.05 * wave(t, 3, 0.4);
      robe.scale.set(1 + 0.04 * wave(t, 2, 1.1), sc, 1 + 0.04 * wave(t, 2, 1.1));
      for (let i = 0; i < 3; i++) {
        const w = 1 + (0.10 + 0.05 * i) * wave(t, 2 + i, 0.7 + i);
        tails[i].scale.set(w, 1 + 0.14 * wave(t, 3, 1.2 + i), w);
        tailMats[i].opacity = [0.22, 0.11, 0.05][i] * op;
      }
      armL.rotation.x = -reach * 0.35 + 0.16 * wave(t, 2, 0.5);
      armR.rotation.x = -reach * 0.35 + 0.16 * wave(t, 2, 2.1);
      armL.rotation.z = -1.05 - 0.10 * wave(t, 1, 0.2);
      armR.rotation.z = 1.05 + 0.10 * wave(t, 1, 1.4);
      glowLight.intensity = 2.2 * op;
      // aankhon ki chamak dheemi-dheemi tez hoti hai
      const flick = 0.75 + 0.35 * Math.abs(wave(t, 4, 0.6));
      eyeMat.color.setRGB(eye * flick, eye * 0.92 * flick, eye * 0.78 * flick);
      eL.scale.setScalar(1 + 0.15 * wave(t, 4, 1.2));
      eR.scale.setScalar(1 + 0.15 * wave(t, 4, 1.2));
    };
    chars.push(tick);
    return root;
  };

  function put2(x, y, z) {
    const c = new THREE.Mesh(new THREE.CylinderGeometry(0.30, 0.36, 4.4, 12), stone);
    c.position.set(x, y, z);
    stage.scene.add(c);
    box(0.9, 0.26, 0.9, stone, x, y + 2.3, z);
  }

  // ---------------------------------------------------------------- looks
  const chars = [];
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
      // jab bhoot paas aata hai to camera kaanpta hai (window loop ke andar band)
      const q = Math.max(0, 1 - Math.abs(t - 5.1) / 1.7);
      const sh = 0.040 * q;
      return {
        eye: V(0.8 - 0.6 * e + sh * Math.sin(t * 41), 1.78 - 0.14 * e + sh * Math.cos(t * 47), 6.2 - 4.2 * e),
        look: V(0.15 + sh * 0.6 * Math.sin(t * 33), 2.35, -0.9),
        fov: 44, blur: 0.016,
      };
    };
    look_set = { exposure: 1.4, contrast: 1.25, grain: 0.022, corner: 0.36 };
  }

  // ---------------------------------------------------------------- cast
  // Har look ka apna cast. Sab kuch halta hai: kadam, pallu, baal, aankhein.
  if (look === 'gate') {
    // chunni wali aurat, faatak ke andar khadi, hilti hui
    person({ from: [0.1, 0, -13.2], ry: 0, sari: true, walk: false, fade: false });
    // bhoot faatak se bahar nikalkar camera ki taraf aata hai
    ghost({ from: [0.0, 0.05, -11.6], to: [0.1, 0.55, -9.2], appear: 1.9, vanish: 6.3, scale: 1.35 });
  } else if (look === 'courtyard') {
    // aangan ke paar ek aadmi chalta hua nikalta hai
    person({ from: [-8.2, 0, -2.6], to: [-0.8, 0, -3.9], ry: Math.PI / 2, steps: 3, body: '#34353f' });
    // kuay ke upar bhoot tairta hua
    ghost({ from: [-0.5, 1.5, -6.3], to: [-0.4, 2.7, -4.7], appear: 2.5, vanish: 6.8, scale: 1.15 });
  } else if (look === 'room') {
    // charpai se bhoot uthta hai
    ghost({ from: [-1.8, 0.42, -2.9], to: [-1.5, 1.42, -1.9], appear: 0.9, vanish: 6.6, scale: 0.85 });
    // darwaze mein ek kaala saaya khada hai
    person({ from: [2.3, 0, -6.1], ry: 0, walk: false, fade: false, body: '#15161c', skinTone: '#2b2119', scale: 0.96 });
  } else if (look === 'stairs') {
    // seedhi chadhta hua aadmi, peeth camera ki taraf
    person({ from: [0.25, 0.22, 1.4], to: [0.0, 3.85, -9.4], ry: Math.PI, steps: 4, body: '#3a3b46' });
    // upar bhoot khada hai
    ghost({ from: [0.1, 4.3, -12.2], to: [0.1, 4.7, -11.6], appear: 3.0, vanish: 7.0, scale: 1.45 });
  } else if (look === 'roof') {
    // chhat par morche ke paas khada aadmi, hawa mein baal
    person({ from: [-1.0, 0.25, 3.9], ry: Math.PI, walk: false, fade: false, sari: true });
    // neeche wali chhat par bhoot guzarta hai
    ghost({ from: [5.5, 0.5, -16.0], to: [1.8, 1.4, -12.6], appear: 2.6, vanish: 6.9, scale: 1.5 });
  } else if (look === 'path') {
    // raaste par door jaata hua aadmi, phir gayab
    person({ from: [0.6, 0, 3.0], to: [0.15, 0, -9.0], ry: Math.PI, steps: 3, body: '#3c3d48' });
    // dur, dhundh mein bhoot
    ghost({ from: [0.0, 0.8, -26.0], to: [0.4, 1.7, -20.0], appear: 3.4, vanish: 7.2, scale: 1.9, inTime: 0.18 });
  } else {  // door
    // bhoot darwaze se nikal kar camera ke bilkul paas aata hai
    ghost({ from: [0.2, 0.1, -1.5], to: [0.15, 0.18, 0.7], appear: 1.0, vanish: 6.4, scale: 1.0, reach: 1.25 });
    // darwaze ke saamne khada ek aadmi, peeth humari taraf
    person({ from: [-1.9, 0, 0.9], ry: -Math.PI * 0.75, walk: false, fade: false, body: '#14151b' });
  }

  return {
    seconds: SECONDS,
    look: look_set,
    at: (t) => { at(t); for (const c of chars) c(t); },
    camera,
  };
}
