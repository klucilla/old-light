# Vitrine diária: o robô e as cinco histórias

Todo dia, cada projeto coleta sozinho e conta uma história nova em três fotos com data: **antes, depois, agora**. A ordem do dono está em [next-phase.md](next-phase.md), em "Vitrine diária". Este arquivo é o contrato entre o robô, que é da luz-0-maestro, e o coletor de cada módulo.

## O que o robô faz

- Roda no GitHub Actions, só com código: `.github/workflows/daily.yml` e `tools/daily/robot.py`. Sem IA, sem custo e sem chave nova.
- Tenta várias vezes por dia, e de novo depois de cada atualização do site, porque o GitHub atrasa ou perde horários marcados. O projeto que já contou a história de hoje olha a fonte de novo depois de 5 horas, e é essa hora que o site mostra em "Atualizado há 2 horas". São no máximo uma novidade por dia e projeto: o que aparecer depois sai no dia seguinte. Só a história do acervo cede o lugar no mesmo dia.
- Tem um relógio próprio, `.github/workflows/clock.yml`, explicado abaixo.
- Cada projeto roda separado, com o próprio limite de tempo. Se uma fonte cair, as outras quatro saem.
- Confere cada história antes de publicar. A que não passar fica fora, e o site continua com a última, com a data dela.
- Guarda as tabelas e as histórias na branch `daily`, com histórico, e as fotos na branch `daily-photos`, sempre em um commit só, reescrito. Nada disso entra na `main`. **Só os robôs escrevem nessas duas:** este, e, na `daily`, também o da semana e o do rascunho ([rhythm.md](rhythm.md)).
- As fotos do acervo de Planetas e Estrelas ficam fora do arquivo do release, porque têm dono ([DATA.md](../DATA.md)). As de Mundos entram.
- As fotos guardadas somam no máximo 200 MB. Quando passar disso, saem as fotos dos dias mais antigos. O texto, as datas e os links desses dias ficam.

As fontes já provadas de dentro do GitHub estão em `tools/daily/probe.py`. Fonte nova entra lá primeiro, e o coletor só é escrito depois que ela responder.

## O relógio

O agendador do GitHub (`schedule`) não disparou nenhuma vez no primeiro dia: até as 15h40 UTC de 28/12/2026 venceram três horários (09h23, 14h13 e 14h27), sem aviso na página de estado deles. As linhas de `cron` continuam nos arquivos, para o dia em que ele acordar.

Por isso o robô tem um relógio feito só com peças do GitHub, sem chave nova, sem custo e sem depender do PC do dono:

1. Uma rodada de `clock.yml` espera 3 horas no ambiente `clock`. A espera não ocupa máquina e [não conta como uso](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments#wait-timer).
2. Quando a espera acaba, ela primeiro deixa a próxima esperando e só depois acorda o `daily` e o `catalog-diary`.
3. Se o relógio parar, a próxima atualização do site ou o próximo `cron` dá corda de novo. Se dois rodarem por engano, só o mais novo deixa sucessor, e volta a ser um.

A espera é um ajuste do repositório, e não um arquivo. Para criar de novo ou mudar o intervalo, em minutos:

```powershell
gh api -X PUT repos/klucilla/old-light/environments/clock -F wait_timer=180
```

O intervalo tem de ficar abaixo de 4 horas: a história do acervo só entra entre 20h e meia-noite UTC. Para parar tudo, cancele a rodada que está esperando e desligue o workflow: `gh workflow disable clock.yml`.

Cada coleta diz no commit da branch `daily` quem acordou o robô: `clock`, `schedule`, `workflow_run` (o site mudou) ou `workflow_dispatch` (uma pessoa).

## A noite que se abriu hoje

É a única coleta do próprio robô: `tools/daily/night.py`. Toda tarde, ele pega no IRSA a lista das fotos do ZTF que se abriram, na ordem em que foram tiradas, e cruza com as supernovas do Bright Transient Survey que estão dentro delas e que o ZTF só notou depois. O resultado fica em `nights/<noite>.json`, na branch `daily`, e o site desenha.

- Só listas. Nenhuma foto é aberta, e a página diz "nós ainda não olhamos". Abrir as fotos é trabalho da Testemunha.
- Noite sem foto nenhuma: ele volta até seis noites, e a página mostra a data certa.
- Quem trocar o ZTF por outro levantamento mexe só na classe `Camera`.

## O coletor de cada módulo

É um arquivo, `modules/<pasta>/<pasta>/daily.py`. O robô roda assim, de dentro de `modules/<pasta>/`:

```
uv run --locked python -X utf8 -m <pasta>.daily --day 2026-12-29 --state <pasta com o que ele guardou> --out <pasta vazia>
```

- `--day`: o dia da coleta, em UTC.
- `--state`: o que o coletor guardou nos outros dias. Ele lê e escreve aqui: tabelas leves, em CSV ou JSON, até 5 MB. É a única memória dele.
- `--out`: aqui ele deixa `story.json` e as fotos.

Como ele termina:

| Código | Quer dizer | O que o robô faz |
| --- | --- | --- |
| 0 | Há uma história nova em `--out` | Confere e publica. Guarda `--state` junto com ela |
| 3 | Deu tudo certo, mas ainda não há novidade | Guarda `--state` e tenta de novo mais tarde |
| outro | Não deu. A última linha da saída diz por quê, em uma frase | Joga fora as mudanças em `--state` e tenta de novo mais tarde |

**O coletor nunca escolhe história velha.** Depois das 20 h UTC, se o projeto ainda não saiu, o robô pega a próxima do acervo e põe a etiqueta "do acervo".

Regras:

- Até 10 minutos. No máximo **2 conexões por site**, com pausa entre os pedidos, e `User-Agent` com o endereço do projeto e sem e-mail.
- Testes em `modules/<pasta>/tests/`, com respostas pequenas guardadas. O teste não usa a internet.
- Repetir o mesmo dia com o mesmo `--state` dá a mesma história.
- **Procurar algo novo é caçada.** O coletor que usa a etiqueta `lead` tem antes um arquivo em `modules/<pasta>/hunts/` com a regra, o corte e o alarme falso medido, com commit antes da primeira busca. O robô não mexe no placar nem em `claims/`. A busca de todo dia, que roda depois das histórias, tem contrato próprio: [daily-search.md](daily-search.md).
- **A fila do "Adote" fica fechada.** Pedaço de céu que entra ou pode entrar nela não aparece em história, em captura nem em teste. O primeiro olhar é do visitante.
- **Noite do ZTF:** as fotos abrem 60 dias depois, na mesma hora em que foram tiradas. A noite só está inteira depois das 14 h UTC. Antes disso, use a noite anterior. Noite nublada tem poucas fotos: diga isso, e não finja uma noite cheia.
- O ZTF e o Rubin entram pela mesma porta: o código que pede o alerta fica em uma função só, com o nome da câmera como parâmetro.

## `story.json`

```json
{
  "day": "2026-12-29",
  "label": "story",
  "photos": [
    { "when": "before", "file": "before.webp", "date": "2009-11-03",
      "phrase": { "en": "...", "pt": "..." }, "alt": { "en": "...", "pt": "..." },
      "source": { "name": "...", "url": "https://...", "credit": "..." } },
    { "when": "after", "...": "..." },
    { "when": "now", "...": "..." }
  ],
  "question": { "en": "...?", "pt": "...?" },
  "how": [{ "en": "...", "pt": "..." }]
}
```

| Campo | Regra |
| --- | --- |
| `label` | `story`, ou `lead` para "pista automática, ainda não conferida". O robô nunca escreve "candidato", "possível erro" ou "descoberta" por conta própria |
| `claim` | Só para contar um achado que já tem arquivo em `claims/`: o nome do arquivo, sem `.yaml`. Aí o selo é o do arquivo |
| `corrected` | `true` quando a história conta uma linha que o catálogo corrigiu depois do nosso aviso. O arquivo em `claims/` precisa ter `confirmed_by` com `rows`. O selo vira "corrigido pelo catálogo depois do nosso aviso" |
| `photos` | Sempre três, nesta ordem. As datas andam para a frente |
| `date` | O dia em que a foto foi tirada, e não o de hoje. Vale `1898`, `1898-05` ou `1898-05-12`. No cartão desenhado com números, é o dia em que o número foi publicado ou lido |
| `file` | WebP, de 400 a 1.200 pixels de largura e **até 120 KB**. Foto lisa, sem nada para ver, não passa |
| `phrase` | Uma frase por foto, até 90 letras, sem nome de catálogo |
| `question` | Uma pergunta, até 90 letras. É ela que faz a pessoa voltar amanhã |
| `cover` | Opcional: qual das três fotos abre a página e vai junto com o link: `before`, `after` ou `now`. Sem ele, é a do meio. Escolha a que mais faz perguntar "o que é isso?" |
| `idea` | De que grupo ela é, em uma ou duas palavras em inglês com hífen, como `strange-moon`. O calendário usa para não pôr duas parecidas seguidas. Obrigatório no acervo |
| `credit` | A frase oficial da fonte, sem mudar nada. Foto sem licença clara não entra |
| `drawn` | `true` na foto que for desenho ou simulação. A página avisa |
| `how` | De um a quatro parágrafos curtos para "Como sabemos?", com os números e os limites |

Teste da avó: em 3 segundos, sem ler nada, as três fotos dão vontade de perguntar "o que é isso?". Na página, elas ficam lado a lado no computador e uma embaixo da outra no celular, então cada uma precisa funcionar pequena, com cerca de 350 por 220 pixels. Deixe o assunto no meio.

## O site

`tools/daily/for-site.sh` traz as histórias antes da montagem. Sem elas, o site é montado do mesmo jeito. A página principal conta uma história inteira, a primeira do dia, e mostra as outras pequenas em "Também hoje", com a noite que se abriu por último. `/today/#<dia>` mostra os dias guardados, e `/today/#<dia>/<projeto>` abre direto em uma história.

Os testes do navegador usam dias inventados, sempre os mesmos, em `site/tests/daily/`: `npm run build:sample`, de dentro de `site/`. Para as fotos do PR, com as histórias no lugar: `npm run capture -- today`.

## A página de cada projeto

Ela abre com a **história do dia**, igual para todo mundo, e depois mostra só o que aquele aparelho ainda não viu. No fim, diz "Você já viu tudo. Amanhã tem mais".

- **O calendário** está em `opens.json`, na branch `daily`, feito por `tools/daily/opens.py`: hoje e os próximos 14 dias, para os cinco projetos. Entram as histórias do acervo e os exemplos fixos. Nenhuma volta a abrir a página antes de 60 dias, e ideias parecidas ficam longe uma da outra. O dia vira à meia-noite de Brasília. Dia já planejado não muda quando chega uma leva nova: as novas entram no fim da fila.
- **O baralho** está em `daily/deck/<projeto>.json`, no site: as novidades dos últimos 30 dias primeiro, depois todo o resto. As que vão abrir a página nos próximos dias ficam fora dele, para ter o que mostrar amanhã. Com 28 histórias ou mais, são 14 dias sem repetir, mesmo para quem vê tudo no primeiro dia.
- **O que a pessoa já viu** fica só no aparelho dela, em `localStorage`, e não sai de lá.
- **O endereço de uma história**, como `/stars/#mira`, sempre abre nela, vista ou não.
- **Sem o baralho**, a página mostra os exemplos fixos, na ordem de `content.json`.
- **Estoque baixo:** quando um projeto tem menos de 20 histórias que nunca abriram a página, o robô escreve isso em uma issue, "Few new stories left", e a fecha quando todos tiverem 20.

Para ver os próximos dias no PC, sem publicar nada: `python -X utf8 tools/daily/opens.py --days 14`.

## Depois do ZTF

Conferido em 28/12/2026, nas páginas oficiais, e de novo em 30/12/2026. O plano, com o que foi testado, está em [after-ztf.md](after-ztf.md).

- **ZTF:** a fase atual vai [até 31/12/2026](https://www.ztf.caltech.edu/ztf-public-releases.html), com verba para [2025 e 2026](https://www.ztf.caltech.edu/new/nsf-funds-ztf-to-work-with-vera-rubin.html). Um [parceiro novo](https://www.ztf.caltech.edu/new/dza-joins-ztf.html) entrou em abril de 2026. O Caltech, que opera o telescópio, escreveu que [ele segue até o fim de 2027](https://sites.astro.caltech.edu/research/coo/solicit/2027A/Call2027A.html). Nada diz que os avisos continuam públicos. Se eles pararem, as noites já fotografadas continuam se abrindo até 1º de março de 2027.
- **Rubin:** os alertas são públicos, com o recorte em volta de cada um. [As fotos inteiras ficam fechadas por dois anos](https://rubinobservatory.org/for-scientists/data-policy), e o Rubin não dá acesso a quem não tem direito aos dados, nem depois disso.

| O que usa o ZTF hoje | O Rubin pode entrar no lugar? |
| --- | --- |
| Testemunha e Estrelas, a foto de "agora" | Sim, pelos alertas. A fonte já está provada |
| A noite que se abriu, e a busca da Testemunha nas fotos inteiras | Não. Vai precisar de outro arquivo aberto, ainda não escolhido |
| Asteroides, a busca nas fotos antigas | Não precisa: o que o ZTF já abriu continua aberto |

## O acervo

Cada módulo guarda pelo menos 60 histórias prontas, contando os exemplos fixos, em `modules/<pasta>/daily/archive/<nome>/`, cada uma com `story.json`, no mesmo formato e sem `day`, e as três fotos. Em "Hoje", o robô usa a mesma que abre a página do projeto naquele dia. Se ela for um exemplo fixo, usa outra que não abra nos próximos dias.

Para conferir uma história no PC, sem publicar nada:

```
uv run --no-project --with pillow python -X utf8 tools/daily/robot.py check <pasta da história>
```
