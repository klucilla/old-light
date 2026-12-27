/** Writes the words into the HTML at build time, so every page reads before any script runs. */
import { readFileSync } from 'node:fs';
import { basename, dirname, resolve } from 'node:path';
import type { Plugin } from 'vite';
import type { Content, Text } from './src/shared/types';

export const MODULES = ['planets', 'witness', 'stars', 'asteroids', 'worlds'] as const;
type Id = (typeof MODULES)[number];
const root = import.meta.dirname;
const SITE = 'https://klucilla.github.io/old-light/';
const REPO = 'https://github.com/klucilla/old-light';

export const readContent = (id: Id): Content =>
  JSON.parse(readFileSync(resolve(root, `src/scenes/${id}/content.json`), 'utf8')) as Content;

const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const both = (t: Text) => `<span data-l="en">${esc(t.en)}</span><span data-l="pt" lang="pt-BR">${esc(t.pt)}</span>`;
const LANG = `<button class="pill lang" type="button" data-action="lang"><span data-l="en" lang="pt-BR">Português</span><span data-l="pt" lang="en">English</span></button>`;

function head(title: Text, description: string, path: string): string {
  return `<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>${esc(title.en)}</title>
<meta name="description" content="${esc(description)}">
<meta property="og:title" content="${esc(title.en)}">
<meta property="og:description" content="${esc(description)}">
<meta property="og:type" content="website">
<meta property="og:url" content="${SITE}${path}">
<meta property="og:image" content="${SITE}og.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="${SITE}${path}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<meta name="theme-color" content="#130e16">
<script>(function(d){d.dataset.titleEn=${JSON.stringify(title.en)};d.dataset.titlePt=${JSON.stringify(title.pt)};try{var q=new URLSearchParams(location.search).get("lang")||localStorage.getItem("old-light-lang");if(/^pt/.test(q||""))d.lang="pt-BR"}catch(e){}})(document.documentElement)</script>
<link rel="stylesheet" href="/src/shared/site.css">`;
}

/** Star labels in the hero: which star of the Southern Cross opens which module. */
const STARS: { id: Id; left?: true; text: Text }[] = [
  { id: 'stars', left: true, text: { en: '130-year star', pt: 'Estrela de 130 anos' } },
  { id: 'witness', left: true, text: { en: 'The witness', pt: 'Testemunha' } },
  { id: 'planets', text: { en: 'Planet in doubt', pt: 'Planeta em dúvida' } },
  { id: 'asteroids', text: { en: 'Hidden asteroid', pt: 'Asteroide escondido' } },
  { id: 'worlds', text: { en: 'New crater', pt: 'Cratera nova' } },
];

function scene(id: Id, c: Content, solo: boolean): string {
  const h = solo ? 'h1' : 'h2';
  const actions = solo
    ? `<button class="pill" type="button" data-action="clip">${both({ en: 'Save video', pt: 'Salvar vídeo' })}</button>`
    : `<a class="more" href="/${id}/">${both({ en: 'Open this scene', pt: 'Abrir esta cena' })}</a>`;
  return `<section class="s m${solo ? ' solo' : ''}" id="${id}" data-scene="${id}" style="--glass:${c.glass}">
  <div class="layer old">${solo ? `<a class="brand" href="/">Old Light</a>` : ''}<div class="txt">
    <${h}>${both(c.question)}</${h}>
    ${c.lines.map((l) => `<p>${both(l)}</p>`).join('\n    ')}
    <div class="go">${actions}</div>
  </div></div>
  <div class="stage"><canvas aria-hidden="true"></canvas>${c.note ? `<p class="note">${both(c.note)}</p>` : ''}</div>
</section>`;
}

const link = (label: Text, url: string, credit?: string) =>
  `<li><a href="${esc(url)}">${both(label)}</a>${credit ? `<p class="credit" lang="en">${esc(credit)}</p>` : ''}</li>`;

function home(): string {
  const all = MODULES.map((id) => [id, readContent(id)] as const);
  const real = all.filter(([, c]) => c.kind === 'real').length;
  const about: Text =
    real === MODULES.length
      ? { en: 'Every scene uses original photos and data. Each page says where they come from and how they could be wrong.', pt: 'Todas as cenas usam fotos e dados originais. Cada página diz de onde eles vêm e como podem estar errados.' }
      : { en: 'The numbers, the dates and the places are real. A scene that carries a "drawing" or "simulation" note is made by code to show the idea. Original photos and data are taking their place, one scene at a time.', pt: 'Os números, as datas e os lugares são reais. Uma cena com o aviso "desenho" ou "simulação" é feita por código, para mostrar a ideia. As fotos e os dados originais estão entrando no lugar, uma cena por vez.' };
  return `<header class="s hero" id="top" data-scene="home">
  <div class="layer old">
    <p class="where">${both({ en: 'Southern Cross. A drawing, with the real star positions', pt: 'Cruzeiro do Sul. Desenho, com as posições reais das estrelas' })}</p>
    ${STARS.map((s, i) => `<a class="star${s.left ? ' l' : ''}" data-i="${i}" href="#${s.id}">${both(s.text)}</a>`).join('\n    ')}
    <h1 class="pair"><span>Old</span> <span>Light</span></h1>
    <p class="pair line"><span>${both({ en: 'The light is old.', pt: 'A luz é antiga.' })}</span> <span>${both({ en: 'The discovery is new.', pt: 'A descoberta é nova.' })}</span></p>
    <p class="pair hint"><span>${both({ en: 'Drag', pt: 'Arraste' })}</span> <span>${both({ en: 'the light', pt: 'a luz' })}</span></p>
  </div>
  <div class="stage"><canvas aria-hidden="true"></canvas></div>
  ${LANG}
</header>
<main>
${all.map(([id, c]) => scene(id, c, false)).join('\n')}
</main>
<footer>
  <div>
    <h2>${both({ en: 'What is real on this page', pt: 'O que é real nesta página' })}</h2>
    <p>${both(about)}</p>
    <p>${both({ en: 'What we find is a candidate or a possible error, until other people confirm it.', pt: 'O que achamos é um candidato ou um possível erro, até que outras pessoas confirmem.' })}</p>
  </div>
  <ul>
    ${all.map(([, c]) => link(c.sources[0]!.label, c.sources[0]!.url)).join('\n    ')}
    ${link({ en: 'Code and data on GitHub', pt: 'Código e dados no GitHub' }, REPO)}
  </ul>
</footer>`;
}

function modulePage(id: Id): string {
  const c = readContent(id);
  const table = (t: NonNullable<Content['details']>[number]['table']) =>
    t ? `<table><thead><tr>${t.head.map((x) => `<th scope="col">${both(x)}</th>`).join('')}</tr></thead><tbody>${t.rows.map((r) => `<tr>${r.map((x) => `<td>${both(x)}</td>`).join('')}</tr>`).join('')}</tbody></table>` : '';
  return `<main>
${scene(id, c, true)}
${LANG}
<div class="facts">
  ${(c.details ?? []).map((d) => `<section><h2>${both(d.title)}</h2>${d.text.map((x) => `<p>${both(x)}</p>`).join('')}${table(d.table)}</section>`).join('\n  ')}
  <section><h2>${both({ en: 'What is real here', pt: 'O que é real aqui' })}</h2><p>${both(c.real)}</p></section>
  <section><h2>${both({ en: 'How this could be wrong', pt: 'Como isto pode estar errado' })}</h2><ul>${c.limits.map((x) => `<li>${both(x)}</li>`).join('')}</ul></section>
  <section><h2>${both({ en: 'Sources', pt: 'Fontes' })}</h2><ul>${c.sources.map((s) => link(s.label, s.url, s.credit)).join('')}</ul></section>
</div>
</main>
<footer>
  <div><h2>${both({ en: 'The other scenes', pt: 'As outras cenas' })}</h2><p>Old light. New discoveries.</p></div>
  <ul>
    ${MODULES.filter((m) => m !== id).map((m) => link(readContent(m).question, `/${m}/`)).join('\n    ')}
    ${link({ en: 'Code and data on GitHub', pt: 'Código e dados no GitHub' }, REPO)}
  </ul>
</footer>`;
}

export function pages(): Plugin {
  let base = '/';
  return {
    name: 'old-light-pages',
    configResolved(config) {
      base = config.base;
    },
    configureServer(server) {
      server.watcher.on('change', (file) => {
        if (basename(file) === 'content.json') server.ws.send({ type: 'full-reload' });
      });
    },
    transformIndexHtml: {
      order: 'pre',
      handler(html, { filename }) {
        const dir = basename(dirname(filename)) as Id;
        const id = MODULES.includes(dir) ? dir : null;
        const c = id && readContent(id);
        const title: Text = c
          ? { en: `${c.question.en} | Old Light`, pt: `${c.question.pt} | Old Light` }
          : { en: 'Old Light. New discoveries.', pt: 'Old Light. Luz antiga, descobertas novas.' };
        const description = c ? c.lines[0]!.en : 'Five scenes that look for new things in photos and data that already exist. Drag the light: old on the left, new on the right.';
        const body = (id ? modulePage(id) : home()).replace(/href="\/(?!\/)/g, `href="${base}`);
        return html.replace('<!--head-->', () => head(title, description, id ? `${id}/` : '')).replace('<!--body-->', () => body);
      },
    },
  };
}
