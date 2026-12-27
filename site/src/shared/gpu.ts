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

/**
 * Builds a Three.js layer of `w` by `h` CSS pixels with a transparent background.
 * Returns null when the device has neither WebGPU nor WebGL 2, so the scene can fall back to 2D.
 * Add `?gpu=webgl` to the address to test the WebGL 2 path.
 */
export async function gpuLayer(
  size: { w: number; h: number; dpr: number },
  build: (tools: GpuTools) => { scene: Three.Scene; camera: Three.Camera } | Promise<{ scene: Three.Scene; camera: Three.Camera }>,
): Promise<GpuLayer | null> {
  try {
    const [three, tsl] = await Promise.all([import('three/webgpu'), import('three/tsl')]);
    const forceWebGL = new URLSearchParams(location.search).get('gpu') === 'webgl';
    const renderer = new three.WebGPURenderer({ alpha: true, antialias: true, forceWebGL });
    renderer.setPixelRatio(size.dpr);
    renderer.setSize(size.w, size.h, false);
    renderer.setClearColor(0x000000, 0);
    await renderer.init();
    const { scene, camera } = await build({ three, tsl, renderer });
    await renderer.compileAsync(scene, camera);
    return {
      canvas: renderer.domElement,
      backend: (renderer.backend as { isWebGPUBackend?: boolean }).isWebGPUBackend ? 'webgpu' : 'webgl2',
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
