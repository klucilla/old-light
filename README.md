<p align="center">
  <a href="https://klucilla.github.io/old-light/"><img src="docs/media/hero.webp" width="100%" alt="A band of light sweeps over the Southern Cross. On one side it is an old glass plate with black stars, on the other a dark sky full of color."></a>
</p>

# Old Light

**Old light. New discoveries.** Old photos and public data still hold things nobody has noticed. Drag the band of light: the old record is on the left, what we can see in it today is on the right.

### [Open the site](https://klucilla.github.io/old-light/)

It runs in any browser, on a phone or a computer, in English and Portuguese.

<table>
  <tr>
    <td width="33%" align="center"><a href="https://klucilla.github.io/old-light/planets/"><img src="docs/media/planets.webp" alt="A dark planet turns bright"></a><br><b>Planets</b><br>Is this planet really in the dark?</td>
    <td width="33%" align="center"><a href="https://klucilla.github.io/old-light/witness/"><img src="docs/media/witness.webp" alt="A new star appears in a spiral galaxy"></a><br><b>Witness</b><br>Who photographed the explosion without knowing?</td>
    <td width="33%" align="center"><a href="https://klucilla.github.io/old-light/stars/"><img src="docs/media/stars.webp" alt="A star flares up in 1946"></a><br><b>Stars</b><br>What has this star done in 130 years?</td>
  </tr>
  <tr>
    <td align="center"><a href="https://klucilla.github.io/old-light/asteroids/"><img src="docs/media/asteroids.webp" alt="An asteroid comes out of the noise"></a><br><b>Asteroids</b><br>Is there an asteroid in this noise?</td>
    <td align="center"><a href="https://klucilla.github.io/old-light/worlds/"><img src="docs/media/worlds.webp" alt="A fresh crater shows up on the Moon"></a><br><b>Worlds</b><br>What has changed here since 1971?</td>
    <td align="center">For now, four of these are drawings and one is a simulation. Each one says so on screen until real data takes its place.</td>
  </tr>
</table>

## What counts as a finding

Anything found here is a **candidate** or a **possible error**, never a confirmed discovery. Each one gets a small file in [`claims/`](claims/) with the data, the method and a way to check it. A module has to find things that are already known before it may look for new ones.

## Run it

You need Node 24.

```sh
cd site
npm ci
npm run dev
```

Then open http://localhost:5170/old-light/.

| Folder | What is in it |
| --- | --- |
| [`site/`](site/) | The site. Vite, TypeScript, Canvas and Three.js, with no server behind it |
| [`modules/`](modules/) | The Python that prepares the data of each scene, run with [uv](https://docs.astral.sh/uv/) |
| [`claims/`](claims/) | One file per finding |
| [`docs/`](docs/) | The plan of each module and [where each one stands](docs/status.md) |

Each scene is one function that draws an old side and a new side. The contract is in [`site/src/shared/types.ts`](site/src/shared/types.ts).

## License

[Apache 2.0](LICENSE) for the code. Data and photos keep the license of their source, linked on each page.
