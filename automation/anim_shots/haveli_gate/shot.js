// Haveli gate at night — moon behind the roof, fog on the ground, one lamp at the gate.
// Our own shot for the 3d-animator-lite engine (engine is cloned at build time, never
// committed — its licence forbids redistribution; everything rendered is ours).
import { THREE, V, hash } from 'lite/engine.js';

const SECONDS = 8;
const TURN = Math.PI * 2;
const wave = (t, turns, start = 0) => Math.sin((t / SECONDS) * TURN * turns + start);

export default async function (stage) {
  // The sky is lighter than the building on purpose: the roofline has to cut into it.
  stage.sky({
    sun: V(-0.42, 0.16, -1),          // moon, low and behind the roof on the left
    zenith: [0.020, 0.030, 0.072],
    horizon: [0.115, 0.105, 0.135],
    glow: [0.42, 0.24, 0.11],
    disc: 0.9,
    lit: [0.17, 0.19, 0.27],           // moonlight: cold, blue
    shade: [0.020, 0.026, 0.045],
    ground: [0.016, 0.015, 0.019],
    cover: 0.40,
    thick: 0.95,
    stars: 2.2,
    seed: 0.37,
  });

  // Air only between near and far: dense at the courtyard, gone by the treeline.
  stage.setAir({ haze: [0.026, 5.5, 0.86] });

  const stone = stage.weather(new THREE.MeshStandardMaterial({
    color: '#3b352c', roughness: 0.98, metalness: 0,
  }));
  const stoneDark = stage.weather(new THREE.MeshStandardMaterial({
    color: '#241f19', roughness: 1, metalness: 0,
  }));
  // wet stone: the lamp has to leave a streak in it, that is what sells night
  const ground = stage.weather(new THREE.MeshStandardMaterial({
    color: '#211d17', roughness: 0.62, metalness: 0.06,
  }), { mix: 0.35 });
  const black = new THREE.MeshBasicMaterial({ color: '#04050a' });

  const put = (mesh, x, y, z, ry = 0) => {
    mesh.position.set(x, y, z);
    mesh.rotation.y = ry;
    stage.scene.add(mesh);
    return mesh;
  };

  // ---------------------------------------------------------------- courtyard floor
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(220, 220, 1, 1), ground);
  floor.rotation.x = -Math.PI / 2;
  stage.scene.add(floor);

  // a slightly lighter path of worn stone, so the eye walks towards the gate
  const path = new THREE.Mesh(new THREE.PlaneGeometry(3.4, 26), stoneDark);
  path.rotation.x = -Math.PI / 2;
  path.position.set(0.4, 0.012, -1);
  stage.scene.add(path);

  // rubble near the camera: parallax, and a scale reference
  for (let i = 0; i < 34; i++) {
    const r = 0.07 + 0.17 * hash(i, 3);
    const b = new THREE.Mesh(new THREE.BoxGeometry(r, r * 0.42, r * 1.25), stoneDark);
    b.position.set(-6 + 12 * hash(i, 1), r * 0.16, 4 - 13 * hash(i, 2));
    b.rotation.set(hash(i, 4) * 0.3, hash(i, 5) * TURN, hash(i, 6) * 0.25);
    stage.scene.add(b);
  }

  // ---------------------------------------------------------------- the haveli
  put(new THREE.Mesh(new THREE.BoxGeometry(34, 0.8, 10), stoneDark), 0, 0.4, -13.5);   // plinth
  put(new THREE.Mesh(new THREE.BoxGeometry(30, 10.5, 1.5), stone), 0, 5.65, -15.5);    // main block
  put(new THREE.Mesh(new THREE.BoxGeometry(32, 0.9, 2.2), stone), 0, 11.3, -15.5);     // roof band
  put(new THREE.Mesh(new THREE.BoxGeometry(1.7, 9.6, 11), stone), -15.4, 4.8, -10.5);  // left wing
  put(new THREE.Mesh(new THREE.BoxGeometry(1.7, 9.6, 11), stone), 15.4, 4.8, -10.5);   // right wing
  put(new THREE.Mesh(new THREE.BoxGeometry(2.5, 0.7, 11.6), stone), -15.4, 9.7, -10.5);
  put(new THREE.Mesh(new THREE.BoxGeometry(2.5, 0.7, 11.6), stone), 15.4, 9.7, -10.5);

  // pilasters: vertical rhythm, so the wall is not one flat brown field
  for (let i = 0; i < 9; i++) {
    const x = -13.5 + i * 3.375;
    if (Math.abs(x) < 2.3) continue;
    put(new THREE.Mesh(new THREE.BoxGeometry(0.55, 9.4, 0.30), stoneDark), x, 5.6, -14.72);
    put(new THREE.Mesh(new THREE.BoxGeometry(0.85, 0.35, 0.5), stone), x, 0.72, -14.7);
  }

  // battlements: small teeth along the roof, they read as trouble against the sky
  for (let i = 0; i < 15; i++) {
    put(new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.75, 0.9), stone), -14.5 + i * 2.07, 12.0, -15.5);
  }

  // ---------------------------------------------------------------- the gate
  // A deep black opening, framed by a lintel and two posts: the hero of the frame.
  put(new THREE.Mesh(new THREE.BoxGeometry(3.2, 5.4, 1.8), black), 0, 2.7, -14.5);
  put(new THREE.Mesh(new THREE.BoxGeometry(4.4, 0.42, 2.4), stone), 0, 5.6, -14.4);
  put(new THREE.Mesh(new THREE.BoxGeometry(0.55, 5.2, 2.4), stone), -2.0, 2.6, -14.4);
  put(new THREE.Mesh(new THREE.BoxGeometry(0.55, 5.2, 2.4), stone), 2.0, 2.6, -14.4);
  put(new THREE.Mesh(new THREE.BoxGeometry(4.8, 0.5, 2.6), stone), 0, 0.55, -14.4);
  // one leaf of the door, ajar
  put(new THREE.Mesh(new THREE.BoxGeometry(1.45, 4.9, 0.16), stoneDark), -0.95, 3.1, -13.85, 0.42);

  // ---------------------------------------------------------------- verandah columns
  for (let i = 0; i < 6; i++) {
    const x = -9.4 + i * 3.76;
    if (Math.abs(x) < 2.6) continue;                       // keep the gate clear
    put(new THREE.Mesh(new THREE.CylinderGeometry(0.33, 0.40, 4.7, 14), stone), x, 2.9, -10.4);
    put(new THREE.Mesh(new THREE.BoxGeometry(1.05, 0.30, 1.05), stone), x, 5.35, -10.4);
    put(new THREE.Mesh(new THREE.BoxGeometry(1.05, 0.30, 1.05), stone), x, 0.6, -10.4);
  }
  put(new THREE.Mesh(new THREE.BoxGeometry(24, 0.55, 1.4), stone), 0, 5.65, -10.4);

  // ---------------------------------------------------------------- windows: recessed, with bars
  const win = (x, y, k) => {
    put(new THREE.Mesh(new THREE.BoxGeometry(1.75, 2.3, 0.30), black), x, y, -14.65);
    // pane sits IN FRONT of the recess (front face is -14.50), else the black box hides it
    const pane = new THREE.Mesh(
      new THREE.PlaneGeometry(1.30, 1.85),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(1.0 * k, 0.60 * k, 0.24 * k) }),
    );
    put(pane, x, y, -14.455);
    // three bars and a sill: without them a lit window is just a yellow rectangle
    for (let j = -1; j <= 1; j++) {
      put(new THREE.Mesh(new THREE.BoxGeometry(0.075, 1.9, 0.12), stoneDark), x + j * 0.44, y, -14.40);
    }
    put(new THREE.Mesh(new THREE.BoxGeometry(1.85, 0.10, 0.16), stoneDark), x, y + 0.98, -14.40);
    put(new THREE.Mesh(new THREE.BoxGeometry(1.85, 0.10, 0.16), stoneDark), x, y - 0.98, -14.40);
    put(new THREE.Mesh(new THREE.BoxGeometry(1.95, 0.22, 0.42), stone), x, y - 1.16, -14.55);
  };
  win(-11.4, 7.9, 1.45);
  win(-8.1, 8.3, 0.95);
  win(7.6, 7.7, 1.70);
  win(11.0, 8.5, 0.75);
  // one window on the upper storey, much dimmer, so the house feels lived in
  win(2.2, 9.2, 0.45);

  // ---------------------------------------------------------------- the lamp at the gate
  const lamp = new THREE.Mesh(
    new THREE.SphereGeometry(0.15, 16, 12),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(3.6, 2.1, 0.85) }),
  );
  stage.scene.add(lamp);
  const chain = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.75, 5), stoneDark);
  stage.scene.add(chain);
  const lampLight = new THREE.PointLight('#ffab5e', 78, 48, 1.35);
  stage.scene.add(lampLight);

  const inner = new THREE.PointLight('#ff9a4a', 26, 14, 1.6);
  inner.position.set(0.2, 2.4, -14.9);
  stage.scene.add(inner);

  // ---------------------------------------------------------------- banyan on the left
  const bark = new THREE.MeshStandardMaterial({ color: '#16130f', roughness: 1 });
  put(new THREE.Mesh(new THREE.CylinderGeometry(0.55, 1.0, 9.5, 10), bark), -20.5, 4.75, -7);
  for (let i = 0; i < 6; i++) {
    const a = i * 2.1;
    const b = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.24, 7.0, 7), bark);
    b.position.set(-20.5 + Math.cos(a) * 2.6, 9.2, -7 + Math.sin(a) * 2.6);
    b.rotation.set(0.55 * Math.cos(a * 1.7), i, 0.55 * Math.sin(a * 1.7));
    stage.scene.add(b);
  }

  // ---------------------------------------------------------------- light
  const moon = new THREE.DirectionalLight('#93a7d6', 1.5);        // rim from behind the roof
  moon.position.copy(stage.shared.uSun.value);
  stage.scene.add(moon);

  const fill = new THREE.DirectionalLight('#2b3550', 0.25);        // weak blue from the camera side
  fill.position.set(1, 3, 12);
  stage.scene.add(fill);

  // lightning answers twice, far behind the roof
  const flash = new THREE.DirectionalLight('#dfe9ff', 0);
  flash.position.set(6, 14, -46);
  stage.scene.add(flash);
  const pulse = (t, at, w) => Math.max(0, 1 - Math.abs(t - at) / w);
  const strike = (t) => pulse(t, 4.30, 0.15) * 1.0 + pulse(t, 4.56, 0.09) * 0.55 + pulse(t, 6.85, 0.12) * 0.30;

  return {
    seconds: SECONDS,
    look: { exposure: 1.25, contrast: 1.28, grain: 0.045, corner: 0.30 },
    at: (t) => {
      const sway = 0.17 * wave(t, 2, 0.35);
      const flicker = 0.93 + 0.07 * wave(t, 9, 0) + 0.05 * wave(t, 23, 1.2);
      lamp.position.set(2.35 + sway * 0.80, 3.05 + 0.10 * wave(t, 2, 1.0), -13.1 + sway * 0.22);
      chain.position.set(2.35 + sway * 0.40, 3.55, -13.1);
      lampLight.position.copy(lamp.position);
      lampLight.intensity = 72 * flicker + 12 * strike(t);
      flash.intensity = 4.2 * strike(t);
    },
    camera: (t) => {
      const k = t / SECONDS;
      const ease = k * k * (3 - 2 * k);
      return {
        eye: V(1.25 - 0.40 * ease, 1.72 + 0.10 * ease, 10.0 - 3.4 * ease),
        look: V(0.10, 5.05, -15.4),
        fov: 46,
        blur: 0.012,
        roll: 0.005 * wave(t, 1, 0.2),
      };
    },
  };
}
