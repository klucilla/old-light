"""Place and speed of one faint moving dot, to a fraction of a pixel, from all the photos at once.

Slides a small star over the photos and lets place, speed and brightness settle where they fit best.
"""

import numpy as np


def fit(cube, noise, hours, dx, dy, x, y, vx, vy, sigma=0.8, box=4, rounds=12):
    """Returns (brightness, x, y, vx, vy) and their errors. `noise` is per photo and pixel, in the units of `cube`."""
    p = np.array([0.0, x, y, vx, vy])
    grid = np.mgrid[-box : box + 1, -box : box + 1]
    height, width = cube.shape[1:]
    for _ in range(rounds):
        normal, right = np.zeros((5, 5)), np.zeros(5)
        for k, t in enumerate(hours):
            px, py = p[1] + p[3] * t + dx[k], p[2] + p[4] * t + dy[k]
            yy, xx = grid[0] + round(py), grid[1] + round(px)
            if yy.min() < 0 or xx.min() < 0 or yy.max() >= height or xx.max() >= width:
                continue
            u, v = xx - px, yy - py
            star = np.exp(-(u**2 + v**2) / (2 * sigma**2)) / (2 * np.pi * sigma**2)
            flux = p[0]
            slope = np.stack([star, flux * star * u / sigma**2, flux * star * v / sigma**2])
            slope = np.concatenate([slope, slope[1:] * t]).reshape(5, -1)
            w = 1 / noise[k, yy, xx].ravel() ** 2
            normal += (slope * w) @ slope.T
            right += (slope * w) @ (cube[k, yy, xx] - flux * star).ravel()
        if p[0] == 0:  # brightness first, then all five together
            p[0] = right[0] / normal[0, 0]
            continue
        step = np.linalg.solve(normal, right)
        p += np.clip(step, [-np.inf, -1, -1, -1, -1], [np.inf, 1, 1, 1, 1])
        if np.abs(step[1:]).max() < 1e-4:
            break
    return p, np.sqrt(np.diag(np.linalg.inv(normal)))
