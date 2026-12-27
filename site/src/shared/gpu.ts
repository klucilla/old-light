/** Three.js for the scenes that need it: WebGPU first, WebGL 2 when the browser has no WebGPU. */
import type * as Three from 'three/webgpu';
import type * as Tsl from 'three/tsl';

export interface GpuLayer {
  /** Draw this into the scene with `g.drawImage`, right after `render()` in the same frame. */
  readonly canvas: HTMLCanvasElement;
  readonly backend: 'webgpu' | 'webgl2';
  render(): void;
  dispose(): void;
}

export interface GpuTools {
  three: typeof Three;
  tsl: typeof Tsl;
  renderer: Three.WebGPURenderer;
}

const PATIENCE = 2000; // milliseconds. A page has 3 seconds to open.

/** Which way to draw. A processor imitating a graphics chip counts as none: it takes many seconds to start. */
async function chooseBackend(): Promise<'webgpu' | 'webgl2' | null> {
  const adapter = await navigator.gpu?.requestAdapter().catch(() => null);
  if (adapter && !adapter.info.isFallbackAdapter) return 'webgpu';
  const probe = document.createElement('canvas').getContext('webgl2', { failIfMajorPerformanceCaveat: true });
  if (!probe) return null;
  // Some browsers do not admit it is slow, but the name of the driver tells
  const info = probe.getExtension('WEBGL_debug_renderer_info');
  const chip = String(probe.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : probe.RENDERER));
  probe.getExtension('WEBGL_lose_context')?.loseContext();
  return /swiftshader|llvmpipe|softpipe|basic render|software/i.test(chip) ? null : 'webgl2';
}

/**
 * Builds a Three.js layer of `w` by `h` CSS pixels with a transparent background.
 * Returns null when the device has no graphics chip, or when the layer is not ready in 2 seconds,
 * so every scene needs a 2D version to fall back to. Pass a longer `patience` only when the 2D version is already on the
 * screen and this one takes its place later.
 * Add `?gpu=webgl` to the address to test the WebGL 2 path, however slow, or `?gpu=none` to test the 2D one.
 */
export async function gpuLayer(size: Size, build: Build, patience = PATIENCE): Promise<GpuLayer | null> {
  const layer = await soon(size, build, patience);
  if (layer) document.documentElement.dataset.gpu = layer.backend; // for the tests
  return layer;
}

async function soon(size: Size, build: Build, patience: number): Promise<GpuLayer | null> {
  const asked = new URLSearchParams(location.search).get('gpu');
  if (asked === 'none') return null;
  if (asked === 'webgl') return make(size, build, true);
  const layer = chooseBackend().then((found) => (found ? make(size, build, found === 'webgl2') : null));
  let late = false;
  const deadline = new Promise<null>((done) => setTimeout(() => done(null), patience)).then(() => ((late = true), null));
  void layer.then((l) => late && l?.dispose());
  return Promise.race([layer, deadline]);
}

type Size = { w: number; h: number; dpr: number };
type Build = (tools: GpuTools) => { scene: Three.Scene; camera: Three.Camera } | Promise<{ scene: Three.Scene; camera: Three.Camera }>;

async function make(size: Size, build: Build, forceWebGL: boolean): Promise<GpuLayer | null> {
  try {
    const [three, tsl] = await Promise.all([import('three/webgpu'), import('three/tsl')]);
    const renderer = new three.WebGPURenderer({ alpha: true, antialias: true, forceWebGL });
    renderer.setPixelRatio(size.dpr);
    renderer.setSize(size.w, size.h, false);
    renderer.setClearColor(0x000000, 0);
    await renderer.init();
    const { scene, camera } = await build({ three, tsl, renderer });
    await renderer.compileAsync(scene, camera);
    const backend = (renderer.backend as { isWebGPUBackend?: boolean }).isWebGPUBackend ? 'webgpu' : 'webgl2';
    return {
      canvas: renderer.domElement,
      backend,
      render: () => void renderer.render(scene, camera),
      dispose: () => {
        scene.traverse((o) => {
          const mesh = o as Three.Mesh;
          mesh.geometry?.dispose();
          for (const m of [mesh.material].flat()) m?.dispose();
        });
        renderer.dispose();
      },
    };
  } catch (error) {
    console.info('No WebGPU or WebGL 2 here, drawing in 2D instead', error);
    return null;
  }
}
