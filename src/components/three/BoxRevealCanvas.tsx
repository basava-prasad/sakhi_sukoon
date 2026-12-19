"use client";

import { useEffect, useMemo, useRef, type MutableRefObject } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import * as THREE from "three";
import type { GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

/** Horizontal field of view of the Blender camera (50 mm lens, 36 mm sensor). */
const H_FOV = 2 * Math.atan(18 / 50);
/**
 * Portrait screens can't show the full floating composition at a useful size
 * for the whole story. While only the box is on screen (before the products
 * spread out) the camera comes closer, then eases back to fit everything.
 */
function distanceFor(p: number, fit: { distanceScale: number; aspect: number }) {
  if (fit.distanceScale <= 1.05) return fit.distanceScale;
  const t = THREE.MathUtils.smoothstep(p, 0.6, 0.78);
  const close = Math.max(1, fit.distanceScale * 0.6);
  return close + (fit.distanceScale - close) * t;
}

/** Never open the vertical FOV beyond this; dolly back instead (portrait screens). */
const MAX_V_FOV = THREE.MathUtils.degToRad(44);

/**
 * Portrait (phone) framing: instead of keeping the widescreen composition's
 * width, the camera fits the actual box + cards at every point of the
 * animation. Content is kept inside this NDC window — the bottom of the screen
 * stays free for the captions and the CTA.
 */
const PORTRAIT_MAX_ASPECT = 1;
const PORTRAIT_V_FOV = THREE.MathUtils.degToRad(40);
const FIT_X = 0.94;
const FIT_Y_TOP = 0.9;
const FIT_Y_BOTTOM = -0.32;
const FIT_SAMPLES = 120;

type PortraitFit = { scale: Float32Array; panX: Float32Array; panY: Float32Array };

/** Sample the animation and work out, for each sample, the dolly scale and pan that fit the content. */
function computePortraitFit(
  root: THREE.Object3D,
  mixer: THREE.AnimationMixer,
  duration: number,
  eye: THREE.Object3D,
  target: THREE.Object3D,
  aspect: number
): PortraitFit {
  const tanV = Math.tan(PORTRAIT_V_FOV / 2);
  const tanH = tanV * aspect;
  const n = FIT_SAMPLES + 1;
  const raw = { scale: new Float32Array(n), panX: new Float32Array(n), panY: new Float32Array(n) };
  const meshes: THREE.Mesh[] = [];
  root.traverse((o) => {
    if ((o as THREE.Mesh).isMesh) meshes.push(o as THREE.Mesh);
  });
  const box = new THREE.Box3();
  const tmp = new THREE.Box3();
  const corner = new THREE.Vector3();
  const back = new THREE.Vector3();
  const right = new THREE.Vector3();
  const up = new THREE.Vector3();
  const pts: { x: number; y: number; z: number }[] = [];

  for (let i = 0; i < n; i++) {
    mixer.setTime((i / FIT_SAMPLES) * Math.max(0, duration - 1e-4));
    root.updateMatrixWorld(true);
    box.makeEmpty();
    for (const m of meshes) {
      let visible = true;
      for (let o: THREE.Object3D | null = m; o; o = o.parent) if (!o.visible) visible = false;
      if (!visible) continue;
      // The tissue is faint and may spill past the screen edges; framing the
      // box and cards is what matters.
      if (m.name.startsWith("Tissue")) continue;
      if (!m.geometry.boundingBox) m.geometry.computeBoundingBox();
      tmp.copy(m.geometry.boundingBox!).applyMatrix4(m.matrixWorld);
      box.union(tmp);
    }
    // Camera basis for this sample (camera looks from eye towards target).
    back.copy(eye.position).sub(target.position);
    const L = back.length();
    back.normalize();
    right.crossVectors(THREE.Object3D.DEFAULT_UP, back).normalize();
    up.crossVectors(back, right);
    pts.length = 0;
    for (let k = 0; k < 8; k++) {
      corner.set(k & 1 ? box.max.x : box.min.x, k & 2 ? box.max.y : box.min.y, k & 4 ? box.max.z : box.min.z);
      corner.sub(target.position);
      pts.push({ x: corner.dot(right), y: corner.dot(up), z: corner.dot(back) });
    }
    // Smallest dolly scale s for which some pan (px, py) keeps every corner in the window.
    const feasible = (s: number) => {
      let xLo = -Infinity, xHi = Infinity, yLo = -Infinity, yHi = Infinity;
      for (const p of pts) {
        const depth = L * s - p.z;
        if (depth <= 0.01) return null;
        xLo = Math.max(xLo, p.x - FIT_X * depth * tanH);
        xHi = Math.min(xHi, p.x + FIT_X * depth * tanH);
        yLo = Math.max(yLo, p.y - FIT_Y_TOP * depth * tanV);
        yHi = Math.min(yHi, p.y - FIT_Y_BOTTOM * depth * tanV);
      }
      return xLo <= xHi && yLo <= yHi ? { px: (xLo + xHi) / 2, py: (yLo + yHi) / 2 } : null;
    };
    let lo = 0.05, hi = 1;
    while (!feasible(hi) && hi < 64) hi *= 2;
    for (let it = 0; it < 30; it++) {
      const mid = (lo + hi) / 2;
      if (feasible(mid)) hi = mid;
      else lo = mid;
    }
    const pan = feasible(hi) ?? { px: 0, py: 0 };
    raw.scale[i] = hi;
    raw.panX[i] = pan.px;
    raw.panY[i] = pan.py;
  }
  mixer.setTime(0);

  // Smooth so the camera glides instead of breathing with every card: the
  // scale takes the max over a window (never crops), pans are averaged.
  const W = 6;
  const out = { scale: new Float32Array(n), panX: new Float32Array(n), panY: new Float32Array(n) };
  for (let i = 0; i < n; i++) {
    let s = 0, px = 0, py = 0, c = 0;
    for (let j = Math.max(0, i - W); j <= Math.min(n - 1, i + W); j++) {
      s = Math.max(s, raw.scale[j]);
      px += raw.panX[j];
      py += raw.panY[j];
      c++;
    }
    out.scale[i] = s;
    out.panX[i] = px / c;
    out.panY[i] = py / c;
  }
  return out;
}

function sampleFit(arr: Float32Array, p: number) {
  const f = p * (arr.length - 1);
  const i = Math.min(arr.length - 2, Math.floor(f));
  return arr[i] + (arr[i + 1] - arr[i]) * (f - i);
}

export type RevealBridge = {
  /** Scroll progress 0–1, written by GSAP. */
  progress: number;
  /** Set by the canvas; call to render a frame after progress changes. */
  invalidate?: () => void;
};

type Props = {
  gltf: GLTF;
  bridge: MutableRefObject<RevealBridge>;
  lowPower: boolean;
  onFirstFrame: () => void;
};

/**
 * The Blender scene, driven entirely by `bridge.progress`. Rendering is on
 * demand: nothing is drawn unless the scroll position changes or the canvas
 * resizes.
 */
export default function BoxRevealCanvas({ gltf, bridge, lowPower, onFirstFrame }: Props) {
  return (
    <Canvas
      frameloop="demand"
      dpr={lowPower ? [1, 1.5] : [1, 2]}
      shadows={lowPower ? false : "percentage"}
      gl={{ antialias: true, alpha: true, powerPreference: "high-performance" }}
      camera={{ near: 0.02, far: 20 }}
      onCreated={({ gl }) => {
        gl.toneMapping = THREE.NeutralToneMapping;
        gl.toneMappingExposure = 0.92;
        gl.outputColorSpace = THREE.SRGBColorSpace;
        gl.setClearColor(0x000000, 0);
      }}
      aria-hidden="true"
    >
      <Scene gltf={gltf} bridge={bridge} lowPower={lowPower} onFirstFrame={onFirstFrame} />
    </Canvas>
  );
}

function Scene({ gltf, bridge, lowPower, onFirstFrame }: Props) {
  const { gl, scene, camera, invalidate, size } = useThree();
  const firstFrame = useRef(false);

  // Rig: animation mixer + camera eye/target nodes exported from Blender.
  const rig = useMemo(() => {
    const root = gltf.scene;
    const mixer = new THREE.AnimationMixer(root);
    const clip = gltf.animations[0];
    if (clip) mixer.clipAction(clip).play();
    const eye = root.getObjectByName("CamRig_Eye");
    const target = root.getObjectByName("CamRig_Target");
    // The exported camera node is only a path; the canvas camera is used for rendering.
    if (eye) eye.visible = false;
    root.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      m.castShadow = !lowPower && !o.name.startsWith("Crinkle");
      m.receiveShadow = !lowPower;
      const mats = Array.isArray(m.material) ? m.material : [m.material];
      for (const mat of mats) {
        const std = mat as THREE.MeshStandardMaterial;
        if (std.map) std.map.anisotropy = Math.min(8, gl.capabilities.getMaxAnisotropy());
        // Tissue is thin and lets light through; a faint self-glow keeps it from greying out.
        if (std.name === "Tissue_Paper") {
          std.emissive = new THREE.Color(0xf7e6e1);
          std.emissiveIntensity = 0.28;
        }
      }
    });
    return { mixer, duration: clip ? clip.duration : 0, eye, target };
  }, [gltf, gl, lowPower]);

  // Studio environment for soft reflections on foil, satin and metal.
  useEffect(() => {
    const pmrem = new THREE.PMREMGenerator(gl);
    const room = new RoomEnvironment();
    const env = pmrem.fromScene(room, 0.04).texture;
    scene.environment = env;
    scene.environmentIntensity = 0.32;
    room.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.isMesh) {
        m.geometry.dispose();
        (m.material as THREE.Material).dispose();
      }
    });
    pmrem.dispose();
    return () => {
      scene.environment = null;
      env.dispose();
    };
  }, [gl, scene]);

  // Lights + shadow-catching floor.
  const stage = useMemo(() => {
    const group = new THREE.Group();
    const hemi = new THREE.HemisphereLight(0xfff3ee, 0xc99a90, 0.45);
    const key = new THREE.DirectionalLight(0xfff1ea, 1.45);
    // glTF axes: x right, y up, z towards the front of the box.
    key.position.set(-0.9, 1.5, 1.0);
    key.castShadow = !lowPower;
    key.shadow.mapSize.set(2048, 2048);
    key.shadow.camera.left = -0.6;
    key.shadow.camera.right = 0.6;
    key.shadow.camera.top = 0.6;
    key.shadow.camera.bottom = -0.6;
    key.shadow.camera.near = 0.5;
    key.shadow.camera.far = 4;
    key.shadow.bias = -0.0004;
    key.shadow.normalBias = 0.01;
    key.shadow.radius = 6;
    const rim = new THREE.DirectionalLight(0xffe2d6, 0.7);
    rim.position.set(0.4, 1.1, -1.3);
    const fill = new THREE.DirectionalLight(0xffe9e4, 0.25);
    fill.position.set(1.2, 0.6, 0.7);
    const floor = new THREE.Mesh(
      new THREE.PlaneGeometry(8, 8),
      new THREE.ShadowMaterial({ color: 0x7a4a44, opacity: 0.13 })
    );
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = !lowPower;
    group.add(hemi, key, key.target, rim, fill, floor);
    return group;
  }, [lowPower]);

  useEffect(() => {
    scene.add(stage, gltf.scene);
    return () => {
      scene.remove(stage, gltf.scene);
      stage.traverse((o) => {
        const m = o as THREE.Mesh;
        if (m.isMesh) {
          m.geometry.dispose();
          (m.material as THREE.Material).dispose();
        }
        const l = o as THREE.DirectionalLight;
        if (l.isDirectionalLight) l.shadow.dispose();
      });
    };
  }, [scene, stage, gltf]);

  // Dispose the model when the canvas goes away.
  useEffect(() => {
    return () => {
      rig.mixer.stopAllAction();
      rig.mixer.uncacheRoot(gltf.scene);
      disposeObject(gltf.scene);
    };
  }, [rig, gltf]);

  // Expose invalidate to the scroll driver.
  useEffect(() => {
    bridge.current.invalidate = invalidate;
    invalidate();
    return () => {
      bridge.current.invalidate = undefined;
    };
  }, [bridge, invalidate]);

  // Fit the Blender framing to any aspect ratio.
  const fit = useRef({ distanceScale: 1, aspect: 1 });
  const portrait = useRef<PortraitFit | null>(null);
  useEffect(() => {
    const cam = camera as THREE.PerspectiveCamera;
    const aspect = size.width / Math.max(1, size.height);
    if (aspect < PORTRAIT_MAX_ASPECT && rig.eye && rig.target) {
      portrait.current = computePortraitFit(gltf.scene, rig.mixer, rig.duration, rig.eye, rig.target, aspect);
      cam.fov = THREE.MathUtils.radToDeg(PORTRAIT_V_FOV);
      cam.aspect = aspect;
      cam.updateProjectionMatrix();
      invalidate();
      return;
    }
    portrait.current = null;
    // Keep the composition's width on narrow screens, slightly tighter on phones.
    const hFov = aspect < 0.8 ? H_FOV * 1.02 : H_FOV;
    const neededV = 2 * Math.atan(Math.tan(hFov / 2) / aspect);
    const v = Math.min(neededV, MAX_V_FOV);
    cam.fov = THREE.MathUtils.radToDeg(Math.max(v, THREE.MathUtils.degToRad(18)));
    fit.current.distanceScale = Math.tan(neededV / 2) / Math.tan(v / 2);
    fit.current.aspect = aspect;
    cam.aspect = aspect;
    cam.updateProjectionMatrix();
    invalidate();
  }, [camera, size, invalidate, gltf, rig]);

  // The render loop: one evaluation per requested frame.
  const tmpEye = useMemo(() => new THREE.Vector3(), []);
  const tmpTarget = useMemo(() => new THREE.Vector3(), []);
  const tmpRight = useMemo(() => new THREE.Vector3(), []);
  const tmpUp = useMemo(() => new THREE.Vector3(), []);
  // Runs for every rendered frame (demand mode: only after invalidate()).
  useFrame(() => {
    const p = THREE.MathUtils.clamp(bridge.current.progress, 0, 1);
    rig.mixer.setTime(p * Math.max(0, rig.duration - 1e-4));
    if (rig.eye && rig.target) {
      tmpEye.copy(rig.eye.position);
      tmpTarget.copy(rig.target.position);
      const pf = portrait.current;
      if (pf) {
        // Pan target (and camera with it) in the camera plane, then dolly to fit.
        tmpEye.sub(tmpTarget);
        tmpRight.crossVectors(THREE.Object3D.DEFAULT_UP, tmpEye).normalize();
        tmpUp.crossVectors(tmpEye, tmpRight).normalize();
        tmpTarget.addScaledVector(tmpRight, sampleFit(pf.panX, p)).addScaledVector(tmpUp, sampleFit(pf.panY, p));
        camera.position.copy(tmpTarget).addScaledVector(tmpEye, sampleFit(pf.scale, p));
      } else {
        camera.position.copy(tmpTarget).addScaledVector(tmpEye.sub(tmpTarget), distanceFor(p, fit.current));
      }
      camera.lookAt(tmpTarget);
    }
    if (!firstFrame.current) {
      firstFrame.current = true;
      // Reveal the canvas once this frame has been presented.
      requestAnimationFrame(onFirstFrame);
    }
  }, -1);

  return null;
}

export function disposeObject(root: THREE.Object3D) {
  const textures = new Set<THREE.Texture>();
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    m.geometry?.dispose();
    const mats = Array.isArray(m.material) ? m.material : [m.material];
    for (const mat of mats) {
      for (const v of Object.values(mat)) if (v instanceof THREE.Texture) textures.add(v);
      mat.dispose();
    }
  });
  textures.forEach((t) => t.dispose());
}
