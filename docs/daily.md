# Vitrine diária: o robô e as cinco histórias

Todo dia, cada projeto coleta sozinho e conta uma história nova em três fotos com data: **antes, depois, agora**. A ordem do dono está em [next-phase.md](next-phase.md), em "Vitrine diária". Este arquivo é o contrato entre o robô, que é da luz-0-maestro, e o coletor de cada módulo.

## O que o robô faz

- Roda no GitHub Actions, só com código. Sem IA, sem custo e sem chave nova.
- Tenta várias vezes por dia. Se o projeto já saiu hoje, a tentativa acaba em segundos.
- Cada projeto roda separado, com o próprio limite de tempo. Se uma fonte cair, as outras quatro saem.
- Guarda as tabelas e as histórias na branch `daily`, com histórico. Guarda as fotos na branch `daily-photos`, sempre em um commit só, reescrito. Nada disso entra na `main`. **Só o robô escreve nessas duas.**
- Confere cada história antes de publicar. A que não passar fica fora, e o site mostra a data da última que saiu.

## O coletor de cada módulo

É um arquivo, `modules/<pasta>/<pasta>/daily.py`. O robô roda assim, de dentro de `modules/<pasta>/`:

```
uv run --locked python -X utf8 -m <pasta>.daily --day 2026-12-29 --state <pasta com o que ele guardou> --out <pasta vazia>
```

- `--day`: o dia da coleta, em UTC.
- `--state`: o que o coletor guardou nos outros dias. Ele lê e escreve aqui: tabelas leves, em CSV ou JSON. É a única memória dele.
- `--out`: aqui ele deixa `story.json` e as fotos.
- **Termina com 0** quando há história. Qualquer outro número quer dizer que não deu, e a última linha da saída diz por quê, em uma frase.
- Até 10 minutos. No máximo **2 conexões por site**, com pausa entre os pedidos, `User-Agent` com o endereço do projeto e sem e-mail.
- Testes em `modules/<pasta>/tests/`, com respostas pequenas guardadas. O teste não usa a internet.
- Repetir o mesmo dia com o mesmo `--state` dá a mesma história.

## `story.json`

```json
{
  "day": "2026-12-29",
  "kind": "new",
  "label": "story",
  "photos": [
    { "when": "before", "file": "before.webp", "date": "2009-11-03", "w": 1200, "h": 800,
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
| `kind` | `new` quando há novidade de verdade desde a última história. Senão, `archive`: a página mostra a etiqueta "do acervo". **Nunca chame de novo o que é velho** |
| `label` | `story`, ou `lead` para "pista automática, ainda não conferida". O robô nunca diz "candidato", "possível erro" ou "descoberta". Só pode citar um achado que já tem arquivo em `claims/`, e aí vai o campo `claim` com o nome dele |
| `photos` | Sempre três, nesta ordem, cada uma com a data em que a foto foi tirada, e não a de hoje. As datas andam para a frente |
| `file` | WebP, até 1.200 pixels de largura e **até 120 KB** |
| `phrase` | Uma frase por foto, até 90 letras, sem número de catálogo |
| `question` | Uma pergunta, até 90 letras. É ela que faz a pessoa voltar amanhã |
| `credit` | A frase oficial da fonte, sem mudar nada. Foto sem licença clara não entra |
| `drawn` | `true` na foto que for desenho ou simulação. A página avisa |
| `how` | De dois a quatro parágrafos curtos para "Como sabemos?", com os números e os limites |

Teste da avó: em 3 segundos, sem ler nada, as três fotos dão vontade de perguntar "o que é isso?".

## O acervo

Cada módulo guarda pelo menos 14 histórias prontas em `modules/<pasta>/daily/archive/`, no mesmo formato, para os dias sem novidade. Elas saem em ordem, sem repetir até acabar a lista.
