/** "The night that opened today": the sky as a glass plate, and each photo of that night opens a window in it, in the order the telescope took them. */
import type { Text } from '../shared/types';
import { both, dayName, dayFull, esc } from './story.ts';

export interface Night {
  /** The day the photos opened to everybody, 60 days after the night. */
  opened: string;
  night: string;
  camera: string;
  photos: number;
  /** Four corners of each window, on the round map: the pole in the middle, the edge at 1. */
  windows: [number, number][][];
  /** Minutes after midnight, UTC, and which window. */
  shots: [number, number][];
  /** The supernovas inside those photos that the telescope only noticed afterwards. */
  later: { name: string; type: string; at: [number, number]; days: number }[];
}

const ZTF = 'Based on observations obtained with the Samuel Oschin Telescope 48-inch and the 60-inch Telescope at the Palomar Observatory as part of the Zwicky Transient Facility project. ZTF is supported by the National Science Foundation under Grants No. AST-1440341 and AST-2034437 and a collaboration including current partners Caltech, IPAC, the Oskar Klein Center at Stockholm University, the University of Maryland, University of California, Berkeley , the University of Wisconsin at Milwaukee, University of Warwick, Ruhr University, Cornell University, Northwestern University and Drexel University. Operations are conducted by COO, IPAC, and UW.';
const TWOMASS = 'This publication makes use of data products from the Two Micron All Sky Survey, which is a joint project of the University of Massachusetts and the Infrared Processing and Analysis Center/California Institute of Technology, funded by the National Aeronautics and Space Administration and the National Science Foundation.';

/** The browser shows one of the two: the day that the photos opened is only sometimes today. */
function title(n: Night): string {
  const opened = dayName(n.opened);
  return `<span class="is-today">${both({ en: 'The night that opened today', pt: 'A noite que se abriu hoje' })}</span><span class="not-today">${both({ en: `The night that opened on ${opened.en}`, pt: `A noite que se abriu em ${opened.pt}` })}</span>`;
}

/** The night as one small link: the same round glass, with its windows open. */
export function nightLink(n: Night): string {
  const xy = ([x, y]: [number, number]) => `${x.toFixed(3)} ${y.toFixed(3)}`;
  return `<li><a href="/today/#${n.opened}/night"><span class="thumb"><svg viewBox="-1 -1 2 2" aria-hidden="true"><circle r=".985"/><path d="${n.windows.map((w) => `M${w.map(xy).join('L')}Z`).join('')}"/>${n.later.map((s) => `<circle class="lit" cx="${s.at[0].toFixed(3)}" cy="${s.at[1].toFixed(3)}" r=".034"/>`).join('')}</svg></span><span class="of" data-day="${n.opened}">${title(n)}</span><b>${both({ en: `${n.photos} photos of the sky stayed closed for 60 days. What is in them?`, pt: `${n.photos} fotos do céu ficaram 60 dias fechadas. O que existe nelas?` })}</b></a></li>`;
}

export function nightHtml(n: Night): string {
  const night = dayName(n.night), full = dayFull(n.night);
  const many = n.later.length;
  const days = n.later.map((s) => s.days);
  const stars: Text = many
    ? { en: `At the ${many} lit points a star exploded. This telescope only noticed days later.`, pt: `Nos ${many} pontos acesos uma estrela explodiu. Este telescópio só notou dias depois.` }
    : { en: 'No star that exploded later is in these photos, as far as the lists say.', pt: 'Pelas listas, nenhuma estrela que explodiu depois está nestas fotos.' };
  return `<section class="open-night" id="today-night" aria-labelledby="night-title">
  <div class="map"><canvas role="img" data-en="${esc(`The round sky as a glass plate, with ${n.windows.length} dark windows where the telescope took photos on the night of ${night.en}.`)}" data-pt="${esc(`O céu redondo como uma chapa de vidro, com ${n.windows.length} janelas escuras onde o telescópio fotografou na noite de ${night.pt}.`)}"></canvas>
    <p class="clock" aria-hidden="true"></p></div>
  <div class="words">
    <h2 id="night-title" data-day="${n.opened}">${title(n)}</h2>
    <p>${both({ en: `On ${night.en}, a telescope in California took ${n.photos} photos. They stayed closed for 60 days.`, pt: `Em ${night.pt}, um telescópio na Califórnia tirou ${n.photos} fotos. Elas ficaram 60 dias fechadas.` })}</p>
    <p>${both(stars)}</p>
    <p class="q">${both(many ? { en: 'Which one was already shining that night?', pt: 'Qual delas já brilhava naquela noite?' } : { en: 'What else is in them?', pt: 'O que mais existe nelas?' })}</p>
    <p class="tags"><span class="tag">${both({ en: 'we have not looked yet', pt: 'nós ainda não olhamos' })}</span><button class="pill" type="button" data-action="how">${both({ en: 'How do we know?', pt: 'Como sabemos?' })}</button></p>
    <p class="small">${both({ en: 'The background is a map from other photos, of 1997 to 2001. The windows and their order are real.', pt: 'O fundo é um mapa feito com outras fotos, de 1997 a 2001. As janelas e a ordem delas são reais.' })}</p>
  </div>
  <dialog class="how" aria-labelledby="night-how"><div class="sheet">
    <button class="pill close" type="button" data-action="close">${both({ en: 'Close', pt: 'Fechar' })}</button>
    <h2 id="night-how">${both({ en: 'How do we know?', pt: 'Como sabemos?' })}</h2>
    <p>${both({ en: `The ${n.camera} survey photographs the northern sky every clear night. Each photo of its public part opens to everybody 60 days later. This is the night of ${full.en}, in universal time.`, pt: `O projeto ${n.camera} fotografa o céu do norte em toda noite limpa. Cada foto da parte pública se abre para todos 60 dias depois. Esta é a noite de ${full.pt}, no horário universal.` })}</p>
    <p>${both({ en: 'The map shows the sky down to what can be seen from California, with the north celestial pole in the middle. The glass is a negative. A window is one photo, or several of the same place. It has the size and the place of the real photo, without the small gaps between the pieces of the camera.', pt: 'O mapa mostra o céu até onde dá para ver da Califórnia, com o polo norte do céu no meio. O vidro é um negativo. Uma janela é uma foto, ou várias do mesmo lugar. Ela tem o tamanho e o lugar da foto real, sem os pequenos vãos entre as peças da câmera.' })}</p>
    ${many ? `<p>${both({ en: `The lit points are supernovas of the Bright Transient Survey list. Their place is in the photos of that night, and the first alert of ${n.camera} about them came after it, ${Math.min(...days)} to ${Math.max(...days)} days later. Another telescope may have seen some of them before. Many had not appeared yet on that night. A program made this list, and nobody opened the photos for it.`, pt: `Os pontos acesos são supernovas da lista do Bright Transient Survey. O lugar delas está nas fotos daquela noite, e o primeiro alerta do ${n.camera} sobre elas veio depois, de ${Math.min(...days)} a ${Math.max(...days)} dias mais tarde. Outro telescópio pode ter visto algumas antes. Muitas ainda não tinham aparecido naquela noite. Um programa fez esta lista, e ninguém abriu as fotos para isso.` })}</p>
    <h3>${both({ en: 'The supernovas', pt: 'As supernovas' })}</h3>
    <ul class="names">${n.later.map((s) => `<li><a href="https://www.wis-tns.org/object/${esc(s.name.replace(/^(SN|AT) ?/, ''))}">${esc(s.name.replace(/^(SN|AT) ?/, '$1 '))}</a> ${both({ en: s.days === 1 ? '1 day' : `${s.days} days`, pt: s.days === 1 ? '1 dia' : `${s.days} dias` })}</li>`).join('')}</ul>` : ''}
    <h3>${both({ en: 'Sources', pt: 'Fontes' })}</h3>
    <ul><li><a href="https://irsa.ipac.caltech.edu/Missions/ztf.html">${both({ en: 'The photos of ZTF, at IRSA', pt: 'As fotos do ZTF, no IRSA' })}</a><p class="credit" lang="en">${esc(ZTF)}</p></li>
    <li><a href="https://sites.astro.caltech.edu/ztf/bts/bts.php">Bright Transient Survey</a><p class="credit" lang="en">Fremling et al. 2020, Perley et al. 2020</p></li>
    <li><a href="https://alerce.online/">${both({ en: 'ALeRCE, for the date of the first alert', pt: 'ALeRCE, para a data do primeiro alerta' })}</a><p class="credit" lang="en">Förster et al. 2021</p></li>
    <li><a href="https://irsa.ipac.caltech.edu/Missions/2mass.html">${both({ en: 'The map: 2MASS, drawn by CDS, Strasbourg', pt: 'O mapa: 2MASS, montado pelo CDS, em Estrasburgo' })}</a><p class="credit" lang="en">${esc(TWOMASS)}</p></li></ul>
  </div></dialog>
  <script type="application/json">${JSON.stringify({ windows: n.windows, shots: n.shots, later: n.later.map((s) => s.at), night: n.night }).replace(/</g, '\\u003c')}</script>
</section>`;
}

/** The whole night in this many seconds, and then a rest before it starts again. */
const RUN = 13, REST = 9;

type Map = Pick<Night, 'windows' | 'shots' | 'night'> & { later: [number, number][] };

/** Which photos are open at a moment of the scene, from 0 to 1. */
export function openAt(shots: Night['shots'], part: number): number {
  const from = shots[0]![0], to = shots.at(-1)![0];
  const minute = from + (to - from) * Math.min(1, Math.max(0, part));
  let n = 0;
  while (n < shots.length && shots[n]![0] <= minute) n++;
  return part >= 1 ? shots.length : n;
}
export const inside = ([x, y]: [number, number], w: [number, number][]) =>
  w.reduce((yes, [x1, y1], i) => {
    const [x2, y2] = w[(i + 3) % 4]!;
    return y1 > y !== y2 > y && x < ((x2 - x1) * (y - y1)) / (y2 - y1) + x1 ? !yes : yes;
  }, false);

/** Draws the night inside `section`. It works only while somebody can see it. */
export async function initNight(section: HTMLElement, still: boolean): Promise<void> {
  const canvas = section.querySelector('canvas')!, clock = section.querySelector<HTMLElement>('.clock')!;
  const data = JSON.parse(section.querySelector('script[type="application/json"]')!.textContent!) as Map;
  const sky = new Image();
  sky.src = `${import.meta.env.BASE_URL}today/sky.webp`;
  await sky.decode();
  const g = canvas.getContext('2d')!;
  const layer = () => Object.assign(document.createElement('canvas'), { width: canvas.width, height: canvas.height });
  /** For each point, the photo that first shows its place. */
  const found = data.later.map((at) => data.shots.findIndex(([, w]) => inside(at, data.windows[w]!)));
  const local = { en: 'en-US', pt: 'pt-BR' } as const;
  const time = (minute: number) => {
    const at = new Date(Date.parse(`${data.night}T00:00:00Z`) + minute * 60_000);
    const say = (l: 'en' | 'pt') => new Intl.DateTimeFormat(local[l], { hour: 'numeric', minute: '2-digit', timeZone: 'America/Los_Angeles' }).format(at);
    return both({ en: `${say('en')} in California`, pt: `${say('pt')} na Califórnia` });
  };

  let glass: HTMLCanvasElement, open: HTMLCanvasElement, R = 0, drawn = 0, start = 0, frame = 0, last = '';
  const path = (c: CanvasRenderingContext2D, w: number) => {
    c.beginPath();
    for (const [x, y] of data.windows[w]!) c.lineTo(R + x * R, R + y * R);
    c.closePath();
  };
  function size(): void {
    const px = Math.round(canvas.clientWidth * Math.min(2, devicePixelRatio));
    if (!px || px === canvas.width) return;
    canvas.width = canvas.height = px;
    R = px / 2;
    glass = layer();
    const c = glass.getContext('2d')!;
    c.beginPath();
    c.arc(R, R, R - 1, 0, 7);
    c.clip();
    c.drawImage(sky, 0, 0, px, px);
    for (const [how, colour] of [['difference', '#fff'], ['saturation', '#808080'], ['multiply', '#dfe0da']] as const) {
      c.globalCompositeOperation = how;
      c.fillStyle = colour;
      c.fillRect(0, 0, px, px);
    }
    open = layer();
    drawn = 0;
  }
  function draw(now: number): void {
    const t = still ? RUN + 1 : (now - start) / 1000;
    if (t > RUN + REST) (start = now), (drawn = 0), open.getContext('2d')!.clearRect(0, 0, canvas.width, canvas.height);
    const n = openAt(data.shots, t / RUN), c = open.getContext('2d')!;
    for (; drawn < n; drawn++) {
      c.save();
      path(c, data.shots[drawn]![1]);
      c.clip();
      c.drawImage(sky, 0, 0, canvas.width, canvas.height);
      c.restore();
    }
    g.clearRect(0, 0, canvas.width, canvas.height);
    g.drawImage(glass, 0, 0);
    g.drawImage(open, 0, 0);
    const line = Math.max(1, R / 330);
    if (t < RUN + 0.5)
      for (let i = Math.max(0, n - 14); i < n; i++) {
        const age = (n - 1 - i) / 14;
        path(g, data.shots[i]![1]);
        g.fillStyle = `rgba(255,246,230,${(0.75 * (1 - age) ** 2).toFixed(3)})`;
        g.fill();
      }
    g.globalCompositeOperation = 'lighter';
    data.later.forEach(([x, y], i) => {
      const first = found[i]!;
      if (first < 0 || first >= n) return;
      const beat = still ? 0.5 : 0.5 + 0.5 * Math.sin(t * 2.4 + i * 1.7);
      const r = Math.max(R * (0.0075 + 0.0035 * beat), 2.2), [px, py] = [R + x * R, R + y * R];
      const glow = g.createRadialGradient(px, py, 0, px, py, r * 3);
      glow.addColorStop(0, 'rgba(255,244,214,1)');
      glow.addColorStop(0.3, 'rgba(255,206,120,.85)');
      glow.addColorStop(1, 'rgba(255,170,70,0)');
      g.fillStyle = glow;
      g.fillRect(px - r * 3, py - r * 3, r * 6, r * 6);
    });
    g.globalCompositeOperation = 'source-over';
    g.lineWidth = line;
    g.strokeStyle = '#26366e';
    g.beginPath();
    g.arc(R, R, R - line, 0, 7);
    g.stroke();
    const words = time(data.shots[Math.max(0, n - 1)]![0]);
    if (words !== last) clock.innerHTML = last = words;
  }
  const loop = (now: number) => (draw(now), (frame = requestAnimationFrame(loop)));
  const wake = (on: boolean) => {
    cancelAnimationFrame(frame);
    if (!on) return;
    size();
    if (still) return draw(0);
    start = performance.now();
    drawn = 0;
    open.getContext('2d')!.clearRect(0, 0, canvas.width, canvas.height);
    frame = requestAnimationFrame(loop);
  };
  let seen = false;
  new IntersectionObserver(([e]) => wake((seen = e!.isIntersecting)), { threshold: 0.15 }).observe(canvas);
  new ResizeObserver(() => seen && (size(), still && draw(0))).observe(canvas);
}
