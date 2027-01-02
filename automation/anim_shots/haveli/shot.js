// Haveli — eight looks from one file. q=look=gate| courtyard|room|stairs|well|roof|path|door
// Own shot code for the 3d-animator-lite engine (engine cloned at build time, never
// committed: its licence forbids redistribution. Everything rendered is ours).
import { THREE, V, hash } from 'lite/engine.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { clone as skeletonClone } from 'three/addons/utils/SkeletonUtils.js';

const SECONDS = 8;
const TURN = Math.PI * 2;
const wave = (t, turns, start = 0) => Math.sin((t / SECONDS) * TURN * turns + start);

export default async function (stage, q) {
  const look = (q && q.get('look')) || 'gate';
  const v = Number((q && q.get('v')) || 0);

  // ---------------------------------------------------------------- sky
  // ------------------------------------------------ har kahani ke apne log
  // cast seed har video ke saath badalta hai: kapde, rang, moochh, pagdi, bhoot ka
  // prakar. Isliye har kahani mein naye log dikhte hain, same nahi.
  const castSeed = Number((q && q.get('cast')) || 1) || 1;
  const ghostKind = Number((q && q.get('gkind')) || 0) % 4;
  const noGhost = q && q.get('gmode') === '0';
  const rnd = (i) => {
    const x = Math.sin(castSeed * 12.9898 + i * 78.233) * 43758.5453;
    return x - Math.floor(x);
  };
  const pick = (arr, i) => arr[Math.min(arr.length - 1, Math.floor(rnd(i) * arr.length))];
  const KURTA = ['#4a5a72', '#6b4a3a', '#3f4f3e', '#7a6752', '#5a5560', '#8a7458',
                 '#46564f', '#6b4a44', '#8f8a7c', '#3f4d63', '#7d6247', '#4d5566'];
  const SARI = ['#cfcabd', '#9c4a3a', '#b09048', '#6a4a70', '#456a7c', '#a86a78', '#7c7050'];
  const LOWER = ['#ddd6c4', '#cfc8b6', '#c2bba8', '#b6ae9c', '#cbc3b0', '#bfb7a4'];
  const PAGDI = ['#e2d8bc', '#cfa96a', '#b97f3e', '#dcc9a2', '#a8672f', '#e8e0c8'];
  const SKIN = ['#8a6446', '#7d5a40', '#96704c', '#6f4f38', '#a07a55', '#8f6b4a'];
  const LEGACY = new Set(['#31323c', '#34353f', '#3a3b46', '#3b3c47', '#3c3d48',
                          '#15161c', '#14151b', '#e4ddcb']);
  let personN = 0;

  // ------------------------------------------------ asli photo wale log
  // Engine shot folder ko /shot/ par serve karta hai, isliye PNG wahin se aata
  // hai. Yeh asli insaan ki photo hai (background kaata hua), gol tukdon se bana
  // mannequin nahi — chehra asli lagta hai.
  const PEOPLE = {
    man: 0.3322, young: 0.2944, woman: 0.3100,
    old: 0.3511, girl: 0.2822, ghost: 0.2878,
  };
  const texCache = (stage.__peopleTex = stage.__peopleTex || {});
  const peopleTex = (name) => {
    if (!texCache[name]) {
      const t = new THREE.TextureLoader().load('/shot/people/' + name + '.png');
      if ('SRGBColorSpace' in THREE) t.colorSpace = THREE.SRGBColorSpace;
      t.anisotropy = 4;
      t.minFilter = THREE.LinearMipmapLinearFilter;
      texCache[name] = t;
    }
    return texCache[name];
  };
  const PHOTO_H = 1.74;
  // pairon ke neeche halki parchhai — warna photo hawa mein chipki lagti hai
  let shadowTex = null;
  const blobShadow = () => {
    if (shadowTex) return shadowTex;
    if (typeof document === 'undefined') return null;
    const c = document.createElement('canvas');
    c.width = c.height = 128;
    const g2 = c.getContext('2d');
    const grd = g2.createRadialGradient(64, 64, 3, 64, 64, 62);
    grd.addColorStop(0, 'rgba(0,0,0,0.90)');
    grd.addColorStop(0.50, 'rgba(0,0,0,0.40)');
    grd.addColorStop(1, 'rgba(0,0,0,0)');
    g2.fillStyle = grd;
    g2.fillRect(0, 0, 128, 128);
    shadowTex = new THREE.CanvasTexture(c);
    return shadowTex;
  };
  const photoPerson = (root, name, { black = false, tint = null, opacity = 1,
                                      strength = 0.11, shadow = true } = {}) => {
    const tex = peopleTex(name);
    const m = new THREE.MeshStandardMaterial({
      map: tex,
      color: black ? new THREE.Color('#0a0b12') : new THREE.Color(tint || '#ffffff'),
      roughness: 0.95, metalness: 0,
      transparent: true, opacity,
      alphaTest: 0.32,
      side: THREE.DoubleSide,
      depthWrite: true,
      emissive: black ? new THREE.Color('#000000') : new THREE.Color('#ffffff'),
      emissiveMap: black ? null : tex,
      emissiveIntensity: black ? 0 : strength,
    });
    const h = PHOTO_H, w = h * (PEOPLE[name] || 0.30);
    const plane = new THREE.Mesh(new THREE.PlaneGeometry(w, h), m);
    // kabhi mirror — dono aadmi bilkul ek jaise khade na lagein
    plane.scale.x = (rnd(personN * 31 + 5) > 0.5) ? -1 : 1;
    plane.position.y = h / 2 - 0.02;
    const g = new THREE.Group();
    g.add(plane);
    let shM = null;
    if (shadow && blobShadow()) {
      shM = new THREE.MeshBasicMaterial({ map: blobShadow(), transparent: true,
                                          opacity: 0.58, depthWrite: false });
      const sh = new THREE.Mesh(new THREE.PlaneGeometry(0.90, 0.62), shM);
      sh.rotation.x = -Math.PI / 2;
      sh.position.y = 0.014;
      g.add(sh);
    }
    root.add(g);
    return { g, m, shM };
  };

  // ------------------------------------------------ asli 3D character
  // Photo cutout ki jagah ek rigged 3D insaan (Ready Player Me avatar, Mixamo
  // naamon wali haddiyan). Chalne/bolne ki animation hum khud haddiyon par lagate
  // hain — koi banayi hui clip nahi, isliye har scene mein theek chalti hai.
  const AV = { ready: false, scene: null };
  const ensureAvatar = async () => {
    if (AV.ready) return true;
    try {
      const g = await new Promise((res, rej) =>
        new GLTFLoader().load('/shot/models/avatar.glb', res, undefined, rej));
      AV.scene = g.scene;
      AV.ready = true;
    } catch (e) {
      AV.ready = false;
    }
    return AV.ready;
  };

  const person3d = ({ from, to = from, t0 = 0, t1 = SECONDS, ry = 0, scale = 1,
                      walk = true, steps = 2, sari = false, fade = true,
                      body = null, skinTone = null, black = false,
                      win = null, phase = 0, talk = false, moustache = null,
                      turban = null, blink = true, beard = null, lower = null,
                      photo = null, photoTint = null }) => {
    const root = new THREE.Group();
    stage.scene.add(root);
    people.push(root);

    const pi = personN++;
    const bodyC = body && !LEGACY.has(body) ? body : (sari ? pick(SARI, pi * 3 + 1) : pick(KURTA, pi * 3 + 1));
    const lowerC = lower && !LEGACY.has(lower) ? lower : pick(LOWER, pi * 5 + 2);
    const skinC = skinTone && !LEGACY.has(skinTone) ? skinTone : pick(SKIN, pi * 7 + 3);
    const tall = 0.94 + 0.12 * rnd(pi * 19 + 7);
    const mous = moustache === null ? rnd(pi * 11 + 4) > 0.30 : moustache;

    const model = skeletonClone(AV.scene);
    const mats = [];
    model.traverse((o) => {
      if (!o.isMesh) return;
      o.frustumCulled = false;
      o.castShadow = !black;
      o.receiveShadow = false;
      const nm = `${o.name || ''} ${(o.material && o.material.name) || ''}`;
      const m = black
        ? new THREE.MeshBasicMaterial({ color: '#05060a', transparent: true, opacity: 1 })
        : (() => {
            const c = o.material.clone();
            c.transparent = true;
            c.opacity = 1;
            // is avatar ki "headwear" ek fedora topi hai — gaon ke aadmi ke liye galat.
            // Hata kar apne baal lagate hain (neeche).
            if (/Headwear|Outfit_Top|Outfit_Bottom|Footwear/i.test(nm)) o.visible = false;
            if (/Hair/i.test(nm)) c.color = new THREE.Color('#0d0b0a');
            else if (/Eye|Teeth/i.test(nm)) { /* jaisa hai waisa */ }
            else if (/Outfit_Top/i.test(nm)) c.color = new THREE.Color(bodyC);
            else if (/Outfit_Bottom/i.test(nm)) c.color = new THREE.Color(lowerC);
            else if (/Footwear/i.test(nm)) c.color = new THREE.Color('#241d16');
            else if (/Skin|Body|Head|Beard/i.test(nm)) c.color = new THREE.Color(skinC);
            c.roughness = Math.min(1, (c.roughness ?? 0.8) + 0.1);
            return c;
          })();
      o.material = m;
      mats.push(m);
    });

    // naap: 1.72 m ka insaan, pair zameen par
    // raat ke scene mein chehra andhere mein na doobe
    if (!black && !day) {
      const fl = new THREE.PointLight('#ffd9b6', indoor ? 1.1 : 0.9, 3.4, 2);
      fl.position.set(0, 1.62, 0.55);
      root.add(fl);
    }
    const bb = new THREE.Box3().setFromObject(model);
    const H = bb.max.y - bb.min.y;
    // sar ka naap asli head mesh se — bone-local units me (scale lagne se pehle)
    let headR = 0;
    let headY = null;
    let headTop = null;
    const headMesh = model.getObjectByName('Wolf3D_Head');
    const headBone = model.getObjectByName('Head');
    if (headMesh && headBone) {
      const hb = new THREE.Box3().setFromObject(headMesh);
      const hc = hb.getCenter(new THREE.Vector3());
      const bp = headBone.getWorldPosition(new THREE.Vector3());
      headR = Math.max(hb.max.x - hb.min.x, hb.max.z - hb.min.z) * 0.5;
      headY = hc.y - bp.y;
      headTop = hb.max.y - bp.y;
    }
    const kk = (1.72 * tall) / Math.max(0.3, bb.max.y - bb.min.y);
    model.scale.multiplyScalar(kk * scale);
    model.position.y = -bb.min.y * kk * scale;
    root.add(model);

    const B = {};
    const rest = {};
    model.traverse((o) => {
      if (o.isBone) { B[o.name] = o; rest[o.name] = o.quaternion.clone(); }
    });

    // kapde: is avatar par suit + bow-tie aata hai, gaon ke liye galat.
    // Outfit ke mesh chhupa diye. Ab kurta-pajama haddi par pehna dete hain —
    // naap avatar ke asli mesh se lete hain (andaza nahi), warna kapda body se
    // chhota ya bada baithta hai.
    if (!black) {
      const turb = turban === null ? rnd(pi * 13 + 5) > 0.76 : turban;
      const cloth = (col, rough = 0.93) => new THREE.MeshStandardMaterial({
        color: col, roughness: rough, transparent: true, opacity: 1 });
      const cyl = (rt, rb, h, seg = 14) => new THREE.CylinderGeometry(rt, rb, h, seg, 1, false);
      const wear = (geo, mat, bone, x, y, z, sx = 1, sy = 1, sz = 1) => {
        if (!bone) return null;
        const m = new THREE.Mesh(geo, mat);
        m.position.set(x, y, z);
        m.scale.set(sx, sy, sz);
        m.castShadow = true;
        m.receiveShadow = false;
        m.frustumCulled = false;
        bone.add(m);
        mats.push(mat);
        return m;
      };
      const topM = cloth(bodyC);
      const lowM = cloth(lowerC, 0.96);

      const chest = H * 0.088;
      wear(cyl(chest * 0.88, chest * 0.99, H * 0.30), topM,
        B.Spine1 || B.Spine, 0, H * 0.045, 0, 1, 1, 0.70);
      // gol kandhe — warna kurta naliki (pipe) jaisa lagta hai
      wear(new THREE.SphereGeometry(chest * 0.90, 18, 12), topM,
        B.Spine2 || B.Spine1 || B.Spine, 0, H * 0.034, 0, 1.26, 0.56, 0.80);
      // gala
      wear(cyl(chest * 0.38, chest * 0.50, H * 0.045, 16), topM,
        B.Spine2 || B.Spine1 || B.Spine, 0, H * 0.078, -H * 0.004, 1, 1, 0.86);
      // kamar se ghutne tak daaman (kurta)
      wear(cyl(chest * 1.00, chest * 1.26, H * 0.30), topM,
        B.Hips, 0, -H * 0.115, 0, 1, 1, 0.72);

      for (const nm2 of ['Left', 'Right']) {
        // baaju: kandhe se kohni tak ek hi naali, jod par gol hissa
        wear(cyl(H * 0.040, H * 0.033, H * 0.195), topM, B[nm2 + 'Arm'], 0, H * 0.072, 0);
        wear(new THREE.SphereGeometry(H * 0.034, 12, 10), topM,
          B[nm2 + 'ForeArm'], 0, 0, 0, 1, 1, 1);
        wear(cyl(H * 0.032, H * 0.027, H * 0.135), topM, B[nm2 + 'ForeArm'], 0, H * 0.052, 0);
        wear(cyl(H * 0.062, H * 0.050, H * 0.250), lowM, B[nm2 + 'UpLeg'], 0, H * 0.075, 0);
        wear(cyl(H * 0.048, H * 0.038, H * 0.215), lowM, B[nm2 + 'Leg'], 0, H * 0.055, 0);
      }

      // sar: baal ya pagdi — sar ke asli upri hadd (headTop) se naap
      const hairM = cloth('#151210', 0.95);
      if (headTop !== null && headR > 0) {
        if (turb && !sari) {
          const pc = cloth(pick(PAGDI, pi * 3 + 2), 0.95);
          const pc2 = cloth(pick(PAGDI, pi * 5 + 4), 0.95);
          const cap = wear(new THREE.SphereGeometry(headR * 1.00, 18, 12, 0, Math.PI * 2, 0, Math.PI * 0.58),
            pc, B.Head, 0, headTop - headR * 0.44, -headR * 0.02, 1.00, 0.62, 1.00);
          if (cap) cap.rotation.x = 0.10;
          // kapde ki lapet (teen ring) — maathe ke upar, aankhon par nahi
          for (let ri = 0; ri < 3; ri++) {
            const rr = headR * (1.00 - ri * 0.05);
            const rg = wear(new THREE.TorusGeometry(rr, headR * 0.11, 8, 22), ri % 2 ? pc2 : pc,
              B.Head, 0, headTop - headR * (0.70 - ri * 0.21), -headR * 0.02, 1.0, 1.0, 1.02);
            if (rg) rg.rotation.x = Math.PI / 2;
          }
        } else {
          const hair = wear(new THREE.SphereGeometry(headR * 1.02, 18, 12, 0, Math.PI * 2, 0, Math.PI * 0.70),
            hairM, B.Head, 0, headTop - headR * 0.74, -headR * 0.06, 1.0, 1.0, 1.04);
          if (hair) hair.rotation.x = 0.16;
        }
        if (mous && !sari) {
          wear(new THREE.BoxGeometry(headR * 0.62, headR * 0.115, headR * 0.22), hairM,
            B.Head, 0, headY - headR * 0.34, headR * 0.88);
        }
      }
    }

    // chalne ki chaal — haddiyon ko seedha "aim" karte hain (X/Y/Z axis ka
    // andaza lagane ki zaroorat nahi: bone ki +Y dish ko target ki taraf ghumao)
    const _v1 = new THREE.Vector3(), _qFix = new THREE.Quaternion(),
          _wq = new THREE.Quaternion(), _inv = new THREE.Quaternion(),
          _cur = new THREE.Quaternion();
    const aim = (bone, tx, ty, tz) => {
      if (!bone || !bone.parent) return;
      bone.parent.updateWorldMatrix(true, false);
      bone.parent.getWorldQuaternion(_wq);
      _cur.multiplyQuaternions(_wq, bone.quaternion);
      _v1.set(0, 1, 0).applyQuaternion(_cur).normalize();
      const len = Math.hypot(tx, ty, tz) || 1;
      const tgt = new THREE.Vector3(tx / len, ty / len, tz / len);
      _qFix.setFromUnitVectors(_v1, tgt);
      _inv.copy(_wq).invert();
      bone.quaternion.copy(
        _inv.multiply(_qFix).multiply(_wq).multiply(bone.quaternion));
    };

    const pose = (t) => {
      for (const n in B) B[n].quaternion.copy(rest[n]);
      const ph = (t / SECONDS) * TURN * steps + phase;
      const sw = Math.sin(ph);
      const br = Math.sin(t * 1.5 + phase);

      if (walk) {
        // pair: aage-peeche, ghutna peeche mudta hai
        const thigh = 0.55 * sw;
        aim(B.LeftUpLeg, 0, -1, thigh);
        aim(B.RightUpLeg, 0, -1, -thigh);
        aim(B.LeftLeg, 0, -1, thigh - 1.15 * Math.max(0, -sw));
        aim(B.RightLeg, 0, -1, -thigh - 1.15 * Math.max(0, sw));
        aim(B.LeftFoot, 0, -1, 0.15);
        aim(B.RightFoot, 0, -1, 0.15);
        // haath ulti taraf jhoolte hain
        aim(B.LeftArm, 0.20, -1, -0.42 * sw);
        aim(B.RightArm, -0.20, -1, 0.42 * sw);
        aim(B.LeftForeArm, 0.16, -1, -0.42 * sw - 0.30);
        aim(B.RightForeArm, -0.16, -1, 0.42 * sw - 0.30);
      } else {
        // khada: haath neeche, saans, halka jhoolna
        aim(B.LeftArm, 0.19, -1, 0.04 * br);
        aim(B.RightArm, -0.19, -1, 0.04 * Math.sin(t * 1.3 + phase));
        aim(B.LeftForeArm, 0.15, -1, -0.22);
        aim(B.RightForeArm, -0.15, -1, -0.22);
        aim(B.LeftUpLeg, 0, -1, 0.02 * br);
        aim(B.RightUpLeg, 0, -1, 0);
        aim(B.LeftLeg, 0, -1, 0.02);
        aim(B.RightLeg, 0, -1, 0);
      }
      // bolte waqt haath halka uthta hai
      if (talk && B.RightForeArm) aim(B.RightForeArm, -0.35, -1, -0.85 + 0.25 * Math.sin(t * 2.6 + phase));
      // sar zinda lage
      if (B.Head) {
        if (talk) aim(B.Head, 0.10 * Math.sin(t * 1.6 + phase), 1, 0.06 * Math.sin(t * 2.3));
        else aim(B.Head, 0.06 * Math.sin(t * 0.9 + phase), 1, 0.03);
      }
      if (B.Spine) B.Spine.rotateY(0.05 * Math.sin(t * 0.85 + phase));
    };

    const tick = (t) => {
      const k = Math.min(1, Math.max(0, (t - t0) / Math.max(0.001, t1 - t0)));
      const x = from[0] + (to[0] - from[0]) * k;
      const y = from[1] + (to[1] - from[1]) * k;
      const z = from[2] + (to[2] - from[2]) * k;
      const sw = Math.sin((t / SECONDS) * TURN * steps + phase);
      root.position.set(x, y + (walk ? 0.022 * Math.abs(sw) : 0.006 * wave(t, 2)), z);
      root.rotation.y = ry + (walk ? 0 : 0.03 * wave(t, 1, 0.6));
      pose(t);
      let op = 1;
      if (win) op = smooth(win[0], win[0] + 0.4, t) * (1 - smooth(win[1], win[1] + 0.4, t));
      else if (fade) op = smooth(0, 0.55, t) * (1 - smooth(SECONDS - 0.75, SECONDS - 0.05, t));
      if (win || fade) {
        for (const m of mats) m.opacity = op;
        root.visible = op > 0.02;
      }
    };
    chars.push(tick);
    return root;
  };

  const indoor = look === 'room' || look === 'stairs' || look === 'door' || look === 'kothri';
  const day = look === 'gaon' || look === 'khet' || look === 'angana';
  // frame=0 poora drishya, 1 kamar se upar, 2 chehre ka close-up
  const frameIn = q && q.get('frame');
  const frameSel = (frameIn !== null && frameIn !== '') ? Number(frameIn) : v % 3;
  stage.sky(day ? {
    sun: V(0.52, 0.54, 0.46),
    zenith: [0.075, 0.20, 0.52],
    horizon: [0.66, 0.60, 0.50],
    glow: [1.10, 0.82, 0.52],
    disc: 3.0,
    lit: [1.75, 1.62, 1.38],
    shade: [0.26, 0.34, 0.46],
    ground: [0.13, 0.11, 0.085],
    cover: 0.42,
    thick: 0.85,
    stars: 0,
    seed: 0.37 + 0.11 * v,
  } : {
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

  stage.setAir({ haze: day ? [0.011, 6.0, 0.52] : indoor ? [0.014, 4.5, 0.55] : [0.026, 5.5, 0.86] });

  // 3D character pehle load karo — warna scene photo cutout se ban jayega
  await ensureAvatar();

  // ---------------------------------------------------------------- materials
  // Deewar aur zameen par bareek daane (plaster/patthar). Bina iske sab surfaces
  // computer ki flat mustard dikhti hain.
  const grain = (amount = 0.30, scale = 7.0) => `
    void more(vec3 p, vec3 n, inout vec3 c, inout float rough) {
      float g = 0.55 * noise(p * ${scale.toFixed(1)}).r + 0.30 * noise(p * ${(scale * 3.3).toFixed(1)}).g
              + 0.15 * noise(p * ${(scale * 8.7).toFixed(1)}).b;
      c *= ${(1 - amount).toFixed(2)} + ${(2 * amount).toFixed(2)} * g;
      rough = clamp(rough * (0.88 + 0.24 * g), 0.05, 1.0);
    }`;

  const stone = stage.weather(new THREE.MeshStandardMaterial({ color: '#3b352c', roughness: 0.98, metalness: 0 }),
    { mix: 0.45, glsl: grain(0.26, 6.0) });
  const stoneDark = stage.weather(new THREE.MeshStandardMaterial({ color: '#241f19', roughness: 1, metalness: 0 }),
    { mix: 0.45, glsl: grain(0.22, 6.0) });
  // Sukhi mitti: weather ka mix kam, warna roughness gir ke zameen paani jaisi
  // chamakti hai aur har scene mein baadh jaisa lagta hai.
  const ground = stage.weather(new THREE.MeshStandardMaterial({ color: '#211d17', roughness: 0.97, metalness: 0.0 }),
    { mix: 0.10, bump: 0.22, size: 3.0, glsl: grain(0.24, 2.4) });
  const mud = stage.weather(new THREE.MeshStandardMaterial({ color: '#2a2118', roughness: 0.95, metalness: 0.0 }), { mix: 0.18, bump: 0.25, size: 2.0 });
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
    const s = new THREE.Mesh(new THREE.SphereGeometry(0.085, 14, 10), glow(2.0, 1.05, 0.40));
    s.position.set(x, y, z);
    stage.scene.add(s);
    return { light: l, ball: s, base: new THREE.Vector3(x, y, z) };
  };

  let _moon = null;
  const moonLight = () => {
    if (_moon) return _moon;
    const m = new THREE.DirectionalLight('#93a7d6', 1.7);
    m.position.copy(stage.shared.uSun.value).multiplyScalar(46);
    m.castShadow = true;
    m.shadow.mapSize.set(1024, 1024);
    m.shadow.bias = -0.0016;
    m.shadow.normalBias = 0.045;
    const c = m.shadow.camera;
    c.left = -22; c.right = 22; c.top = 22; c.bottom = -22; c.near = 1; c.far = 130;
    c.updateProjectionMatrix();
    stage.scene.add(m);
    stage.scene.add(m.target);
    const fill = new THREE.DirectionalLight('#2b3550', 0.34);
    fill.position.set(1, 3, 12);
    stage.scene.add(fill);
    // aasman-zameen ki halki roshni — bina iske ped aur log kaale dhabbe lagte hain
    const hemi = new THREE.HemisphereLight('#3f5480', '#2a2018', 0.85);
    stage.scene.add(hemi);
    _moon = m;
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
  const personPhoto = ({ from, to = from, t0 = 0, t1 = SECONDS, ry = 0, scale = 1,
                    walk = true, steps = 2, sari = false, fade = true,
                    body = null, skinTone = null, black = false,
                    win = null, phase = 0, talk = false, moustache = null,
                    turban = null, blink = true, beard = null, lower = null,
                    photo = null, photoTint = null }) => {
    const root = new THREE.Group();
    stage.scene.add(root);
    people.push(root);

    // is kahani ke is aadmi ka apna rang-roop
    const pi = personN++;
    const bodyC = body && !LEGACY.has(body) ? body : (sari ? pick(SARI, pi * 3 + 1) : pick(KURTA, pi * 3 + 1));
    const lowerC = lower && !LEGACY.has(lower) ? lower : pick(LOWER, pi * 5 + 2);
    const skinC = skinTone && !LEGACY.has(skinTone) ? skinTone : pick(SKIN, pi * 7 + 3);
    const mous = moustache === null ? rnd(pi * 11 + 4) > 0.30 : moustache;
    const turb = turban === null ? rnd(pi * 13 + 5) > 0.76 : turban;
    const berd = beard === null ? rnd(pi * 17 + 6) > 0.80 : beard;
    const tall = 0.94 + 0.12 * rnd(pi * 19 + 7);

    const cloth = black
      ? new THREE.MeshBasicMaterial({ color: '#030407', transparent: true, opacity: 1 })
      : new THREE.MeshStandardMaterial({
          color: bodyC, roughness: 0.92, transparent: true, opacity: 1,
          side: sari ? THREE.DoubleSide : THREE.FrontSide,
          emissive: new THREE.Color(sari ? 0.05 : 0.016, sari ? 0.05 : 0.017, sari ? 0.045 : 0.022),
        });
    const skin = black
      ? new THREE.MeshBasicMaterial({ color: '#030407', transparent: true, opacity: 1 })
      : new THREE.MeshStandardMaterial({ color: skinC, roughness: 0.66, metalness: 0.02, transparent: true, opacity: 1 });
    const hairM = black
      ? new THREE.MeshBasicMaterial({ color: '#030407', transparent: true, opacity: 1 })
      : new THREE.MeshStandardMaterial({ color: '#0a0908', roughness: 1, transparent: true, opacity: 1 });
    const parts = [cloth, skin, hairM];

    // kaun sa asli chehra — sari wali aurat, chhoti ladki, ya aadmi
    const photoName = photo || (sari ? 'woman'
      : (scale < 0.82 ? 'girl' : ['man', 'young', 'man', 'old'][pi % 4]));
    // din ki roshni mein photo ko khud se chamakna nahi chahiye, raat mein thoda
    const blend = black ? 0 : (day ? 0.04 : indoor ? 0.10 : 0.15);
    const shot = photoPerson(root, photoName, {
      black, tint: photoTint || (day ? null : '#e6ebf5'), strength: blend,
    });
    parts.push(shot.m);
    if (shot.shM) parts.push(shot.shM);

    const limb = (len, r, mat, px, py) => {
      const g = new THREE.Group();
      g.position.set(px, py, 0);
      const m = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.8, r, len, 8), mat);
      m.position.y = -len / 2;
      g.add(m);
      root.add(g);
      return g;
    };

    // neeche ka kapda (dhoti/pyjama) kurti se alag rang ka — warna aadmi ek safed
    // khambha lagta hai
    const lowerM = black
      ? new THREE.MeshBasicMaterial({ color: '#030407', transparent: true, opacity: 1 })
      : new THREE.MeshStandardMaterial({ color: lowerC, roughness: 0.94, transparent: true, opacity: 1 });
    parts.push(lowerM);

    const legL = limb(0.92, 0.105, lowerM, -0.11, 0.92);
    const legR = limb(0.92, 0.105, lowerM, 0.11, 0.92);

    // haath: kandhe se kohni tak basta, uske aage nangi baah
    const armL = limb(0.34, 0.072, cloth, -0.252, 1.395);
    const armR = limb(0.34, 0.072, cloth, 0.252, 1.395);
    for (const [a, sx] of [[armL, -1], [armR, 1]]) {
      const fore = new THREE.Mesh(new THREE.CylinderGeometry(0.048, 0.056, 0.32, 8), skin);
      fore.position.y = -0.45;
      a.add(fore);
      const hand = new THREE.Mesh(new THREE.SphereGeometry(0.056, 8, 7), skin);
      hand.position.y = -0.63;
      hand.scale.set(1, 1.15, 0.8);
      a.add(hand);
    }

    // seene aur kamar alag — ek seedha dabba mannequin lagta hai
    const chest = new THREE.Mesh(new THREE.CylinderGeometry(0.208, 0.188, 0.365, 16), cloth);
    chest.position.y = 1.28;
    chest.scale.set(1, 1, 0.86);
    root.add(chest);
    const belly = new THREE.Mesh(new THREE.CylinderGeometry(0.186, 0.174, 0.305, 16), cloth);
    belly.position.y = 1.00;
    belly.scale.set(1, 1, 0.84);
    root.add(belly);
    // kandhe gol
    for (const sx of [-1, 1]) {
      const sh = new THREE.Mesh(new THREE.SphereGeometry(0.084, 10, 8), cloth);
      sh.position.set(0.190 * sx, 1.400, 0);
      sh.scale.set(1.05, 0.92, 0.95);
      root.add(sh);
    }
    // dhoti ka ghumaav
    if (!sari) {
      const dhoti = new THREE.Mesh(new THREE.CylinderGeometry(0.215, 0.245, 0.62, 12), lowerM);
      dhoti.position.set(0, 0.72, 0);
      root.add(dhoti);
    }

    // ------------------------------------------------ sar aur chehra (v4)
    // Sab kuch gol tukdon se — dabbe (box) roshni mein slab jaise dikhte hain,
    // isliye chehra mannequin lagta tha. Ab khopdi, gaal, bhaunh, naak, hoth sab
    // ellipsoid hain.
    const headG = new THREE.Group();
    headG.position.y = 1.60;
    root.add(headG);

    const mk = (c, r = 0.6, m = 0.05) => black
      ? new THREE.MeshBasicMaterial({ color: '#030407', transparent: true, opacity: 1 })
      : new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m, transparent: true, opacity: 1 });
    const eyeWhiteM = mk('#cbc2b1', 0.52, 0.02);
    const irisM = mk('#20130f', 0.22, 0.10);
    const lipM = mk('#7d5a4c', 0.66, 0.02);
    const mouthM = mk('#180b09', 0.90, 0.0);
    const teethM = mk('#ded8c6', 0.40, 0.02);
    const socketM = black ? mk('#030407', 1, 0)
      : new THREE.MeshStandardMaterial({
          color: new THREE.Color(skinC).multiplyScalar(0.58), roughness: 0.88,
          transparent: true, opacity: 1 });
    parts.push(eyeWhiteM, irisM, lipM, mouthM, teethM, socketM);

    const blob = (mat, x, y, z, rx, ry, rz, sx = 1, sy = 1, sz = 1, seg = 14) => {
      const m = new THREE.Mesh(new THREE.SphereGeometry(rx, seg, Math.max(8, seg - 3)), mat);
      m.position.set(x, y, z);
      m.scale.set(sx, sy, sz);
      headG.add(m);
      return m;
    };

    // khopdi
    blob(skin, 0, 0.004, 0, 0.125, 0, 0, 0.94, 1.12, 1.00, 18);
    // jabda
    blob(skin, 0, -0.072, 0.014, 0.098, 0, 0, 0.95, 0.86, 0.90);
    // thuddi
    blob(skin, 0, -0.108, 0.052, 0.040, 0, 0, 1.10, 0.85, 0.80);
    // gaal
    blob(skin, -0.054, -0.016, 0.086, 0.048, 0, 0, 1.00, 0.82, 0.55);
    blob(skin, 0.054, -0.016, 0.086, 0.048, 0, 0, 1.00, 0.82, 0.55);
    // bhaunh ki haddi (chapti, aage nikli hui)
    blob(skin, 0, 0.048, 0.094, 0.068, 0, 0, 1.18, 0.30, 0.40);

    // aankh: socket, safed, putli, palak
    const eyes = [];
    for (const sx of [-1, 1]) {
      blob(socketM, 0.048 * sx, 0.016, 0.096, 0.040, 0, 0, 1.02, 0.86, 0.34);
      const eg = new THREE.Group();
      eg.position.set(0.048 * sx, 0.016, 0.107);
      const ball = new THREE.Mesh(new THREE.SphereGeometry(0.020, 12, 10), eyeWhiteM);
      ball.scale.set(1.05, 0.88, 0.42);
      eg.add(ball);
      const iris = new THREE.Mesh(new THREE.SphereGeometry(0.0088, 10, 8), irisM);
      iris.position.set(0.0012 * sx, -0.0008, 0.0072);
      iris.scale.set(1, 1, 0.34);
      eg.add(iris);
      const spark = new THREE.Mesh(new THREE.SphereGeometry(0.0022, 6, 5), eyeWhiteM);
      spark.position.set(0.0032 * sx, 0.0040, 0.0112);
      eg.add(spark);
      const lid = new THREE.Mesh(
        new THREE.SphereGeometry(0.020, 12, 8, 0, Math.PI * 2, 0, Math.PI * 0.52), skin);
      lid.position.set(0, 0.004, 0.002);
      lid.rotation.x = -0.75;
      lid.scale.set(1.10, 0.92, 0.50);
      eg.add(lid);
      headG.add(eg);
      eyes.push({ g: eg, lid });
    }

    // bhaunh ke baal
    for (const sx of [-1, 1]) {
      const eb = new THREE.Mesh(new THREE.SphereGeometry(0.024, 10, 8), hairM);
      eb.position.set(0.048 * sx, 0.048, 0.112);
      eb.scale.set(1.30, 0.28, 0.42);
      eb.rotation.z = -0.14 * sx;
      headG.add(eb);
    }

    // naak: teen gol tukde — pul, tip, dono nathune
    blob(skin, 0, 0.008, 0.118, 0.016, 0, 0, 1.00, 1.85, 0.95);
    blob(skin, 0, -0.020, 0.126, 0.020, 0, 0, 1.15, 0.90, 1.00);
    blob(skin, -0.018, -0.026, 0.118, 0.013, 0, 0, 1.00, 0.85, 0.90);
    blob(skin, 0.018, -0.026, 0.118, 0.013, 0, 0, 1.00, 0.85, 0.90);

    // hoth
    const mouth = new THREE.Mesh(new THREE.SphereGeometry(0.026, 12, 8), mouthM);
    mouth.position.set(0, -0.062, 0.114);
    mouth.scale.set(1.00, 0.22, 0.40);
    headG.add(mouth);
    const lipU = new THREE.Mesh(new THREE.SphereGeometry(0.027, 12, 8), lipM);
    lipU.position.set(0, -0.054, 0.115);
    lipU.scale.set(0.94, 0.28, 0.36);
    headG.add(lipU);
    const lipL = new THREE.Mesh(new THREE.SphereGeometry(0.025, 12, 8), lipM);
    lipL.position.set(0, -0.072, 0.112);
    lipL.scale.set(0.96, 0.34, 0.36);
    headG.add(lipL);
    const teeth = new THREE.Mesh(new THREE.SphereGeometry(0.021, 10, 8), teethM);
    teeth.position.set(0, -0.060, 0.117);
    teeth.scale.set(1.00, 0.20, 0.30);
    headG.add(teeth);

    // moochh
    if (mous && !sari) {
      for (const sx of [-1, 1]) {
        const mo = new THREE.Mesh(new THREE.SphereGeometry(0.019, 10, 8), hairM);
        mo.position.set(0.015 * sx, -0.043, 0.117);
        mo.scale.set(1.15, 0.36, 0.40);
        mo.rotation.z = 0.34 * sx;
        headG.add(mo);
      }
    }

    // kaan
    for (const sx of [-1, 1]) {
      const ear = new THREE.Mesh(new THREE.SphereGeometry(0.030, 10, 8), skin);
      ear.position.set(0.117 * sx, -0.004, 0.002);
      ear.scale.set(0.40, 1.05, 0.70);
      headG.add(ear);
    }

    // baal: khopdi ke ooper aur peeche, maatha khula
    const hair = new THREE.Mesh(
      new THREE.SphereGeometry(0.130, 20, 14, Math.PI * 0.5 + 0.86, Math.PI * 2 - 1.72, 0, Math.PI * 0.56),
      hairM);
    hair.position.set(0, 0.004, -0.002);
    hair.scale.set(1.00, 1.10, 1.02);
    headG.add(hair);
    const back = new THREE.Mesh(new THREE.SphereGeometry(0.110, 14, 10), hairM);
    back.position.set(0, 0.006, -0.058);
    back.scale.set(0.98, 1.02, 0.72);
    headG.add(back);
    for (const sx of [-1, 1]) {
      const sb = new THREE.Mesh(new THREE.SphereGeometry(0.030, 10, 8), hairM);
      sb.position.set(0.106 * sx, -0.006, 0.006);
      sb.scale.set(0.55, 1.55, 0.55);
      headG.add(sb);
    }
    const grey = rnd(pi * 23 + 8) > 0.74;
    if (grey && !black) hairM.color.setRGB(0.60, 0.58, 0.53);
    if (sari) {
      const bun = new THREE.Mesh(new THREE.SphereGeometry(0.068, 12, 10), hairM);
      bun.position.set(0, -0.040, -0.112);
      bun.scale.set(1, 0.9, 0.8);
      headG.add(bun);
    }

    // dadhi
    if (berd && !sari) {
      const bd = new THREE.Mesh(new THREE.SphereGeometry(0.112, 14, 10, 0, Math.PI * 2, Math.PI * 0.46, Math.PI * 0.36), hairM);
      bd.position.set(0, -0.030, 0.020);
      bd.scale.set(0.92, 1.00, 0.94);
      headG.add(bd);
    }

    // pagdi
    if (turb) {
      const padgi = new THREE.Mesh(new THREE.CylinderGeometry(0.138, 0.130, 0.080, 18), cloth);
      padgi.position.set(0, 0.086, 0);
      headG.add(padgi);
      const knot = new THREE.Mesh(new THREE.SphereGeometry(0.045, 10, 8), cloth);
      knot.position.set(0.092, 0.070, 0.080);
      knot.scale.set(0.7, 1.5, 0.6);
      knot.rotation.z = 0.42;
      headG.add(knot);
    }

    // gala
    const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.050, 0.058, 0.140, 10), skin);
    neck.position.set(0, 1.505, 0);
    root.add(neck);

    // kurta ka gala aur buttons
    const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.108, 0.128, 0.070, 14), cloth);
    collar.position.set(0, 1.452, 0.004);
    collar.scale.set(1.25, 1, 1.02);
    root.add(collar);
    const btnM = mk('#d9cfb6', 0.5, 0.05);
    parts.push(btnM);
    for (let i = 0; i < 3; i++) {
      const btn = new THREE.Mesh(new THREE.SphereGeometry(0.012, 6, 5), btnM);
      btn.position.set(0.022, 1.392 - i * 0.105, 0.118);
      root.add(btn);
    }

    // chehre ke saamne chhoti roshni — warna raat ke scene mein muh andhere mein
    // doob jaata hai aur chehra dikhta hi nahi
    const faceLight = new THREE.PointLight('#ffd9b6', 0, 4.2, 2);
    faceLight.position.set(0, 1.68, 0.92);
    root.add(faceLight);

    // paon
    for (const sx of [-1, 1]) {
      const foot = new THREE.Mesh(new THREE.BoxGeometry(0.100, 0.055, 0.205), skin);
      foot.position.set(0.112 * sx, 0.028, 0.052);
      root.add(foot);
    }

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

    // photo hi asli character hai — gol tukdon ka mannequin hata do
    for (const c of root.children.slice()) if (c !== shot.g && c !== faceLight) root.remove(c);

    root.scale.setScalar(scale * tall);
    const tick = (t) => {
      const k = Math.min(1, Math.max(0, (t - t0) / Math.max(0.001, t1 - t0)));
      const x = from[0] + (to[0] - from[0]) * k;
      const y = from[1] + (to[1] - from[1]) * k;
      const z = from[2] + (to[2] - from[2]) * k;
      const sw = Math.sin((t / SECONDS) * TURN * steps + phase);
      root.position.set(x, y + (walk ? 0.028 * Math.abs(sw) : 0.008 * wave(t, 2)), z);
      root.rotation.y = ry + (walk ? 0 : 0.045 * wave(t, 1, 0.6));
      // photo hamesha camera ki taraf — warna side se patli laki dikhti hai
      if (stage.camera) {
        const cp = stage.camera.position;
        shot.g.rotation.y = Math.atan2(cp.x - x, cp.z - z) - root.rotation.y;
      }
      const sw2 = walk ? 1 : 0.10;
      legL.rotation.x = 0.42 * sw * sw2;
      legR.rotation.x = -0.42 * sw * sw2;
      armL.rotation.x = -0.34 * sw * sw2;
      armR.rotation.x = 0.34 * sw * sw2;
      // bolte waqt muh khulta-band hota hai, sir halka hilt a hai
      if (talk) {
        const sp = Math.max(0.0, Math.sin(t * 12.5 + phase * 2.1));
        const op = 0.9 + 5.2 * sp * sp;
        mouth.scale.y = op;
        mouth.position.y = -0.062 - 0.0030 * (op - 1);
        teeth.position.y = -0.058 - 0.0014 * (op - 1);
        lipL.position.y = -0.072 - 0.0042 * (op - 1);
        headG.rotation.x = -0.035 * sp;
        headG.rotation.y = 0.055 * Math.sin(t * 1.35 + phase);
        armR.rotation.x -= 0.16 * sp;
      }
      if (blink) {
        const b = Math.sin(t * 1.55 + phase * 3.7);
        const shut = smooth(0.950, 0.998, Math.abs(b));
        for (const e of eyes) {
          e.g.scale.y = 1 - 0.80 * shut;
          e.lid.rotation.x = -0.55 - 1.05 * shut;
        }
      }
      let op = 1;
      if (win) {
        op = smooth(win[0], win[0] + 0.4, t) * (1 - smooth(win[1], win[1] + 0.4, t));
      } else if (fade) {
        op = smooth(0, 0.55, t) * (1 - smooth(SECONDS - 0.75, SECONDS - 0.05, t));
      }
      if (win || fade) {
        for (const m of parts) m.opacity = op;
        root.visible = op > 0.02;
      }
      faceLight.intensity = 1.35 * op;
    };
    chars.push(tick);
    return root;
  };

  // Tairta bhoot: sir ke neeche dhuaan-jaisa jism, lambe baal, do chamakti aankhein.
  // Aurat ka bhoot: safed sari, chehre par latke kaale baal, baalon ke beech se
  // do jalti aankhein. Pehle yeh ek panna/cone lagta tha — ab jism, kandhe, gala,
  // aur latakte haath hain.
  const ghost = ({ from, to = from, t0 = 0, t1 = SECONDS, ry = 0, scale = 1,
                   appear = 0.4, vanish = 6.9, reach = 1.15, eye = 2.6,
                   inTime = 0.95, outTime = 0.85, tint = [0.46, 0.52, 0.64] }) => {
    // Jasoosi/mystery kahani: bhoot nahi, ek aadmi — saamne khada, chehra andhere
    // mein. Isse dar kam nahi hota, sawaal badhta hai.
    if (noGhost) {
      return person({ from: [from[0], 0, from[2]], to: [to[0], 0, to[2]], ry,
                      walk: false, fade: false,
                      win: [Math.max(0.25, appear), vanish + outTime],
                      scale: scale * 0.96, body: '#22242c', lower: '#2a2c34' });
    }
    const root = new THREE.Group();
    stage.scene.add(root);

    const mats = [];
    const mkMat = (c, op, em, rough = 0.96) => {
      const m = new THREE.MeshStandardMaterial({
        color: new THREE.Color(c[0], c[1], c[2]),
        emissive: new THREE.Color(c[0] * em, c[1] * em, c[2] * em),
        roughness: rough, transparent: true, opacity: op, depthWrite: true,
      });
      mats.push({ m, base: op });
      return m;
    };
    const clothM = mkMat(tint, 0.92, 0.10);
    const paleM = mkMat([0.46, 0.47, 0.49], 0.96, 0.06);
    const hairM = mkMat([0.020, 0.022, 0.030], 0.98, 0.02);

    // sari neeche chaudi hoti hui zameen tak
    const skirt = new THREE.Mesh(new THREE.CylinderGeometry(0.205, 0.470, 1.12, 16, 1), clothM);
    skirt.position.y = 0.56;
    root.add(skirt);
    const waist = new THREE.Mesh(new THREE.CylinderGeometry(0.150, 0.205, 0.34, 14), clothM);
    waist.position.y = 1.28;
    root.add(waist);
    const chest = new THREE.Mesh(new THREE.CylinderGeometry(0.172, 0.152, 0.46, 14), clothM);
    chest.position.y = 1.66;
    root.add(chest);
    // pallu
    const pallu = new THREE.Mesh(new THREE.BoxGeometry(0.21, 1.00, 0.035), clothM);
    pallu.position.set(0.125, 1.42, 0.135);
    pallu.rotation.z = -0.09;
    root.add(pallu);
    // kandhe
    for (const sx of [-1, 1]) {
      const sh = new THREE.Mesh(new THREE.SphereGeometry(0.072, 8, 7), clothM);
      sh.position.set(0.168 * sx, 1.885, 0);
      sh.scale.set(1, 0.9, 0.95);
      root.add(sh);
    }
    // gala aur sar
    const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.044, 0.050, 0.11, 10), paleM);
    neck.position.y = 1.925;
    root.add(neck);
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.116, 16, 13), paleM);
    head.position.y = 2.030;
    head.scale.set(1, 1.12, 0.96);
    root.add(head);
    const jaw = new THREE.Mesh(new THREE.BoxGeometry(0.132, 0.070, 0.132), paleM);
    jaw.position.set(0, 1.958, 0.010);
    root.add(jaw);

    // kaale baal: khopdi par, aur chehre ke aage latakti lakeren
    const cap = new THREE.Mesh(new THREE.SphereGeometry(0.122, 16, 12, 0, Math.PI * 2, 0, Math.PI * 0.56), hairM);
    cap.position.set(0, 2.034, -0.004);
    cap.scale.set(1.03, 1.14, 1.03);
    root.add(cap);
    const strands = [];
    for (let i = 0; i < 11; i++) {
      const front = i % 2 === 0;
      const len = 0.60 + 0.16 * ((i * 7) % 5) / 4;
      const h = new THREE.Mesh(new THREE.BoxGeometry(0.048, len, 0.032), hairM);
      const x = -0.135 + 0.027 * i;
      h.position.set(x, 2.03 - len / 2 - 0.02, front ? 0.088 : -0.075);
      h.rotation.z = (front ? 0.06 : -0.05) + 0.03 * ((i % 3) - 1);
      h.rotation.x = front ? -0.05 : 0.06;
      root.add(h);
      strands.push({ h, x0: x, len });
    }

    // aankhein: baalon ke beech se jalti hui. Chotha prakar kaala saaya hai —
    // uski aankhein laal.
    const eyeRGB = ghostKind === 3 ? [eye * 0.92, eye * 0.13, eye * 0.10]
                                   : [eye, eye * 0.94, eye * 0.82];
    const eyeMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(eyeRGB[0], eyeRGB[1], eyeRGB[2]) });
    const eyes = [];
    for (const sx of [-1, 1]) {
      const e = new THREE.Mesh(new THREE.SphereGeometry(0.023, 10, 8), eyeMat);
      e.position.set(0.045 * sx, 2.045, 0.104);
      e.scale.set(1, 0.85, 0.6);
      root.add(e);
      eyes.push(e);
    }
    // khula muh
    const mouth = new THREE.Mesh(new THREE.SphereGeometry(0.030, 10, 8),
      new THREE.MeshBasicMaterial({ color: '#05060a', transparent: true, opacity: 0.9 }));
    mouth.scale.set(1.0, 1.35, 0.3);
    mouth.position.set(0, 1.975, 0.104);
    root.add(mouth);

    // ------------------------------------------------ bhoot ke chaar prakar
    if (ghostKind === 1) {
      // chhoti ladki — safed frock, lambe baal, ghutno tak
      root.scale.setScalar(0.70);
    } else if (ghostKind === 2) {
      // budha aadmi — jhuka hua, dadhi, lathi
      root.rotation.x = 0.17;
      cap.visible = false;
      const bd = new THREE.Mesh(
        new THREE.SphereGeometry(0.104, 12, 10, 0, Math.PI * 2, Math.PI * 0.40, Math.PI * 0.46), hairM);
      bd.position.set(0, 1.945, 0.055);
      bd.scale.set(0.96, 1.30, 0.90);
      root.add(bd);
      const stick = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.020, 1.55, 6), hairM);
      stick.position.set(0.33, 0.86, 0.20);
      stick.rotation.z = 0.12;
      root.add(stick);
    } else if (ghostKind === 3) {
      // lamba kaala saaya — chehra nahi, sirf do laal aankhein
      root.scale.set(0.98, 1.32, 0.98);
      clothM.color.setRGB(0.028, 0.028, 0.036);
      clothM.emissive.setRGB(0.004, 0.004, 0.006);
      paleM.color.setRGB(0.055, 0.055, 0.065);
      paleM.emissive.setRGB(0.003, 0.003, 0.004);
      hairM.color.setRGB(0.010, 0.010, 0.014);
      for (const { h } of strands) h.scale.set(1.25, 1.35, 1.2);
    }

    // haath kandhon se latakte hue
    const arms = [];
    for (const sx of [-1, 1]) {
      const g = new THREE.Group();
      g.position.set(0.192 * sx, 1.86, 0.01);
      const upper = new THREE.Mesh(new THREE.CylinderGeometry(0.046, 0.054, 0.46, 8), clothM);
      upper.position.y = -0.23;
      g.add(upper);
      const fore = new THREE.Mesh(new THREE.CylinderGeometry(0.036, 0.044, 0.44, 8), paleM);
      fore.position.y = -0.66;
      g.add(fore);
      const hand = new THREE.Mesh(new THREE.SphereGeometry(0.048, 8, 7), paleM);
      hand.position.y = -0.90;
      hand.scale.set(1, 1.25, 0.75);
      g.add(hand);
      g.rotation.z = 0.10 * sx;
      root.add(g);
      arms.push({ g, sx });
    }

    // roshni bhoot ke andar nahi, saamne-neeche
    const glowLight = new THREE.PointLight('#9db4e6', 0, 5, 2);
    glowLight.position.set(0, 1.05, 0.75);
    root.add(glowLight);

    const tick = (t) => {
      const k = Math.min(1, Math.max(0, (t - t0) / Math.max(0.001, t1 - t0)));
      const x = from[0] + (to[0] - from[0]) * k;
      const y = from[1] + (to[1] - from[1]) * k;
      const z = from[2] + (to[2] - from[2]) * k;
      const op = smooth(appear, appear + inTime, t) * (1 - smooth(vanish, vanish + outTime, t));
      root.visible = op > 0.015;
      root.position.set(x + 0.07 * wave(t, 1, 0.3), y + 0.10 * wave(t, 2), z + 0.05 * wave(t, 1, 1.9));
      root.rotation.y = ry + 0.06 * wave(t, 1, 0.9);
      root.rotation.z = 0.035 * wave(t, 1, 2.3);
      for (const { m, base } of mats) m.opacity = base * op;
      const sc = 1 + 0.03 * wave(t, 3, 0.4);
      skirt.scale.set(sc, 1 + 0.02 * wave(t, 2, 1.1), sc);
      for (const { h, len } of strands) {
        h.rotation.x += 0.0;
        h.position.y = 2.03 - len / 2 - 0.02 + 0.012 * wave(t, 2, 0.6);
      }
      for (const { g, sx } of arms) {
        g.rotation.x = -reach * 0.30 + 0.10 * wave(t, 2, sx > 0 ? 2.1 : 0.5);
        g.rotation.z = 0.10 * sx + 0.06 * wave(t, 1, sx > 0 ? 1.4 : 0.2);
      }
      glowLight.intensity = 1.9 * op;
      const flick = 0.78 + 0.30 * Math.abs(wave(t, 4, 0.6));
      eyeMat.color.setRGB(eyeRGB[0] * flick, eyeRGB[1] * flick, eyeRGB[2] * flick);
      for (const e of eyes) e.scale.setScalar(1 + 0.12 * wave(t, 4, 1.2));
      mouth.scale.y = 1.35 + 0.55 * Math.max(0, wave(t, 3, 0.4));
    };
    chars.push(tick);
    return root;
  };

  // ---- dar wale saamaan: khoon, khopdi, zanjeer, kauva, kaali parchhai
  const bloodMat = new THREE.MeshStandardMaterial({ color: '#3d0609', roughness: 0.32, metalness: 0.08 });
  const boneMat = new THREE.MeshStandardMaterial({ color: '#cdc6b2', roughness: 0.95 });
  const ironMat = new THREE.MeshStandardMaterial({ color: '#191a1e', roughness: 0.5, metalness: 0.62 });

  const blood = (x, z, r, y = 0.022) => {
    const m = new THREE.Mesh(new THREE.CircleGeometry(r, 18), bloodMat);
    m.rotation.x = -Math.PI / 2;
    m.position.set(x, y, z);
    stage.scene.add(m);
    for (let i = 0; i < 5; i++) {
      const s = new THREE.Mesh(new THREE.CircleGeometry(r * (0.10 + 0.13 * hash(i, 51)), 10), bloodMat);
      s.rotation.x = -Math.PI / 2;
      s.position.set(x + r * 1.3 * (hash(i, 52) - 0.5), y + 0.001, z + r * 1.3 * (hash(i, 53) - 0.5));
      stage.scene.add(s);
    }
    return m;
  };

  const skull = (x, y, z, s = 1) => {
    const g = new THREE.Group();
    g.position.set(x, y, z);
    g.scale.setScalar(s);
    const c = new THREE.Mesh(new THREE.SphereGeometry(0.13, 12, 10), boneMat);
    c.scale.set(1, 0.95, 1.12);
    g.add(c);
    const jaw = new THREE.Mesh(new THREE.BoxGeometry(0.17, 0.09, 0.13), boneMat);
    jaw.position.set(0, -0.13, 0.02);
    g.add(jaw);
    for (const ex of [-0.05, 0.05]) {
      const e = new THREE.Mesh(new THREE.SphereGeometry(0.036, 8, 6), black);
      e.position.set(ex, 0.015, 0.115);
      g.add(e);
    }
    stage.scene.add(g);
    return g;
  };

  const chain = (x, y, z, n = 8) => {
    const g = new THREE.Group();
    g.position.set(x, y, z);
    for (let i = 0; i < n; i++) {
      const l = new THREE.Mesh(new THREE.TorusGeometry(0.055, 0.017, 6, 10), ironMat);
      l.position.y = -i * 0.098;
      l.rotation.y = (i % 2) * Math.PI / 2;
      g.add(l);
    }
    const hook = new THREE.Mesh(new THREE.TorusGeometry(0.09, 0.02, 6, 12, Math.PI * 1.4), ironMat);
    hook.position.y = -n * 0.098 - 0.05;
    g.add(hook);
    stage.scene.add(g);
    chars.push((t) => {
      g.rotation.z = 0.055 * wave(t, 1, x * 0.7);
      g.rotation.x = 0.03 * wave(t, 2, z * 0.5);
    });
    return g;
  };

  const crow = (x, y, z, ry = 0) => {
    const g = new THREE.Group();
    g.position.set(x, y, z);
    g.rotation.y = ry;
    const body = new THREE.Mesh(new THREE.SphereGeometry(0.15, 10, 8), black);
    body.scale.set(1, 0.85, 1.5);
    g.add(body);
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.085, 8, 6), black);
    head.position.set(0, 0.12, 0.15);
    g.add(head);
    const beak = new THREE.Mesh(new THREE.ConeGeometry(0.028, 0.11, 6), black);
    beak.rotation.x = Math.PI / 2;
    beak.position.set(0, 0.11, 0.26);
    g.add(beak);
    const tailF = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.03, 0.24), black);
    tailF.position.set(0, 0.03, -0.26);
    g.add(tailF);
    stage.scene.add(g);
    chars.push((t) => {
      head.rotation.x = 0.22 * wave(t, 3, 0.4);
      g.rotation.y = ry + 0.14 * wave(t, 1, 0.8);
    });
    return g;
  };

  // Karaal jaisa monster: 2.7 m, aage jhuka, ghutnon tak lambe haath, laal aankhein,
  // kholta muh aur daant. Reference films mein yehi cheez sabse zyada daraati hai —
  // sirf bhoot kaafi nahi hota.
  const karaal = ({ from, to = from, ry = 0, scale = 1, walk = true,
                    win = [0.8, 6.6], steps = 1, lean = 0.34 }) => {
    // Jasoosi kahani mein raakshas nahi — ek lamba aadmi jo kaali poshak pehne
    // door khada hai. Isse pata nahi chalta ki wo kya hai, aur wahi darr hai.
    if (noGhost) {
      return person({ from: [from[0], from[1] || 0, from[2]], to: [to[0], to[1] || 0, to[2]],
                      ry, walk, steps, fade: false, win,
                      scale: scale * 1.02, body: '#1e2026', lower: '#22242a',
                      photo: 'man', photoTint: '#6d7385' });
    }
    const root = new THREE.Group();
    root.position.set(from[0], from[1], from[2]);
    root.rotation.y = ry;
    root.scale.setScalar(scale);
    stage.scene.add(root);

    // Bhoot ka chehra bhi asli photo — pehle pasliyaan aur red googly aankhon wala
    // cartoon tha jo darr ke bajaay hansi laata tha.
    const ghostFace = ghostKind === 1 ? 'girl' : (ghostKind === 2 ? 'old' : 'ghost');
    const photo = photoPerson(root, ghostFace, {
      black: ghostKind === 3,
      tint: ghostKind === 3 ? '#0b0d13' : '#c9d7dd',
      opacity: 0.88,
      strength: ghostKind === 3 ? 0 : 0.34,
      shadow: false,   // bhoot ki parchhai nahi hoti
    });
    const mats = [photo.m];

    const rim = new THREE.PointLight('#93a6c8', 2.4, 6.5, 1.9);
    rim.position.set(0, 2.0, -0.85);
    root.add(rim);

    chars.push((t) => {
      const k = Math.min(1, Math.max(0, (t - win[0]) / Math.max(0.001, win[1] - win[0])));
      const op = smooth(win[0], win[0] + 0.45, t) * (1 - smooth(win[1], win[1] + 0.45, t));
      root.visible = op > 0.02;
      rim.intensity = 2.4 * op;
      root.position.set(
        from[0] + (to[0] - from[0]) * k,
        from[1] + (to[1] - from[1]) * k,
        from[2] + (to[2] - from[2]) * k);
      const sw = Math.sin((t / SECONDS) * TURN * steps);
      root.position.y += walk ? 0.05 * Math.abs(sw) : 0.03 * wave(t, 2);
      // chehra camera ki taraf
      if (stage.camera) {
        const cp2 = stage.camera.position;
        photo.g.rotation.y = Math.atan2(cp2.x - root.position.x, cp2.z - root.position.z) - root.rotation.y;
      }
      photo.g.rotation.z = 0.022 * wave(t, 1, 0.4);
      // bhoot kabhi poori, kabhi aadhi — yahi darr paida karta hai
      const flick = 0.62 + 0.38 * Math.abs(wave(t, 6, 0.9));
      for (const m of mats) m.opacity = 0.88 * op * flick;
      // halka aage jhukna, jaise hawa mein tair raha ho
      photo.g.rotation.x = 0.05 * wave(t, 2, 1.1);
      photo.g.position.y = 0.05 * wave(t, 2, 0.2);
    });
    return root;
  };

  // Asli 3D character jab load ho jaye to wahi use karo; warna photo fallback
  const person = (opts) => (AV.ready ? person3d(opts) : personPhoto(opts));

  // kaali parchhai: roshni nahi pakadti, bajaay iske khud ek ched jaisi lagti hai
  const shade = (opts) => person({ ...opts, black: true, walk: !!opts.walk });

  function put2(x, y, z) {
    const c = new THREE.Mesh(new THREE.CylinderGeometry(0.30, 0.36, 4.4, 12), stone);
    c.position.set(x, y, z);
    stage.scene.add(c);
    box(0.9, 0.26, 0.9, stone, x, y + 2.3, z);
  }

  // ---------------------------------------------------------------- din ki roshni
  // Sooraj ki seedhi roshni + asli parchhai. Bina parchhai din ka scene flat lagta hai.
  const sunLight = (dir = [0.55, 0.70, 0.40], color = '#fff1d6', intensity = 3.0) => {
    // aasman se thandi aur zameen se garam roshni — warna parchhai mein chehra kaala
    // ho jaata hai
    const fill = new THREE.HemisphereLight('#c2d8ff', '#d3a878', 0.75);
    stage.scene.add(fill);
    const d = new THREE.DirectionalLight(color, intensity);
    d.position.set(dir[0] * 44, dir[1] * 44, dir[2] * 44);
    stage.scene.add(d);
    stage.scene.add(d.target);
    d.castShadow = true;
    d.shadow.mapSize.set(2048, 2048);
    d.shadow.bias = -0.0012;
    d.shadow.normalBias = 0.035;
    const c = d.shadow.camera;
    c.left = -24; c.right = 24; c.top = 24; c.bottom = -24; c.near = 1; c.far = 130;
    c.updateProjectionMatrix();
    return d;
  };
  const shadowsOn = () => {
    stage.scene.traverse((o) => {
      if (!o.isMesh) return;
      const m = o.material;
      if (m && m.transparent && m.opacity < 0.99) return;
      o.castShadow = true;
      o.receiveShadow = true;
    });
  };

  // charpai: chaar pair, beene hue paaye, aur letne ki jagah
  const charpai = (x, z, ry = 0, s = 1) => {
    const g = new THREE.Group();
    g.position.set(x, 0, z);
    g.rotation.y = ry;
    g.scale.setScalar(s);
    const wood = new THREE.MeshStandardMaterial({ color: '#6b4a26', roughness: 0.88 });
    const rope = new THREE.MeshStandardMaterial({ color: '#c9b183', roughness: 0.95 });
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
      const lg = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.44, 0.09), wood);
      lg.position.set(0.85 * sx, 0.22, 0.42 * sz);
      g.add(lg);
    }
    const bed = new THREE.Mesh(new THREE.BoxGeometry(1.9, 0.09, 1.0), rope);
    bed.position.y = 0.47;
    g.add(bed);
    for (const sz of [-1, 1]) {
      const rail = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.10, 0.10), wood);
      rail.position.set(0, 0.53, 0.48 * sz);
      g.add(rail);
    }
    stage.scene.add(g);
    return g;
  };

  // ped: tana + teen guchhe patte
  const tree = (x, z, s = 1, leafCol = '#4f8030') => {
    // asli ped: lamba tana, chaar daaliyan, teen-teghe patton ke guchhe
    const g = new THREE.Group();
    g.position.set(x, 0, z);
    g.scale.setScalar(s);
    const barkM = new THREE.MeshStandardMaterial({ color: '#5b4530', roughness: 1 });
    const leaf = new THREE.MeshStandardMaterial({
      color: leafCol, roughness: 0.9,
      emissive: new THREE.Color(0.035, 0.048, 0.026),
    });
    const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.44, 6.2, 10), barkM);
    trunk.position.y = 3.1;
    g.add(trunk);
    for (let i = 0; i < 4; i++) {
      const a = i * 1.57 + 0.6;
      const br = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.15, 2.4, 7), barkM);
      br.position.set(Math.cos(a) * 0.85, 4.7 + 0.30 * i, Math.sin(a) * 0.85);
      br.rotation.set(Math.sin(a) * 0.62, 0, -Math.cos(a) * 0.62);
      g.add(br);
    }
    for (const [px, py, pz, r] of [[0, 6.5, 0, 1.85], [1.35, 5.95, 0.5, 1.45],
                                   [-1.15, 6.05, -0.6, 1.40], [0.30, 7.25, -0.40, 1.25]]) {
      const c = new THREE.Mesh(new THREE.SphereGeometry(r, 12, 9), leaf);
      c.position.set(px, py, pz);
      c.scale.set(1, 0.76, 1);
      g.add(c);
    }
    stage.scene.add(g);
    return g;
  };

  // ---------------------------------------------------------------- looks
  const chars = [];
  const people = [];   // har aadmi ka root — camera chehre par le jaane ke liye
  let _shadows = false;
  let camera, at = () => {}, look_set = { exposure: 1.30, contrast: 1.24, grain: 0.015, corner: 0.28 };

  if (look === 'gate') {
    plane(620, 620, ground, 0, 0, 0);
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
    plane(620, 620, ground, 0, 0, 0);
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
    box(1.7, 0.09, 2.5, stoneDark, -1.5, 0.52, -1.6);
    box(1.78, 0.10, 0.12, stoneDark, -1.5, 0.52, -2.82);
    box(1.78, 0.10, 0.12, stoneDark, -1.5, 0.52, -0.38);
    for (const dz of [-0.9, -0.3, 0.3, 0.9]) box(1.7, 0.035, 0.07, bark, -1.5, 0.575, -1.6 + dz);
    for (const [dx, dz] of [[-0.72, -1.05], [0.72, -1.05], [-0.72, 1.05], [0.72, 1.05]]) {
      box(0.14, 0.50, 0.14, stoneDark, -1.5 + dx, 0.25, -1.6 + dz);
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
    plane(620, 620, ground, 0, 0, 0);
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
    plane(620, 620, ground, 0, 0, 0);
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
    plane(620, 620, mud, 0, 0, 0);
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
  } else if (look === 'door') {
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
  } else if (look === 'mandir') {
    plane(160, 160, mud, 0, 0, 0);
    // chabootra aur seedhiyan
    box(12, 0.9, 12, stone, 0, 0.45, -10.5);
    for (let i = 0; i < 6; i++) box(6.4, 0.3, 0.72, stone, 0, 0.15 + i * 0.3, -3.4 - i * 0.72);
    for (const [px, pz] of [[-3.7, -6.4], [3.7, -6.4], [-3.7, -14.2], [3.7, -14.2]]) {
      const c = new THREE.Mesh(new THREE.CylinderGeometry(0.33, 0.40, 4.5, 12), stone);
      c.position.set(px, 3.15, pz);
      stage.scene.add(c);
      box(1.0, 0.3, 1.0, stone, px, 5.5, pz);
      box(1.0, 0.3, 1.0, stone, px, 1.05, pz);
    }
    box(9.0, 0.55, 9.0, stone, 0, 5.6, -10.3);
    for (let i = 0; i < 7; i++) box(8.2 - i * 1.05, 0.9, 8.2 - i * 1.05, stone, 0, 6.25 + i * 0.92, -10.3);
    const kalash = new THREE.Mesh(new THREE.SphereGeometry(0.42, 12, 10), stone);
    kalash.position.set(0, 12.7, -10.3);
    stage.scene.add(kalash);
    // garbhagrih, andar se roshan
    box(3.2, 4.0, 0.7, black, 0, 2.9, -14.4);
    plane(2.7, 3.4, glow(1.0, 0.48, 0.13), 0, 2.75, -14.34, 0, 0);
    box(1.0, 1.2, 0.7, stoneDark, 0, 1.5, -13.7);
    box(0.62, 0.85, 0.4, stone, 0, 2.5, -13.7);
    const idolHead = new THREE.Mesh(new THREE.SphereGeometry(0.24, 12, 10), stone);
    idolHead.position.set(0, 3.15, -13.7);
    stage.scene.add(idolHead);
    const idolEyes = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.6, 1.5, 0.45) });
    for (const ex of [-0.09, 0.09]) {
      const e = new THREE.Mesh(new THREE.SphereGeometry(0.028, 8, 6), idolEyes);
      e.position.set(ex, 3.16, -13.52);
      stage.scene.add(e);
    }
    // mandir ki ghantiyan
    const bells = [];
    for (const bx of [-2.1, 2.1]) {
      const g = new THREE.Group();
      g.position.set(bx, 5.25, -6.4);
      const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.9, 6), stoneDark);
      rod.position.y = -0.45;
      g.add(rod);
      const bell = new THREE.Mesh(new THREE.ConeGeometry(0.26, 0.44, 12, 1, true), stone);
      bell.position.y = -1.1;
      g.add(bell);
      stage.scene.add(g);
      bells.push(g);
    }
    // diye
    const diyaMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.4, 1.2, 0.35) });
    for (let i = 0; i < 7; i++) {
      const d = new THREE.Mesh(new THREE.SphereGeometry(0.07, 8, 6), diyaMat);
      d.position.set(-2.7 + i * 0.9, 0.34 + (i % 2) * 0.9, -3.9 - (i % 2) * 1.4);
      stage.scene.add(d);
    }
    const warm = new THREE.PointLight('#ff9a3c', 26, 16, 1.6);
    warm.position.set(0, 1.7, -12.6);
    stage.scene.add(warm);
    const front = lamp(2.7, 1.5, -1.0, 18, 12);
    moonLight();
    const dust = motes(60, 14, 6, 4, -12, '#8b7a5c', 2);
    at = (t) => {
      driftMotes(dust, t, 6);
      bells[0].rotation.z = 0.15 * wave(t, 2, 0.3);
      bells[1].rotation.z = 0.15 * wave(t, 2, 1.7);
      front.light.intensity = 17 * (0.9 + 0.1 * wave(t, 9, 0.2));
      const fl = 0.68 + 0.32 * Math.abs(wave(t, 7, 0.1));
      diyaMat.color.setRGB(2.4 * fl, 1.2 * fl, 0.35 * fl);
      warm.intensity = 22 + 7 * fl;
      idolEyes.color.setRGB(2.6 * fl, 1.5 * fl, 0.45 * fl);
    };
    camera = (t) => {
      const k = t / SECONDS, e = k * k * (3 - 2 * k);
      return { eye: V(7.6 - 3.6 * e, 2.55 - 0.15 * e, 11.5 - 3.4 * e), look: V(0.3, 4.6 + 0.2 * e, -10.5), fov: 54, blur: 0.012 };
    };
    look_set = { exposure: 1.32, contrast: 1.28, grain: 0.016, corner: 0.30 };
  } else if (look === 'kabristan') {
    plane(620, 620, stage.weather(new THREE.MeshStandardMaterial({ color: '#2a2119', roughness: 0.97, metalness: 0 }), { mix: 0.3, glsl: grain(0.24, 2.4) }), 0, 0, 0);
    for (let i = 0; i < 18; i++) {
      const x = -13 + 26 * hash(i, 31);
      const z = -3 - 30 * hash(i, 32);
      const w = 0.72 + 0.4 * hash(i, 33);
      const h = 0.85 + 0.55 * hash(i, 34);
      box(w, h, 0.15, stone, x, h / 2, z, hash(i, 36) * 0.6, 0.08 * (hash(i, 35) - 0.5));
      const cap = new THREE.Mesh(new THREE.CylinderGeometry(w / 2, w / 2, 0.16, 12), stone);
      cap.rotation.z = Math.PI / 2;
      cap.rotation.y = hash(i, 36) * 0.6;
      cap.position.set(x, h, z);
      stage.scene.add(cap);
      const mound = new THREE.Mesh(new THREE.SphereGeometry(0.5 + 0.2 * hash(i, 37), 10, 6), ground);
      mound.scale.set(1.5, 0.3, 1);
      mound.position.set(x, 0.02, z + 0.78);
      stage.scene.add(mound);
    }
    banyan(-11.5, -12);
    banyan(12.5, -7);
    // abhi hari qabar
    box(0.95, 0.85, 0.17, stoneDark, 3.2, 0.42, -6.0, 0.22, 0.06);
    const fresh = new THREE.Mesh(new THREE.SphereGeometry(0.85, 12, 8), mud);
    fresh.scale.set(1.15, 0.24, 2.0);
    fresh.position.set(3.2, 0.02, -4.1);
    stage.scene.add(fresh);
    skull(4.5, 0.12, -7.5, 1.0);
    crow(3.2, 0.94, -6.0, 0.4);
    rubble(30, 10, 4, 17);
    moonLight();
    const L = lamp(-4.4, 1.1, -2.0, 10, 10, '#ffa457');
    const dust = motes(50, 20, 5, 6, -20, '#7c7460', 1);
    at = (t) => {
      driftMotes(dust, t, 5);
      L.light.intensity = 9 * (0.78 + 0.22 * wave(t, 8, 0.3));
    };
    camera = (t) => {
      const k = t / SECONDS, e = k * k * (3 - 2 * k);
      return { eye: V(-6.5 + 7.0 * e, 1.35 + 0.35 * e, 6.2 - 1.4 * e), look: V(-0.5 + 2.0 * e, 1.45, -9.0), fov: 54, blur: 0.014 };
    };
    look_set = { exposure: 1.28, contrast: 1.30, grain: 0.02, corner: 0.34 };
  } else if (look === 'kuaan') {
    plane(620, 620, mud, 0, 0, 0);
    const rim = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 1.63, 1.15, 30, 1, true), stone);
    rim.position.set(0, 0.57, -2.0);
    stage.scene.add(rim);
    const rimTop = new THREE.Mesh(new THREE.TorusGeometry(1.52, 0.14, 8, 30), stone);
    rimTop.rotation.x = Math.PI / 2;
    rimTop.position.set(0, 1.16, -2.0);
    stage.scene.add(rimTop);
    plane(2.8, 2.8, black, 0, 0.075, -2.0);
    for (const px of [-1.66, 1.66]) {
      const p = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.17, 3.3, 10), stoneDark);
      p.position.set(px, 1.65, -2.0);
      stage.scene.add(p);
    }
    box(3.9, 0.22, 0.32, stoneDark, 0, 3.3, -2.0);
    const pulley = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.16, 14), bark);
    pulley.rotation.z = Math.PI / 2;
    pulley.position.set(0, 3.1, -2.0);
    stage.scene.add(pulley);
    const rope = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 2.3, 5), stoneDark);
    rope.position.set(0, 1.85, -2.0);
    stage.scene.add(rope);
    const bucket = new THREE.Mesh(new THREE.CylinderGeometry(0.20, 0.16, 0.30, 12), stoneDark);
    bucket.position.set(0, 0.60, -2.0);
    stage.scene.add(bucket);
    box(7.5, 2.1, 0.6, stoneDark, -5.2, 1.05, -6.6, 0.14);
    rubble(30, 8, 3, 23);
    blood(-1.75, 0.7, 0.45);
    skull(-1.35, 0.12, -0.85, 0.82);
    moonLight();
    const L = lamp(-2.9, 1.9, 3.4, 32, 18);
    const dust = motes(55, 12, 5, 5, -10, '#8a7b61', 2);
    at = (t) => {
      driftMotes(dust, t, 5);
      bucket.position.y = 0.60 + 0.06 * wave(t, 2, 0.2);
      bucket.rotation.z = 0.09 * wave(t, 2, 1.1);
      pulley.rotation.x = 0.5 * wave(t, 1, 0);
      L.light.intensity = 23 * (0.9 + 0.1 * wave(t, 7, 0.4));
    };
    camera = (t) => {
      const k = t / SECONDS;
      const a = 0.85 + 1.05 * k;
      return { eye: V(5.6 * Math.cos(a), 2.15 - 0.35 * k, -2.0 + 5.6 * Math.sin(a)), look: V(0, 1.3, -2.0), fov: 54, blur: 0.013 };
    };
    look_set = { exposure: 1.48, contrast: 1.26, grain: 0.018, corner: 0.30 };
  } else if (look === 'bazaar') {
    plane(120, 170, stage.weather(new THREE.MeshStandardMaterial({ color: '#2b2620', roughness: 0.8 }), { mix: 0.35 }), 0, 0, 0);
    for (let i = 0; i < 7; i++) {
      const z = 2 - i * 4.6;
      const h = 3.4 + 1.7 * hash(i, 41);
      for (const side of [-1, 1]) {
        box(4.2, h, 4.4, stone, side * 8.2, h / 2, z);
        box(3.2, 0.26, 3.8, stoneDark, side * 8.2, h + 0.13, z);
        box(0.14, 1.9, 3.2, stage.weather(new THREE.MeshStandardMaterial({ color: '#3a3630', roughness: 0.8, metalness: 0.25 })), side * 6.05, 1.05, z);
        if (i % 2 === 0) {
          box(0.18, 1.2, 1.1, black, side * 6.0, 2.9, z);
          plane(0.95, 1.05, glow(0.9, 0.55, 0.22), side * 6.09, 2.9, z, 0, side * Math.PI / 2);
        }
      }
    }
    const bulbs = [];
    for (let i = 0; i < 4; i++) {
      const z = -1 - i * 6.2;
      const wire = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 12.4, 4), stoneDark);
      wire.rotation.z = Math.PI / 2;
      wire.position.set(0, 4.7, z);
      stage.scene.add(wire);
      const b = new THREE.Mesh(new THREE.SphereGeometry(0.11, 10, 8), glow(2.2, 1.5, 0.6));
      b.position.set(i % 2 ? 0.5 : -0.5, 4.35, z);
      stage.scene.add(b);
      const pl = new THREE.PointLight('#ffb45e', 15, 11, 1.7);
      pl.position.copy(b.position);
      stage.scene.add(pl);
      bulbs.push(pl);
    }
    box(1.7, 0.1, 0.95, bark, -3.6, 0.75, -6.5);
    for (const [dx, dz] of [[-0.66, -0.34], [0.66, -0.34], [-0.66, 0.34], [0.66, 0.34]]) {
      box(0.08, 0.75, 0.08, bark, -3.6 + dx, 0.37, -6.5 + dz);
    }
    for (let i = 0; i < 4; i++) box(0.6, 0.55, 0.6, bark, 4.4, 0.28 + (i % 2) * 0.55, -8.5 - i * 0.7);
    rubble(24, 8, 2, 13);
    const dust = motes(60, 14, 6, 6, -26, '#8f8069', 2);
    at = (t) => {
      driftMotes(dust, t, 6);
      for (let i = 0; i < bulbs.length; i++) {
        bulbs[i].intensity = 13 * (0.82 + 0.18 * Math.abs(wave(t, 7 + i, i * 1.3)));
      }
    };
    camera = (t) => {
      const k = t / SECONDS, e = k * k * (3 - 2 * k);
      return { eye: V(0.5 - 0.3 * e, 1.68 - 0.06 * e, 9.0 - 7.4 * e), look: V(0.0, 2.35, -20), fov: 48, blur: 0.013 };
    };
  } else if (look === 'kothri') {
    const RX = 4.0, RZ = 5.0, HH = 3.4;
    const brick = stage.weather(new THREE.MeshStandardMaterial({ color: '#3a2b22', roughness: 0.98, side: THREE.DoubleSide }), { mix: 0.4 });
    plane(2 * RX, 2 * RZ, mud, 0, 0.02, 0);
    box(2 * RX, HH, 0.3, brick, 0, HH / 2, -RZ);
    box(2 * RX, HH, 0.3, brick, 0, HH / 2, RZ);
    box(0.3, HH, 2 * RZ, brick, -RX, HH / 2, 0);
    box(0.3, HH, 2 * RZ, brick, RX, HH / 2, 0);
    box(2 * RX, 0.3, 2 * RZ, brick, 0, HH, 0);
    box(1.5, 2.4, 0.4, black, -1.4, 1.2, RZ - 0.16);
    for (const [px, pz, r] of [[2.6, -3.2, 0.42], [1.5, -3.6, 0.34], [2.9, -2.0, 0.30]]) {
      const p = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.7, r, r * 2.1, 12), bark);
      p.position.set(px, r * 1.05, pz);
      stage.scene.add(p);
    }
    box(1.6, 0.9, 0.9, stage.weather(new THREE.MeshStandardMaterial({ color: '#2a1d15', roughness: 0.95 })), -2.2, 0.45, -3.6);
    box(1.66, 0.1, 0.96, stoneDark, -2.2, 0.93, -3.6);
    chain(0.4, HH - 0.1, -2.2, 9);
    chain(0.95, HH - 0.1, -2.5, 7);
    blood(0.2, 1.5, 0.75);
    blood(-0.7, 0.8, 0.30);
    skull(1.5, 0.1, 2.1, 1.0);
    // deewar par khoon ke haath ke nishaan
    for (let i = 0; i < 6; i++) {
      const st = new THREE.Mesh(new THREE.CircleGeometry(0.085, 8), bloodMat);
      st.position.set(-RX + 0.17, 1.1 + 0.26 * (i % 3), 2.7 - i * 0.36);
      st.rotation.y = Math.PI / 2;
      stage.scene.add(st);
    }
    const L = lamp(0.3, 2.5, 1.2, 23, 12, '#ff9b52');
    const dust = motes(45, 7, 3.0, 4, -4, '#8d7d62', 2);
    at = (t) => {
      driftMotes(dust, t, 3.0);
      L.light.intensity = 22 * (0.82 + 0.18 * Math.abs(wave(t, 11, 0.4)));
      L.ball.position.y = L.base.y + 0.04 * wave(t, 5, 0.2);
      L.light.position.copy(L.ball.position);
    };
    camera = (t) => {
      const k = t / SECONDS, e = k * k * (3 - 2 * k);
      return { eye: V(2.2 - 1.0 * e, 1.52 - 0.12 * e, 4.3 - 1.7 * e), look: V(-0.4, 1.3, -3.0), fov: 56, blur: 0.015 };
    };
    look_set = { exposure: 1.5, contrast: 1.22, grain: 0.022, corner: 0.34 };
  } else if (look === 'gaon') {
    // din ka gaon: gali, mitti ke ghar, chappar, charpai, ped — aur do aadmi baat karte hue
    const dirt = new THREE.MeshStandardMaterial({ color: '#a58356', roughness: 0.97 });
    const laneM = new THREE.MeshStandardMaterial({ color: '#c0a173', roughness: 0.96 });
    const wallM = stage.weather(new THREE.MeshStandardMaterial({ color: '#c39a67', roughness: 0.93 }),
      { mix: 0.22, bump: 0.25, size: 1.6, glsl: grain(0.30, 5.0) });
    const wallD = stage.weather(new THREE.MeshStandardMaterial({ color: '#9c7647', roughness: 0.95 }),
      { mix: 0.22, bump: 0.25, size: 1.6, glsl: grain(0.28, 5.0) });
    const thatchM = new THREE.MeshStandardMaterial({ color: '#8d6b34', roughness: 1 });
    const woodM = new THREE.MeshStandardMaterial({ color: '#4a3320', roughness: 0.9 });
    const clothM = new THREE.MeshStandardMaterial({ color: '#b8442f', roughness: 0.95 });

    plane(620, 620, dirt, 0, 0, 0);
    plane(5.0, 110, laneM, 0, 0.02, -22);

    // dono or ke ghar
    for (const [sx, z, w, h, dp] of [[-1, -5.5, 7.0, 3.0, 6.0], [-1, -15.5, 6.2, 2.75, 5.6],
                                     [1, -8.0, 6.6, 3.1, 6.2], [1, -18.5, 5.6, 2.6, 5.4]]) {
      const x = sx * 6.6;
      box(w, h, dp, wallM, x, h / 2, z);
      box(w + 1.1, 0.36, dp + 1.2, thatchM, x, h + 0.14, z);
      box(w + 0.5, 0.30, dp + 0.5, wallD, x, 0.15, z);
      box(1.18, 2.10, 0.18, woodM, x + sx * 1.9, 1.05, z + dp / 2 + 0.04);
      box(0.62, 0.56, 0.16, woodM, x - sx * 1.5, 1.78, z + dp / 2 + 0.04);
      box(0.70, 0.10, 0.22, wallD, x - sx * 1.5, 1.44, z + dp / 2 + 0.06);
    }

    // chabootra aur charpai
    box(3.4, 0.34, 2.6, wallD, -4.6, 0.17, -1.6);
    charpai(-4.6, -1.6, 0.14, 1.0);
    charpai(4.4, -3.2, -0.2, 0.96);

    // neem ka ped
    tree(4.9, 2.4, 1.15);
    tree(-8.4, -20.0, 1.3);

    // hand pump
    box(0.14, 1.30, 0.14, new THREE.MeshStandardMaterial({ color: '#3c4046', roughness: 0.5, metalness: 0.7 }), -2.9, 0.65, 2.2);
    box(0.60, 0.10, 0.12, new THREE.MeshStandardMaterial({ color: '#3c4046', roughness: 0.5, metalness: 0.7 }), -2.62, 1.28, 2.2);
    box(0.42, 0.34, 0.42, wallD, -2.9, 1.44, 2.2);
    // matke
    for (const [px, pz, ps] of [[-3.5, 1.4, 0.30], [-3.05, 1.15, 0.26], [-3.75, 1.05, 0.23]]) {
      const pot = new THREE.Mesh(new THREE.SphereGeometry(ps, 12, 10), clothM);
      pot.position.set(px, ps * 0.86, pz);
      pot.scale.set(1, 1.12, 1);
      stage.scene.add(pot);
    }

    // dhoop mein udti dhool
    const dust = motes(90, 18, 6, 6, -16, '#f0d8ae', 2);
    const sun = sunLight([0.62, 0.66, 0.42], '#ffeecb', 1.95);
    let sh = false;
    look_set = { exposure: 0.76, contrast: 1.12, grain: 0.008, corner: 0.18, bloom: [0.22, 0.68, 0.96] };

    at = (t) => {
      if (!sh) { sh = true; shadowsOn(); }
      driftMotes(dust, t, 6);
      sun.intensity = 1.95 + 0.04 * wave(t, 3);
    };

    const f = frameSel;
    camera = (t) => {
      const k = t / SECONDS, e = k * k * (3 - 2 * k);
      if (f === 2) {
        // chehre ka close-up
        return { eye: V(0.36 + 0.10 * e, 1.615, 1.16 + 0.12 * e), look: V(-1.42, 1.585, 1.05), fov: 38, blur: 0.005 };
      }
      if (f === 1) {
        // do aadmi, kamar se upar
        return { eye: V(1.30 - 0.30 * e, 1.68, 4.6 - 0.9 * e), look: V(-0.45, 1.60, 0.85), fov: 40, blur: 0.006 };
      }
      return { eye: V(2.30 - 0.55 * e, 1.80, 9.0 - 3.2 * e), look: V(-0.20, 1.55, -1.20), fov: 45, blur: 0.010 };
    };

  } else if (look === 'khet') {
    // gehu ka khet, subah ki dhoop, beech se guzarta raasta, aur door haveli
    const soil = new THREE.MeshStandardMaterial({ color: '#8a6640', roughness: 0.98 });
    const pathM = new THREE.MeshStandardMaterial({ color: '#bda072', roughness: 0.96 });
    const wheatM = new THREE.MeshStandardMaterial({ color: '#8a9c3c', roughness: 0.95 });
    const cornM = new THREE.MeshStandardMaterial({ color: '#cdae55', roughness: 0.92 });
    const woodM = new THREE.MeshStandardMaterial({ color: '#4a3320', roughness: 0.9 });
    const ragM = new THREE.MeshStandardMaterial({ color: '#b8b0a0', roughness: 0.96 });
    const farM = new THREE.MeshStandardMaterial({ color: '#7a6242', roughness: 0.95 });

    plane(620, 620, soil, 0, 0, 0);
    plane(3.4, 120, pathM, 0, 0.02, -24);

    for (let i = 0; i < 26; i++) {
      const z = 3 - i * 2.6;
      for (const sx of [-1, 1]) {
        const h = 0.78 + 0.18 * Math.sin(i * 2.3 + sx * 1.7);
        const w = 10.2 + 0.9 * Math.cos(i * 1.7);
        const x = sx * (8.6 + 0.22 * Math.sin(i * 0.9));
        box(w, h, 1.10, wheatM, x, h / 2, z);
        box(w, 0.26, 0.90, cornM, x, h + 0.10, z);
      }
    }
    // raaste ke kinare khade gehu ke jhund
    for (let i = 0; i < 22; i++) {
      const z = 2.4 - i * 3.0;
      for (const sx of [-1, 1]) {
        const h = 0.95 + 0.25 * Math.sin(i * 3.1);
        box(0.16, h, 0.16, cornM, sx * (2.05 + 0.10 * Math.sin(i * 2)), h / 2, z);
      }
    }
    // baad mein sookha khet, door
    box(60, 0.5, 26, new THREE.MeshStandardMaterial({ color: '#8f7a48', roughness: 0.97 }), 0, 0.25, -46);

    // door haveli ki parchhai
    box(16, 7.5, 10, farM, -13, 3.75, -44);
    box(9, 9.5, 8, farM, 11, 4.75, -52);
    box(4, 12, 4, farM, -16, 6, -40);

    // scarecrow — khet ka rakhwala
    const sg = new THREE.Group();
    sg.position.set(-4.3, 0, -8.6);
    sg.rotation.y = 0.35;
    const post = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.08, 2.5, 8), woodM);
    post.position.y = 1.25;
    sg.add(post);
    const arm = new THREE.Mesh(new THREE.BoxGeometry(1.9, 0.09, 0.09), woodM);
    arm.position.y = 1.92;
    sg.add(arm);
    const shirt = new THREE.Mesh(new THREE.BoxGeometry(0.58, 0.80, 0.30), ragM);
    shirt.position.y = 1.62;
    sg.add(shirt);
    const headSc = new THREE.Mesh(new THREE.SphereGeometry(0.22, 12, 10), ragM);
    headSc.position.y = 2.22;
    sg.add(headSc);
    const hat = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.05, 14), cornM);
    hat.position.y = 2.36;
    sg.add(hat);
    stage.scene.add(sg);

    crow(-4.6, 2.52, -8.5, 0.4);
    crow(-3.9, 1.98, -8.2, 2.1);

    const dust = motes(80, 20, 7, 6, -22, '#f3dcaa', 2);
    const sun = sunLight([0.68, 0.58, 0.44], '#fff0c9', 2.05);
    let sh = false;
    look_set = { exposure: 0.78, contrast: 1.11, grain: 0.007, corner: 0.17, bloom: [0.24, 0.70, 0.95] };

    at = (t) => {
      if (!sh) { sh = true; shadowsOn(); }
      driftMotes(dust, t, 7);
      sg.rotation.z = 0.02 * wave(t, 2, 0.4);
    };

    const f = frameSel;
    camera = (t) => {
      const k = t / SECONDS, e = k * k * (3 - 2 * k);
      if (f === 2) {
        return { eye: V(-1.30 + 0.18 * e, 1.64, 3.55 - 0.45 * e), look: V(-0.30, 1.58, 0.85), fov: 38, blur: 0.005 };
      }
      if (f === 1) {
        return { eye: V(1.90 - 0.35 * e, 1.72, 4.55 - 1.0 * e), look: V(-0.10, 1.55, -1.6), fov: 40, blur: 0.007 };
      }
      return { eye: V(1.10 - 0.25 * e, 2.05, 12.5 - 4.0 * e), look: V(-0.10, 2.35, -18.0), fov: 46, blur: 0.012 };
    };

  } else if (look === 'angana') {
    // haveli ka aangan, din: baramda, khambhe, chhappar, charpai, chakki
    const floorM = new THREE.MeshStandardMaterial({ color: '#b08a5c', roughness: 0.95 });
    const wallM = stage.weather(new THREE.MeshStandardMaterial({ color: '#cbae86', roughness: 0.92 }),
      { mix: 0.22, bump: 0.25, size: 1.6, glsl: grain(0.28, 5.0) });
    const woodM = new THREE.MeshStandardMaterial({ color: '#5b3f24', roughness: 0.88 });
    const thatchM = new THREE.MeshStandardMaterial({ color: '#8a6a3a', roughness: 1 });
    const stoneM = new THREE.MeshStandardMaterial({ color: '#8e8778', roughness: 0.96 });

    plane(620, 620, floorM, 0, 0, 0);

    // teen taraf deewar — aangan band
    box(26, 6.2, 0.7, wallM, 0, 3.1, -13.0);
    box(0.7, 6.2, 26, wallM, -12.8, 3.1, 0);
    box(0.7, 6.2, 26, wallM, 12.8, 3.1, 0);

    // baramda
    box(20, 0.45, 4.2, stoneM, 0, 0.22, -10.6);
    for (let i = -2; i <= 2; i++) {
      box(0.46, 3.9, 0.46, woodM, i * 3.6, 2.15, -8.7);
    }
    box(20, 0.38, 4.8, thatchM, 0, 4.15, -10.4);
    for (let i = -4; i <= 4; i++) {
      box(0.17, 0.17, 5.4, woodM, i * 2.2, 3.90, -10.4);
    }
    // baramde ke peeche andhera kamra
    box(1.9, 2.7, 0.3, new THREE.MeshStandardMaterial({ color: '#211a14', roughness: 1 }), 1.2, 1.35, -12.55);

    // charpai, matke, bori, chakki
    charpai(-3.6, -6.9, 0.06, 1.0);
    charpai(3.5, -7.1, -0.10, 1.0);
    for (const [px, pz, ps] of [[6.2, -5.4, 0.34], [6.8, -6.0, 0.28], [5.7, -6.1, 0.25]]) {
      const pot = new THREE.Mesh(new THREE.SphereGeometry(ps, 12, 10),
        new THREE.MeshStandardMaterial({ color: '#a8552f', roughness: 0.9 }));
      pot.position.set(px, ps * 0.88, pz);
      pot.scale.set(1, 1.14, 1);
      stage.scene.add(pot);
    }
    for (const [bx, bz] of [[-8.6, -9.2], [-7.6, -9.4], [-8.1, -8.5]]) {
      box(0.75, 0.62, 0.55, new THREE.MeshStandardMaterial({ color: '#cbb78c', roughness: 0.98 }), bx, 0.31, bz, 0.2);
    }
    // chakki
    const chakkiBase = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.62, 0.14, 18), stoneM);
    chakkiBase.position.set(-5.2, 0.52, -4.6);
    stage.scene.add(chakkiBase);
    const chakkiTop = new THREE.Mesh(new THREE.CylinderGeometry(0.50, 0.52, 0.20, 18), stoneM);
    chakkiTop.position.set(-5.2, 0.69, -4.6);
    stage.scene.add(chakkiTop);
    box(0.85, 0.42, 0.85, woodM, -5.2, 0.21, -4.6);

    const dust = motes(70, 16, 5.5, 6, -12, '#f3e0bc', 2);
    const sun = sunLight([0.72, 0.62, 0.30], '#fff2d2', 1.90);
    let sh = false;
    look_set = { exposure: 0.78, contrast: 1.12, grain: 0.008, corner: 0.20, bloom: [0.22, 0.68, 0.95] };

    at = (t) => {
      if (!sh) { sh = true; shadowsOn(); }
      driftMotes(dust, t, 5.5);
      chakkiTop.rotation.y = 1.1 * wave(t, 2, 0);
      sun.intensity = 1.90 + 0.04 * wave(t, 2, 1.2);
    };

    const f = frameSel;
    camera = (t) => {
      const k = t / SECONDS, e = k * k * (3 - 2 * k);
      if (f === 2) {
        return { eye: V(-1.85 + 0.25 * e, 1.64, -3.55), look: V(-3.55, 1.57, -6.85), fov: 38, blur: 0.005 };
      }
      if (f === 1) {
        return { eye: V(-0.60 - 0.35 * e, 1.95, -1.30 - 0.9 * e), look: V(-3.30, 1.55, -6.60), fov: 42, blur: 0.008 };
      }
      return { eye: V(2.60 - 0.5 * e, 3.35, 6.2 - 2.4 * e), look: V(-1.20, 1.85, -9.20), fov: 46, blur: 0.011 };
    };

  } else if (look === 'jungle') {
    // ghana jungle: raasta, dono taraf ped, jhadiyan, jugnu
    const soil = stage.weather(new THREE.MeshStandardMaterial({ color: '#201a14', roughness: 0.98 }), { mix: 0.42 });
    const pathM = stage.weather(new THREE.MeshStandardMaterial({ color: '#3a2f22', roughness: 0.96 }), { mix: 0.32 });
    const bushM = new THREE.MeshStandardMaterial({ color: '#26381b', roughness: 0.95 });
    const grassM = new THREE.MeshStandardMaterial({ color: '#33291c', roughness: 1 });

    plane(620, 620, soil, 0, 0, 0);
    plane(2.8, 130, pathM, 0, 0.02, -26);

    // ped: paas ke bade, door ke chhote
    for (let i = 0; i < 30; i++) {
      const z = 7 - i * 3.9 + Math.sin(i * 4.1) * 1.6;
      const jitter = Math.sin(i * 2.7) * 2.4;
      const xL = -3.9 - 3.4 * Math.abs(Math.sin(i * 1.33)) + jitter;
      const xR = 3.9 + 3.4 * Math.abs(Math.cos(i * 1.71)) + jitter * 0.7;
      tree(xL, z, 0.95 + 0.55 * Math.abs(Math.sin(i * 0.83)), i % 3 ? '#33501f' : '#2b4419');
      tree(xR, z - 1.9, 1.05 + 0.55 * Math.abs(Math.cos(i * 1.07)), i % 3 ? '#2f4a1e' : '#274018');
    }
    // jhadiyan raaste ke kinare
    for (let i = 0; i < 34; i++) {
      const z = 5 - i * 2.4;
      for (const sx of [-1, 1]) {
        const b = new THREE.Mesh(new THREE.SphereGeometry(0.55 + 0.3 * Math.abs(Math.sin(i * 3.1)), 10, 8), bushM);
        b.position.set(sx * (2.5 + 0.7 * Math.abs(Math.cos(i * 2.2))), 0.42, z + 0.8 * Math.sin(i));
        b.scale.set(1.3, 0.8, 1.2);
        stage.scene.add(b);
      }
    }
    // sookhi ghaas
    for (let i = 0; i < 70; i++) {
      const g = new THREE.Mesh(new THREE.ConeGeometry(0.09, 0.42 + 0.2 * Math.abs(Math.sin(i)), 5), grassM);
      g.position.set((i % 2 ? 1 : -1) * (1.9 + 1.5 * Math.abs(Math.cos(i * 1.9))), 0.2, 4 - i * 0.85);
      g.rotation.z = 0.18 * Math.sin(i * 2.3);
      stage.scene.add(g);
    }

    moonLight();
    const jugnu = motes(120, 16, 5.5, 8, -26, '#c8e07a', 2);
    const dust = motes(60, 14, 6, 4, -18, '#8fa0b8', 2);
    let shj = false;

    at = (t) => {
      if (!shj) { shj = true; shadowsOn(); }
      driftMotes(jugnu, t, 5.5);
      driftMotes(dust, t, 6);
    };

    const f = frameSel;
    camera = (t) => {
      const k = t / SECONDS, e = k * k * (3 - 2 * k);
      if (f === 2) {
        return { eye: V(0.55, 1.58, 3.9 - 0.5 * e), look: V(0.0, 1.56, 0.2), fov: 34, blur: 0.006 };
      }
      if (f === 1) {
        return { eye: V(0.9 - 0.2 * e, 1.72, 6.6 - 1.1 * e), look: V(-0.1, 1.62, -2.0), fov: 42, blur: 0.009 };
      }
      return { eye: V(1.15 - 0.25 * e, 1.85, 11.5 - 3.4 * e), look: V(-0.05, 2.30, -17.0), fov: 48, blur: 0.013 };
    };

  } else if (look === 'pul') {
    plane(620, 620, mud, 0, -3.4, 0);
    const water = new THREE.Mesh(new THREE.PlaneGeometry(300, 140),
      new THREE.MeshStandardMaterial({ color: '#0a1218', roughness: 0.16, metalness: 0.62 }));
    water.rotation.x = -Math.PI / 2;
    water.position.set(0, -2.5, -8);
    stage.scene.add(water);
    box(30, 1.1, 7.5, stone, 0, -0.55, 0);   // pul ka upar = y 0, log theek khade hon
    for (const px of [-11, -3.7, 3.7, 11]) box(2.2, 3.6, 7.9, stoneDark, px, -1.8, 0);
    for (let i = 0; i < 12; i++) box(0.5, 0.9, 0.5, stone, -13 + i * 2.36, 1.5, 3.4);
    box(28, 0.22, 0.7, stone, 0, 2.0, 3.4);
    // pul ke dono sire par toote khambhe
    box(1.0, 3.0, 1.0, stoneDark, -14.6, 1.5, 0.6, 0.2);
    box(1.0, 2.2, 1.0, stoneDark, 14.4, 1.1, 0.4, -0.15);
    moonLight();
    const L = lamp(-3.0, 1.9, 3.6, 20, 15);
    const dust = motes(60, 24, 6, 6, -20, '#7f8494', 2);
    // paani ke upar dhundh
    const fog = motes(40, 26, 1.6, 6, -14, '#6f7c8a', 1);
    at = (t) => {
      driftMotes(dust, t, 6);
      driftMotes(fog, t, 1.6);
      L.light.intensity = 19 * (0.9 + 0.1 * wave(t, 6, 0.2));
    };
    camera = (t) => {
      const k = t / SECONDS, e = k * k * (3 - 2 * k);
      return { eye: V(-6.6 + 3.2 * e, 2.7 - 0.45 * e, 12.0 - 2.6 * e), look: V(1.6, 1.35, 0.5), fov: 52, blur: 0.014 };
    };
    look_set = { exposure: 1.3, contrast: 1.28, grain: 0.018, corner: 0.32 };
  }

  // ---------------------------------------------------------------- cast
  // Har look ka apna cast. Sab kuch halta hai: kadam, pallu, baal, aankhein.
  if (look === 'gate') {
    person({ from: [0.1, 0, -13.2], ry: 0, sari: true, walk: false, fade: false });
    ghost({ from: [0.0, 0.05, -11.6], to: [0.1, 0.55, -9.2], appear: 1.9, vanish: 6.3, scale: 1.35 });
  } else if (look === 'courtyard') {
    karaal({ from: [-6.0, 0, -9.5], to: [-3.4, 0, -9.0], ry: 1.4, scale: 1.0, walk: true, steps: 1, win: [1.6, 6.9] });
    person({ from: [-8.2, 0, -2.6], to: [-0.8, 0, -3.9], ry: Math.PI / 2, steps: 3, body: '#34353f' });
    ghost({ from: [-0.5, 1.5, -6.3], to: [-0.4, 2.7, -4.7], appear: 2.5, vanish: 6.8, scale: 1.15 });
  } else if (look === 'room') {
    ghost({ from: [-1.8, 0.42, -2.9], to: [-1.5, 1.42, -1.9], appear: 0.9, vanish: 6.6, scale: 0.85 });
    person({ from: [2.3, 0, -6.1], ry: 0, walk: false, fade: false, body: '#15161c', skinTone: '#2b2119', scale: 0.96 });
  } else if (look === 'stairs') {
    person({ from: [0.25, 0.22, 1.4], to: [0.0, 3.85, -9.4], ry: Math.PI, steps: 4, body: '#3a3b46' });
    ghost({ from: [0.1, 4.3, -12.2], to: [0.1, 4.7, -11.6], appear: 3.0, vanish: 7.0, scale: 1.45 });
  } else if (look === 'roof') {
    person({ from: [-1.0, 0.25, 3.9], ry: Math.PI, walk: false, fade: false, sari: true });
    ghost({ from: [5.5, 0.5, -16.0], to: [1.8, 1.4, -12.6], appear: 2.6, vanish: 6.9, scale: 1.5 });
  } else if (look === 'path') {
    karaal({ from: [1.9, 0, -17.0], to: [0.9, 0, -13.0], ry: 0.1, scale: 1.15, walk: true, steps: 1, win: [1.2, 6.8] });
    person({ from: [0.6, 0, 3.0], to: [0.15, 0, -9.0], ry: Math.PI, steps: 3, body: '#3c3d48' });
    ghost({ from: [0.0, 0.8, -26.0], to: [0.4, 1.7, -20.0], appear: 3.4, vanish: 7.2, scale: 1.9, inTime: 0.18 });
  } else if (look === 'door') {
    ghost({ from: [0.2, 0.1, -1.5], to: [0.15, 0.18, 0.7], appear: 1.0, vanish: 6.4, scale: 1.0, reach: 1.25 });
    person({ from: [-1.9, 0, 0.9], ry: -Math.PI * 0.75, walk: false, fade: false, body: '#14151b' });
  } else if (look === 'mandir') {
    karaal({ from: [3.6, 0.90, -8.4], to: [2.6, 0.90, -6.6], ry: 2.2, scale: 0.98, walk: true, steps: 1, win: [1.4, 6.8] });
    // seedhi par khadi aurat, aur garbhagrih se nikalta bhoot
    person({ from: [2.35, 0.50, -4.7], ry: 0.35, sari: true, walk: false, fade: false });
    ghost({ from: [0.0, 1.25, -13.6], to: [0.5, 1.85, -8.4], appear: 2.2, vanish: 6.8, scale: 1.25 });
  } else if (look === 'kabristan') {
    karaal({ from: [3.6, 0, -7.2], to: [-1.6, 0, -5.6], ry: -1.9, scale: 1.15, walk: true, steps: 1, win: [0.6, 7.0] });
    // qabron ke beech kaali parchhai achank dikhti hai
    shade({ from: [-1.3, 0, -3.4], ry: 0.55, walk: false, win: [2.4, 4.7] });
    ghost({ from: [2.6, 0.15, -6.6], to: [0.9, 1.15, -4.6], appear: 1.9, vanish: 6.4, scale: 1.2 });
  } else if (look === 'kuaan') {
    // aadmi kuay mein jhaank raha hai, bhoot andar se upar aata hai
    person({ from: [-2.35, 0, 0.25], ry: 2.32, walk: false, fade: false, body: '#3b3c47' });
    ghost({ from: [0.0, -1.35, -2.0], to: [0.15, 1.30, -2.15], appear: 1.5, vanish: 6.5, scale: 1.0 });
  } else if (look === 'bazaar') {
    karaal({ from: [1.6, 0, -16.5], to: [1.2, 0, -14.0], ry: 0.1, scale: 1.1, walk: true, steps: 1, win: [1.4, 6.9] });
    person({ from: [0.35, 0, 1.2], to: [0.1, 0, -10.5], ry: Math.PI, steps: 3, body: '#3a3b46' });
    ghost({ from: [-2.4, 0.10, -12.0], to: [-2.15, 0.55, -13.8], appear: 2.8, vanish: 6.9, scale: 1.25 });
  } else if (look === 'kothri') {
    karaal({ from: [-2.3, 0, -3.4], to: [-1.8, 0, -2.9], ry: 0.85, scale: 1.0, walk: false, win: [1.0, 6.4] });
    // kone mein kaali parchhai, aur deewar ke paas bhoot
    shade({ from: [-3.0, 0, -3.4], ry: 1.15, walk: false, win: [2.1, 5.0] });
    ghost({ from: [1.0, 0.10, -3.0], to: [0.4, 0.45, -3.9], appear: 1.7, vanish: 6.6, scale: 0.82 });
  } else if (look === 'gaon') {
    person({ from: [-1.42, 0, 1.05], ry: Math.PI / 2, walk: false, fade: false, talk: true,
             moustache: true, body: '#3f5f92', lower: '#e8e1cf', skinTone: '#8a6446' });
    person({ from: [0.42, 0, 0.62], ry: -Math.PI / 2, walk: false, fade: false, talk: true,
             moustache: true, turban: true, body: '#7a2f28', lower: '#ddd5bd', skinTone: '#7d5a40' });
    person({ from: [5.05, 0, -3.05], ry: -2.10, walk: false, sari: true, fade: false });
    // gali ke paar ek aadmi guzar raha hai
    person({ from: [-1.90, 0, -9.5], to: [-2.15, 0, -3.4], ry: Math.PI, steps: 3, body: '#2f6b4a', lower: '#d8d0b8', moustache: true });
  } else if (look === 'khet') {
    person({ from: [0.55, 0, 2.4], to: [0.25, 0, -7.6], ry: Math.PI, steps: 3, body: '#e6e0d0', lower: '#4a5f86', moustache: true, turban: true });
    person({ from: [-0.72, 0, 1.6], to: [-0.45, 0, -6.9], ry: Math.PI, steps: 3, body: '#b9543c', lower: '#e8e1cf', moustache: true });
  } else if (look === 'angana') {
    // charpai par baithta aadmi, baat karta hua
    person({ from: [-3.55, 0.52, -6.85], ry: 0.55, walk: false, fade: false, talk: true,
             moustache: true, beard: true, body: '#7a2f28', lower: '#e8e1cf', skinTone: '#82593c', scale: 0.98 });
    // chakki par aurat
    person({ from: [-5.20, 0, -4.05], ry: Math.PI, walk: false, sari: true, fade: false, scale: 0.96 });
    // baramde se aata aadmi
    person({ from: [1.60, 0.45, -12.1], to: [1.40, 0, -8.6], ry: 0.05, steps: 2,
             moustache: true, body: '#3f5f92', lower: '#d9d2be' });
  } else if (look === 'jungle') {
    karaal({ from: [2.6, 0, -9.5], to: [1.1, 0, -6.4], ry: 0.35, scale: 1.12, walk: true, steps: 1, win: [1.2, 6.9] });
    person({ from: [-0.55, 0, 2.8], to: [-0.35, 0, -4.6], ry: Math.PI, steps: 3 });
    ghost({ from: [1.9, 0.15, -14.0], to: [1.2, 1.10, -9.0], appear: 2.4, vanish: 6.8, scale: 1.35 });
  } else {  // pul
    karaal({ from: [-3.5, 1.10, 2.0], to: [-1.6, 1.10, 1.6], ry: 1.5, scale: 1.05, walk: true, steps: 1, win: [1.2, 6.9] });
    // pul par khadi aurat, paani se bhoot nikalta hai
    person({ from: [2.6, 1.10, 2.4], ry: 0.15, sari: true, walk: false, fade: false });
    ghost({ from: [1.0, -2.8, 6.2], to: [0.8, 1.15, 4.8], appear: 2.0, vanish: 6.8, scale: 1.6 });
  }

  // ---------------------------------------------------------------- door ki kataar
  // Zameen ka kinara aasman se mil kar "jheel" jaisa dikhta tha. Har bahar ke
  // look ke peeche door ped/pahadi ki kataar daal do — gehrai bhi badhti hai.
  if (!indoor) {
    // door ke ped: tana + gol patte. InstancedMesh — 400 alag mesh render ko
    // bahut slow kar dete the, ab sirf 2 draw call.
    const leafC = day ? '#3a4a30' : '#101722';
    const trunkC = day ? '#241d14' : '#0b0d12';
    // Basic material roshni nahi leta — ped flat cutout lagte the. Standard se
    // dhoop/chandramaa se shading aati hai.
    const leafM = new THREE.MeshStandardMaterial({ color: leafC, roughness: 0.95, metalness: 0,
                                                   transparent: true, opacity: day ? 0.94 : 0.97 });
    const trunkM = new THREE.MeshStandardMaterial({ color: trunkC, roughness: 1, metalness: 0,
                                                    transparent: true, opacity: 0.96 });
    const spots = [];
    for (let i = 0; i < 64; i++) {
      const a = (i / 64) * Math.PI * 2 + hash(i, 7) * 0.06;
      const r = 58 + 46 * hash(i, 11);
      spots.push([Math.cos(a) * r, Math.sin(a) * r, 1.1 + 1.5 * hash(i, 13)]);
    }
    for (let i = 0; i < 14; i++) {
      const a = (i / 14) * Math.PI * 2 + hash(i, 29) * 0.3;
      const r = 24 + 10 * hash(i, 31);
      spots.push([Math.cos(a) * r, Math.sin(a) * r, 0.85 + 0.5 * hash(i, 37)]);
    }
    const trunkGeo = new THREE.CylinderGeometry(0.16, 0.26, 1, 5);
    trunkGeo.translate(0, 0.5, 0);
    const leafGeo = new THREE.SphereGeometry(1, 7, 6);
    const trunks = new THREE.InstancedMesh(trunkGeo, trunkM, spots.length);
    const leaves = new THREE.InstancedMesh(leafGeo, leafM, spots.length * 3);
    const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), P = new THREE.Vector3(), S = new THREE.Vector3();
    spots.forEach(([x, z, sc], i) => {
      const h = 5.5 * sc;
      M.compose(P.set(x, 0, z), Q.identity(), S.set(sc, h, sc));
      trunks.setMatrixAt(i, M);
      for (let k = 0; k < 3; k++) {
        const r = (1.5 + 0.55 * hash(x * 3 + k, 41)) * sc;
        M.compose(
          P.set(x + (hash(x + k * 7, 43) - 0.5) * 1.5 * sc,
                h + (k - 0.6) * 0.85 * sc,
                z + (hash(z + k * 5, 47) - 0.5) * 1.5 * sc),
          Q.identity(), S.set(r, r * 0.82, r));
        leaves.setMatrixAt(i * 3 + k, M);
      }
    });
    trunks.instanceMatrix.needsUpdate = true;
    leaves.instanceMatrix.needsUpdate = true;
    stage.scene.add(trunks, leaves);
  }

  // ---------------------------------------------------------------- camera chehre par
  // Har clip drishya se shuru hoti hai aur chehre par khatam — isliye har scene
  // mein insaan ka muh saaf dikhta hai. Pehle camera ko pata hi nahi tha ki
  // aadmi kahan khada hai.
  const camRaw = camera;
  camera = (t) => {
    const b = camRaw(t);
    if (!people.length) return b;
    const eye0 = V(b.eye.x, b.eye.y, b.eye.z);
    const look0 = V(b.look.x, b.look.y, b.look.z);
    let best = null, bd = Infinity;
    for (const r of people) {
      if (r.visible === false) continue;
      const d = r.position.distanceTo(look0);
      if (d < bd) { bd = d; best = r; }
    }
    if (!best) return b;
    const sy = best.scale.y || 1;
    const head = V(best.position.x, best.position.y + 1.60 * sy, best.position.z);
    const dir = eye0.clone().sub(head);
    if (dir.length() < 0.08) return b;
    dir.normalize();
    // Camera ki doori se seema: bahut door khada aadmi close-up nahi maangta.
    // Warna camera 20 meter udd kar paani ke upar pahunch jaata tha (kabristan).
    const camDist = eye0.distanceTo(head);
    const kFar = 1 - smooth(6.5, 11.5, camDist);
    const kBase = frameSel === 2 ? 1
            : frameSel === 1 ? 0.66
            : 0.25 + 0.66 * smooth(0.10, 0.90, t / SECONDS);
    const k = kBase * kFar;
    if (k < 0.02) return b;
    const near = head.clone().add(dir.multiplyScalar(1.62 + 1.15 * (1 - k)));
    let eye = eye0.clone().lerp(near, k);
    // original jagah se 3 meter se zyada nahi — drishya wahi rehna chahiye
    const off = eye.clone().sub(eye0);
    const L = off.length();
    if (L > 3.0) eye = eye0.clone().add(off.multiplyScalar(3.0 / L));
    return {
      ...b,
      eye,
      look: look0.clone().lerp(head, Math.min(1, k * 1.10)),
      fov: b.fov + (33 - b.fov) * k,
      blur: (b.blur || 0.010) * (1 - 0.35 * k),
    };
  };

  return {
    seconds: SECONDS,
    look: look_set,
    at: (t) => {
      if (!_shadows) { _shadows = true; shadowsOn(); }
      at(t);
      for (const c of chars) c(t);
    },
    camera,
  };
}
