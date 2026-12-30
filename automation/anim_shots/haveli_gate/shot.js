// Haveli gate at night — fog, a swaying lantern, lightning far behind the roof.
// Our own shot code for the 3d-animator-lite engine (engine itself is cloned at
// build time, never committed — its licence forbids redistribution).
import { THREE, V } from 'lite/engine.js';

const SECONDS = 8;
const TURN = Math.PI * 2;
const wave = (t, turns, start = 0) => Math.sin((t / SECONDS) * TURN * turns + start);

export default async function (stage) {
  stage.sky({
    sun: V(-0.30, 0.06, -1),
    zenith: [0.010, 0.016, 0.040],
    horizon: [0.085, 0.080, 0.115],
    glow: [0.34, 0.17, 0.065],
    disc: 0,
    lit: [0.13, 0.12, 0.17],
    shade: [0.008, 0.012, 0.026],
    ground: [0.010, 0.011, 0.018],
    cover: 0.52,
    thick: 1.25,
    stars: 3,
    seed: 0.41,
  });

  stage.setAir({ haze: [0.020, 24, 0.88] });

  const stone = stage.weather(new THREE.MeshStandardMaterial({ color: '#4a443a', roughness: 0.96 }));
  const dark = stage.weather(new THREE.MeshStandardMaterial({ color: '#1a1712', roughness: 1 }));
  const shade = new THREE.MeshBasicMaterial({ color: '#06070a' });

  const put = (mesh, x, y, z) => {
    mesh.position.set(x, y, z);
    stage.scene.add(mesh);
    return mesh;
  };

  // ---- ground
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(240, 240), dark);
  ground.rotation.x = -Math.PI / 2;
  stage.scene.add(ground);

  // ---- the haveli: plinth, main block, two wings, verandah columns
  put(new THREE.Mesh(new THREE.BoxGeometry(34, 0.7, 9), stone), 0, 0.35, -13);
  put(new THREE.Mesh(new THREE.BoxGeometry(30, 11, 1.4), stone), 0, 5.5, -15);
  put(new THREE.Mesh(new THREE.BoxGeometry(1.6, 9.5, 10), stone), -15.2, 4.75, -10.5);
  put(new THREE.Mesh(new THREE.BoxGeometry(1.6, 9.5, 10), stone), 15.2, 4.75, -10.5);

  // roof line, slightly proud so it reads against the sky
  put(new THREE.Mesh(new THREE.BoxGeometry(32, 0.8, 2.0), stone), 0, 11.3, -15);
  put(new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.7, 10.8), stone), -15.2, 9.6, -10.5);
  put(new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.7, 10.8), stone), 15.2, 9.6, -10.5);

  // ---- the gate: black opening in the facade, with a lit door frame
  put(new THREE.Mesh(new THREE.BoxGeometry(3.0, 5.2, 0.5), shade), 0, 2.6, -14.2);
  put(new THREE.Mesh(new THREE.BoxGeometry(3.6, 0.28, 0.7), stone), 0, 4.35, -14.1);

  // ---- verandah columns in front of the facade
  for (let i = 0; i < 6; i++) {
    const x = -9 + i * 3.6;
    put(new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.40, 4.6, 14), stone), x, 2.9, -10.6);
    put(new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.30, 1.1), stone), x, 5.3, -10.6);
    put(new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.30, 1.1), stone), x, 0.55, -10.6);
  }
  put(new THREE.Mesh(new THREE.BoxGeometry(23, 0.6, 1.5), stone), 0, 5.6, -10.6);

  // ---- a few windows still lit, far apart, uneven
  const WIN = [[-11.5, 7.6, 0.9], [-7.0, 8.1, 0.7], [4.5, 7.4, 1.0], [9.8, 8.3, 0.6]];
  for (const [x, y, k] of WIN) {
    const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.0 * k, 0.62 * k, 0.24 * k) });
    put(new THREE.Mesh(new THREE.PlaneGeometry(1.5, 2.2), m), x, y, -14.25);
  }

  // ---- the lamp the camera walks towards: one warm point, swinging on its chain
  const lamp = new THREE.Mesh(
    new THREE.SphereGeometry(0.16, 16, 12),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(3.2, 1.9, 0.8) }),
  );
  stage.scene.add(lamp);
  const hinge = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 0.9, 6), dark);
  stage.scene.add(hinge);
  const light = new THREE.PointLight('#ffb066', 26, 34, 1.6);
  stage.scene.add(light);

  // ---- a banyan silhouette on the left, so the frame is not symmetrical
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.85, 9, 10), dark);
  put(trunk, -19, 4.5, -6);
  for (let i = 0; i < 5; i++) {
    const b = new THREE.Mesh(new THREE.CylinderGeometry(0.10, 0.22, 6.5, 7), dark);
    b.position.set(-19 + Math.cos(i * 1.9) * 2.2, 8.6, -6 + Math.sin(i * 1.9) * 2.2);
    b.rotation.set(0.5 * Math.cos(i * 2.3), i, 0.5 * Math.sin(i * 2.3));
    stage.scene.add(b);
  }

  // ---- the sun's own light (the sky only gives soft light)
  const lampSun = new THREE.DirectionalLight('#7f93b8', 1.1);
  lampSun.position.copy(stage.shared.uSun.value);
  stage.scene.add(lampSun);

  // ---- lightning: two short pulses, far behind the roof
  const flashLight = new THREE.DirectionalLight('#dfe9ff', 0);
  flashLight.position.set(4, 12, -40);
  stage.scene.add(flashLight);
  const pulse = (t, at, w) => Math.max(0, 1 - Math.abs(t - at) / w);
  const lightning = (t) =>
    pulse(t, 4.35, 0.16) * 0.9 + pulse(t, 4.62, 0.10) * 0.5 + pulse(t, 6.9, 0.13) * 0.35;

  return {
    seconds: SECONDS,
    look: { exposure: 1.0, contrast: 1.3, grain: 0.06 },
    at: (t) => {
      const sway = 0.16 * wave(t, 2, 0.4);
      lamp.position.set(3.6 + sway * 0.9, 3.15 + 0.10 * wave(t, 2, 1.1), -7.4 + sway * 0.3);
      hinge.position.set(3.6 + sway * 0.45, 3.6, -7.4);
      light.position.copy(lamp.position);
      light.intensity = 24 * (0.94 + 0.06 * wave(t, 7, 0.0)) + 6 * lightning(t);
      flashLight.intensity = 3.4 * lightning(t);
    },
    camera: (t) => {
      const k = t / SECONDS;
      const ease = k * k * (3 - 2 * k);
      return {
        eye: V(0.6 - 0.2 * ease, 1.78 - 0.10 * ease, 7.5 - 8.2 * ease),
        look: V(0.0, 3.35, -13.5),
        fov: 42,
        blur: 0.010,
        roll: 0.004 * wave(t, 1, 0.2),
      };
    },
  };
}
