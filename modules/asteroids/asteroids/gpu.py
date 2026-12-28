"""The same search as stack.py, on the graphics card, by WebGPU. It runs the very shader the site runs.

    uv run --group gpu python -m asteroids.gpu     # checks it against numpy and times both
"""

import struct
import time
from pathlib import Path

import numpy as np

from . import shipped
from .stack import HALF, SOUTH, STEP, THRESHOLD, WEST, grid, separate

SHADER = Path(__file__).resolve().parents[3] / "site/src/scenes/asteroids/search.wgsl"
ROOM = 1 << 18  # hits that fit in the list. A bright asteroid lights up thousands of neighbours
HIT = np.dtype([("x", "u4"), ("y", "u4"), ("speed", "u4"), ("snr", "f4"), ("first", "f4"), ("second", "f4")])


def device():
    """The fast graphics card, or None on a machine without one."""
    try:
        import wgpu

        adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
        if adapter is None or adapter.info["adapter_type"] == "CPU":
            return None
        most = {k: adapter.limits[k] for k in ("max-storage-buffer-binding-size", "max-buffer-size")}  # a night of whole squares is large
        return adapter.request_device_sync(required_limits=most)
    except (ImportError, RuntimeError, OSError):
        return None


class Card:
    """Holds the photos on the card. `levels` are the bytes of the site's files, times in hours."""

    def __init__(self, gpu, levels: np.ndarray, noise: float):
        import wgpu

        self.gpu, self.noise = gpu, noise
        self.n, self.h, self.w = levels.shape
        u, make = wgpu.BufferUsage, gpu.create_buffer
        flat = np.clip(levels, 0, 255).astype("u1").ravel()
        flat = np.concatenate([flat, np.zeros(-len(flat) % 4, "u1")])
        self.job = make(size=48, usage=u.UNIFORM | u.COPY_DST)
        self.levels = gpu.create_buffer_with_data(data=flat, usage=u.STORAGE)
        self.soft = make(size=4 * self.n * self.h * self.w, usage=u.STORAGE | u.COPY_SRC)
        self.order = make(size=4 * self.n, usage=u.STORAGE | u.COPY_DST)
        self.hits = make(size=4 + HIT.itemsize * ROOM, usage=u.STORAGE | u.COPY_SRC | u.COPY_DST)
        self.shifts = None
        module = gpu.create_shader_module(code=SHADER.read_text("utf8"))
        self.pipes = {name: gpu.create_compute_pipeline(layout="auto", compute={"module": module, "entry_point": name}) for name in ("soften", "search")}
        self.round(0, THRESHOLD)
        self.run("soften", {0: self.job, 1: self.levels, 2: self.soft}, self.n)

    def round(self, speeds: int, floor: float) -> None:
        r = np.exp(-0.5 * (np.arange(4) / shipped.SIGMA) ** 2)
        star = r / (r[0] + 2 * r[1:].sum())
        self.gpu.queue.write_buffer(self.job, 0, struct.pack("<5I3f4f", self.w, self.h, self.n, speeds, ROOM, self.noise, floor, HALF, *star))

    def run(self, name: str, buffers: dict, depth: int) -> None:
        pipe = self.pipes[name]
        group = self.gpu.create_bind_group(
            layout=pipe.get_bind_group_layout(0), entries=[{"binding": i, "resource": {"buffer": b}} for i, b in buffers.items()]
        )
        encoder = self.gpu.create_command_encoder()
        work = encoder.begin_compute_pass()
        work.set_pipeline(pipe)
        work.set_bind_group(0, group)
        work.dispatch_workgroups(-(-self.w // 8), -(-self.h // 8), depth)
        work.end()
        self.gpu.queue.submit([encoder.finish()])

    def search(self, hours, dx, dy, west=WEST, south=SOUTH, floor=THRESHOLD, step=STEP) -> list[dict]:
        """Tries every speed and returns the separate tracks above `floor`, brightest first."""
        speeds = np.array([(vx, vy) for vx in grid(west, step) for vy in grid(south, step)])
        return separate(self.above(speeds, hours, dx, dy, floor), float(np.abs(hours).max()))

    def above(self, speeds: np.ndarray, hours, dx, dy, floor: float, at_once=32) -> list[tuple]:
        """Every pixel above `floor` for every one of these speeds."""
        import wgpu

        order = np.argsort(hours)
        t = np.asarray(hours)[order]
        shifts = np.stack([
            np.round(speeds[:, :1] * t + np.asarray(dx)[order]), np.round(speeds[:, 1:] * t + np.asarray(dy)[order]),
        ], -1).astype("i4")
        queue = self.gpu.queue
        queue.write_buffer(self.order, 0, order.astype("u4"))
        if self.shifts is None or self.shifts.size < 8 * self.n * at_once:
            self.shifts = self.gpu.create_buffer(size=8 * self.n * at_once, usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_DST)
        found = []
        for i in range(0, len(speeds), at_once):
            part = shifts[i : i + at_once]
            queue.write_buffer(self.shifts, 0, np.ascontiguousarray(part))
            queue.write_buffer(self.hits, 0, np.zeros(1, "u4"))
            self.round(len(part), floor)
            self.run("search", {0: self.job, 2: self.soft, 3: self.order, 4: self.shifts, 5: self.hits}, len(part))
            count = int(np.frombuffer(queue.read_buffer(self.hits, 0, 4), "u4")[0])
            if count > ROOM:  # too much light at once: the same speeds again, a few at a time
                if len(part) == 1:
                    raise RuntimeError(f"{count} hits do not fit in the list")
                found += self.above(speeds[i : i + at_once], hours, dx, dy, floor, max(1, len(part) // 4))
                continue
            if count:
                for h in np.frombuffer(queue.read_buffer(self.hits, 4, HIT.itemsize * count), HIT):
                    vx, vy = speeds[i + h["speed"]]
                    found.append((float(h["snr"]), int(h["x"]), int(h["y"]), float(vx), float(vy), float(h["first"]), float(h["second"])))
        return found


def main() -> None:
    from .stack import search

    gpu, m = device(), shipped.meta()
    if gpu is None:
        raise SystemExit("No graphics card here")
    raw = shipped.raw()
    hours, dx, dy = (np.array(m[k]) for k in ("hours", "dx", "dy"))
    print(gpu.adapter.info["device"], gpu.adapter.info["backend_type"])
    t = time.perf_counter()
    card = Card(gpu, raw + 128, m["noise"])
    first = card.search(hours, dx, dy)
    print(f"card, with the start: {time.perf_counter() - t:.2f} s")
    times = []
    for _ in range(5):
        t = time.perf_counter()
        card.search(hours, dx, dy)
        times.append(time.perf_counter() - t)
    print(f"card, once it is warm: {np.median(times):.2f} s (middle of 5)")
    t = time.perf_counter()
    second = search(shipped.photos(raw, m))
    print(f"numpy: {time.perf_counter() - t:.2f} s")
    for name, tracks in (("card", first), ("numpy", second)):
        for h in tracks:
            print(name, {k: round(v, 2) for k, v in h.items()})


if __name__ == "__main__":
    main()
