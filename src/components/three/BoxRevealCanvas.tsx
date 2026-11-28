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
  useEffect(() => {
    const cam = camera as THREE.PerspectiveCamera;
    const aspect = size.width / Math.max(1, size.height);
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
  }, [camera, size, invalidate]);

  // The render loop: one evaluation per requested frame.
  const tmpEye = useMemo(() => new THREE.Vector3(), []);
  const tmpTarget = useMemo(() => new THREE.Vector3(), []);
  // Runs for every rendered frame (demand mode: only after invalidate()).
  useFrame(() => {
    const p = THREE.MathUtils.clamp(bridge.current.progress, 0, 1);
    rig.mixer.setTime(p * Math.max(0, rig.duration - 1e-4));
    if (rig.eye && rig.target) {
      tmpEye.copy(rig.eye.position);
      tmpTarget.copy(rig.target.position);
      camera.position.copy(tmpTarget).addScaledVector(tmpEye.sub(tmpTarget), distanceFor(p, fit.current));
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
