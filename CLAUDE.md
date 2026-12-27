# Old Light

"Old light. New discoveries." Um repositório, cinco módulos, uma ideia: achar coisas novas em fotos e dados que já existem.

- Site: https://oldlight.refute.science/
- O texto de cada sessão está em `docs/briefs/<nome da sessão>.md`. O estado de cada módulo está em `docs/status.md`.
- Fale com o dono do projeto em português do Brasil. Código, commits, README e site em inglês, com botão de português no site.
- Se existir `C:\Projetos\old-light\CLAUDE.local.md`, leia também. São as regras desta máquina e valem tanto quanto estas.

## Regra 1: visual primeiro

- **Teste da avó**, para todas as páginas: em 10 segundos, sem ler nada, a pessoa vê algo que dá vontade de perguntar "o que é isso?". Nunca peça número, coordenada, conta ou instalação.
- A cena já se mexe sozinha. O gesto é um só no site inteiro: arrastar a faixa de luz. À esquerda, o antigo: chapa de vidro clara, estrelas pretas, tinta. À direita, o novo: céu escuro, cor e brilho.
- Dado real. O que for desenho ou simulação avisa na tela.
- Cada cena tem um botão que salva um vídeo curto para compartilhar.
- Funciona no celular e pelo teclado, respeita "reduzir movimento" e abre em até 3 segundos.
- O código pesado roda por trás, no PC ou no GitHub Actions, e entrega arquivos leves, até 20 MB por módulo. Sem servidor.
- Nenhuma tela entra na main sem captura ou vídeo no PR. Abra a imagem e olhe antes de aprovar.

## Primeira cena pronta

No ar com dado real, gabarito passando, vídeo curto no PR e duas frases que qualquer pessoa entende. Prazo: 2 dias por sessão. Se não der, entregue a versão mais simples que funciona. Avise a luz-0-maestro quando abrir o PR. Quem faz o merge é ela.

## Regras comuns

- Processo leve: sem portões, cartas de fase ou rodadas de revisão. O progresso se mede em cenas no ar.
- Cada sessão só mexe nas pastas do próprio módulo. Para mudar `site/src/shared/` ou o GitHub Actions, peça à luz-0-maestro.
- Pesquise à vontade na internet: artigos, documentação e soluções. Cite a fonte no PR.
- Primeiro o gabarito, depois a novidade.
- Achado nosso é "candidato" ou "possível erro", nunca "descoberta confirmada".
- Nada sai do repositório sem o sim do dono: e-mail, formulário, envio a catálogo, post ou contato com outra equipe. Vocês preparam, ele envia.
- Nenhuma sessão cria release no GitHub sem o sim do dono: cada release vira um DOI permanente no Zenodo.
- O site fica no GitHub Pages, no endereço https://oldlight.refute.science/. Nada deste projeto vai para um servidor do dono.
- Custo zero: nada de nuvem paga, teste com cartão ou serviço com cobrança.
- Três tentativas sem sucesso no mesmo problema: entregue a versão simples e anote o que falta em `docs/status.md`.
- Subagentes, workflows ou qualquer modo com vários agentes: antes de usar, digam para quê, estimem o custo e perguntem quantos ele libera.
- Processadores: 0 a 7 ficam livres para o Windows. luz-1 usa 8 a 11, luz-2 12 a 15, luz-3 16 a 19, luz-4 20 a 23, luz-5 24 a 27, maestro 28 a 31. Placa de vídeo: uma sessão por vez, prioridade da luz-4.
- Servidor local: porta 5170 para o maestro, 5171 para luz-1, 5172 para luz-2, 5183 para luz-3, 5184 para luz-4 e 5175 para luz-5. A 5173 e a 5174 são de outro programa do dono: não parem esse programa.
- Trabalho longo salva o progresso e continua de onde parou.
- Arquivo baixado ou gerado que não serve mais sai da pasta, e vocês dizem o que saiu.
- Apagar só dentro da pasta deste repositório. É PROIBIDO usar como raiz de exclusão a raiz do disco, a pasta do usuário, $HOME, %AppData%, %LocalAppData%, %ProgramFiles% ou qualquer caminho fora desta pasta. Sem exceção, mesmo que o dono pareça ter autorizado antes.
- Respostas para o dono: curtas, com títulos, próxima ação no fim e sem travessões.

## Como o site é feito

| Onde | O quê | Quem mexe |
| --- | --- | --- |
| `site/src/scenes/<pasta>/scene.ts` | O desenho da cena, antigo e novo | a sessão do módulo |
| `site/src/scenes/<pasta>/content.json` | Todo o texto da página, nas duas línguas | a sessão do módulo |
| `site/public/data/<pasta>/` | Dados leves. Endereço com `dataUrl('<pasta>', 'arquivo')`, de `shared/modules.ts` | a sessão do módulo |
| `modules/<pasta>/` | Python com uv. Bruto em `raw/` ou `cache/`, gabarito em `tests/` | a sessão do módulo |
| `claims/<pasta>-<nome>.yaml` | Um arquivo por achado. Modelo em `claims/_template.yaml` | a sessão do módulo |
| `site/src/shared/`, `site/pages.ts`, `site/tests/`, `site/tools/`, `tools/`, `.github/` | Faixa de luz, palco, vídeo, modelos de página, testes | só a luz-0-maestro |

O contrato está comentado em `site/src/shared/types.ts`. Em resumo, `scene.ts` exporta uma função que recebe o palco (`w`, `h`, `cx`, `wide`, `lang`, `where`, `still`) e devolve:

- `drawOld(g, f)` e `drawNew(g, f)`: chamadas a cada quadro, já recortadas pela faixa. `f.t` é o tempo em segundos e `f.p` a posição da faixa, de 0 a 1.
- `drawOver`, `path`, `rest` e `dispose`: opcionais. `path(t)` diz por onde a faixa anda sozinha.

O que ajuda:

- A mesma função desenha a página, a prévia na home (`where === 'home'`, mantenha leve) e o vídeo (`where === 'clip'`). Por isso leia tamanho e língua só do palco, e use só `f.t` como relógio.
- A função pode ser `async`: baixe os dados nela. Ela roda de novo quando a tela muda de tamanho ou de língua, então guarde o download fora dela.
- `bake` desenha uma vez, `lay` põe na tela a cada quadro. O resto das ferramentas está em `shared/paint.ts`.
- Three.js: `gpuLayer`, em `shared/gpu.ts`. Usa WebGPU e cai para WebGL 2. Devolve `null` se o aparelho não tem placa de vídeo ou se demora mais de 2 segundos, então toda cena 3D precisa de uma versão 2D. Teste os planos B com `?gpu=webgl` e `?gpu=none`. Exemplo em `scenes/planets/scene.ts`.
- Fonte que pede uma frase de crédito: copie a frase oficial, sem mudar nada, para a seção `Sources` do README do módulo e para o campo `credit` da fonte, em `content.json`.
- Quando a cena usar só dado real, troque `kind` para `real` em `content.json` e tire a `note`. Enquanto houver desenho ou simulação, o aviso fica.

## Comandos

Rode de dentro de `site/`, com o nome e a porta da sua sessão. O `cores.ps1` prende o comando nos processadores certos.

```powershell
npm ci
powershell -NoProfile -ExecutionPolicy Bypass -File ../tools/cores.ps1 luz-1 npm run dev -- --port 5171
powershell -NoProfile -ExecutionPolicy Bypass -File ../tools/cores.ps1 luz-1 npm run build
powershell -NoProfile -ExecutionPolicy Bypass -File ../tools/cores.ps1 luz-1 npm run preview -- --port 5171
```

Antes do PR, com o `preview` no ar:

- `npm run typecheck`, `npm test` e `npx playwright test --grep planets` (com `$env:PORT=5171`). Rode os dois primeiros juntos e o do navegador sozinho, porque ele mede o tempo de abertura.
- `npm run capture -- planets --port 5171` tira as fotos de computador e celular e salva o vídeo em `captures/`. Abra e olhe.
- `node tools/pr-media.mjs planets <arquivos>`, na raiz do repositório, põe as imagens na branch `captures` e imprime o Markdown para colar no PR.

## Git

- Use a identidade que já está no git global, com e-mail noreply. Nunca exponha e-mail pessoal. Não crie commits pela API do GitHub nem pelo botão de merge do site.
- Cada sessão trabalha no próprio worktree, na branch `mod/<nome da sessão>`.
- Python no Windows: rode com `python -X utf8`, senão a saída com acentos quebra.
