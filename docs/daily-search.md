# A busca de todo dia

Todo dia o robô procura um pouco, só com código, sem IA. O que ele acha se chama **pista**, e mais nada. Ele não mexe em `claims/` nem no placar. A ordem do dono está no fim de [many-people.md](many-people.md), na parte B. As histórias são outra coisa: [daily.md](daily.md).

| Módulo | Onde procura |
| --- | --- |
| Testemunha | A noite do ZTF que se abriu e, desde 30/12/2026, a fila do que ficou para trás: os lugares sem vaga ou sem resposta e as noites que passaram sem ser olhadas. Até 80 lugares por dia na fila. Regra: [daily-night.md](../modules/witness/hunts/daily-night.md) |
| Planetas | As linhas novas ou alteradas da NASA, do Exoplanet.eu e do Open Exoplanet Catalogue, com as regras das caçadas 1 e 2 |
| Estrelas | Estrela que mudou nesta semana e não está no VSX, procurada nas placas de Harvard |
| Asteroides | **Ligada em 29/12/2026.** A prova com um asteroide conhecido deu o mesmo resultado em duas execuções separadas. Ela mede pedaços do "Adote" que já têm cinco respostas, e só depois das cinco |
| Mundos | **Desligada desde o começo:** duas regras foram testadas, e nenhuma passou ([o motivo](../modules/worlds/README.md)). A ideia era olhar as fotos novas do LRO e, nos outros dias, um par de fotos antigas que ninguém comparou |

## Antes de ligar

1. **A regra, escrita e com commit, antes de olhar.** Um arquivo em `modules/<pasta>/hunts/daily-<assunto>.md`: o que procura, em quê, com qual corte, o que conta como pista e o que fica de fora.
2. **O alarme falso, medido com o mesmo corte**, em lugar onde não pode haver nada, dado embaralhado ou coisa falsa plantada. O arquivo diz o número e quantas pistas falsas isso dá por mês. **Mais de uma por semana é demais:** aperte o corte.
3. **O gabarito:** a mesma busca reencontra o que já sabemos que está lá.
4. **Não dá para fazer?** Diga por quê no mesmo arquivo, com o que foi tentado. Isso também é resultado.

## O programa de cada módulo

`modules/<pasta>/<pasta>/search.py`. O robô roda de dentro de `modules/<pasta>/`, depois que as histórias do dia já saíram:

```
uv run --locked python -X utf8 -m <pasta>.search --day 2026-12-30 --state <pasta com o que ele guardou> --out <pasta vazia>
```

- `--state`: a única memória dele, até 5 MB. É dele, separada da memória do coletor de histórias.
- `--out`: ele deixa `search.json`.
- Termina com **0** se procurou, **3** se hoje não havia nada novo para procurar, e outro número se não deu, com o motivo na última linha.
- Até 20 minutos, em uma máquina do GitHub. As buscas rodam uma de cada vez. No máximo 2 conexões por site, com pausa.
- **O trabalho separado,** `slow-search.yml`, tem até 2 horas para cada busca, uma depois da outra e com uma conexão, porque uma foto pode levar minutos. Ele é de Asteroides e, desde 30/12/2026, também da fila da Testemunha. O robô o acorda por último e não espera por ele. Em um dia em que Asteroides mede alguma coisa, roda uma vez só. Enquanto nenhum pedaço tem cinco respostas, ele acorda junto com cada coleta, vê isso em segundos, sem pedir foto, e para. Se ele quebrar no meio, a próxima coleta o acorda de novo, e ele começa do zero. Enquanto ele trabalha, a Testemunha e a noite inteira não são coletadas, então ninguém mais pede ao IRSA ao mesmo tempo. O que não terminou começa do zero no dia seguinte: nenhuma foto fica guardada no GitHub, porque em um repositório público outras pessoas podem abrir o que um trabalho guarda.
- Falta de resposta de um site não conta como lugar procurado.
- Repetir o mesmo dia com o mesmo `--state` dá o mesmo resultado. Uma exceção: se a noite ainda não chegou, a busca não fecha o dia, e a próxima rodada pergunta de novo.
- "Nada novo" também se confere. Se a fonte diz quantas fotos ou avisos a noite teve, compare com o que chegou. Em 30/12/2026, Estrelas disse "nada novo" porque a pergunta perdia o começo de cada noite, e ninguém percebeu pela mensagem.
- Os testes não usam a internet.

Quando a busca já acontece dentro do coletor de histórias, como na Testemunha, ele deixa o mesmo `search.json` em `--out`, e não precisa de `search.py`.

**A Testemunha tem as duas** (ordem do dono, 30/12/2026). O coletor olha a noite que se abriu, em minutos. O que ficou para trás vai para uma fila, e a fila é do `search.py`, no trabalho separado. Para ela, o contrato tem quatro diferenças:

- O robô também passa `--beside <pasta>`: as tabelas do coletor, só para ler. É dali que sai o que ficou para trás.
- As duas somam no mesmo `searches/<dia>/witness.json`, com a mesma regra. A fila não escreve `data`: a noite já foi contada uma vez, e o robô recusaria o resto. Quem garante que nada conta duas vezes é a memória da própria fila.
- Ela roda uma vez por dia, quando procurou alguma coisa. Com a fila vazia, termina com 3.
- Cada uma mede de novo as suas pistas, no mesmo dia, com o próprio `--again`.

**No máximo 2 conexões no IRSA, somando tudo:** o robô usa uma só. A Testemunha e a noite inteira são coletadas uma depois da outra, e nenhuma das duas enquanto o trabalho separado está no ar. A outra conexão é do PC do dono, quando há uma caçada rodando lá.

**Medir de novo, do zero, no mesmo dia.** Logo depois da busca, o robô chama o mesmo programa outra vez para cada pista, com `--again <id da pista>` e os mesmos `--day`, `--state` e `--out`. Ele baixa tudo de novo, mede e deixa `again.json` em `--out`, com os mesmos nomes em `numbers`. Quem busca dentro do coletor, como a Testemunha, atende ao `--again` em `daily.py`. São até 8 minutos por pista e 20 no total. Se um site não responde, a pista fica com o motivo e o robô tenta de novo no dia seguinte. A segunda medida entra na pista, no campo `again`.

O arquivo tem mais três campos, que a [opinião da IA](ai-check.md) lê:

- `data`: cada número usado na conta, com `name`, `value`, `unit` e `source`, em palavras que qualquer pessoa entende.
- `about`: os nomes do objeto, para achar o que o artigo diz sobre ele.
- `passes`: se a pista passou de novo. É o que o código achou, e não vai para a IA.

Planetas, Testemunha e Estrelas já escrevem os três. Em Asteroides, `about` fica vazio de propósito, porque o nome diria que pedaço da fila é, e a IA não olha essas pistas.

## `search.json`

```json
{
  "looked": 214,
  "of": { "en": "places in the sky", "pt": "lugares do céu" },
  "rule": "modules/witness/hunts/daily-night.md",
  "data": "2026-10-30",
  "left_out": [{ "n": 3, "why": "no photo of that night" }],
  "leads": [
    {
      "id": "2026-10-30-sn2026abc",
      "what": { "en": "...", "pt": "..." },
      "numbers": { "signal": 11.2, "magnitude": 19.4 },
      "links": ["https://..."]
    }
  ]
}
```

| Campo | Regra |
| --- | --- |
| `looked` | Quantos foram procurados de verdade, com resposta. Zero vale |
| `of` | De quê, no plural, até 40 letras, para caber em "Ontem o robô olhou 214 lugares do céu" |
| `rule` | O arquivo da regra, que precisa existir |
| `data` | De que dia ou versão é o dado, como `2026-10-30`. O robô não conta duas vezes a mesma. Deixe de fora se um dia puder ter duas levas iguais |
| `left_out` | O que ficou de fora e por quê, em inglês |
| `leads` | As pistas, no máximo 5 por dia. Se passarem de 5, algo quebrou: a busca termina com erro |
| `known` | Só Asteroides, e só se houver: "asteroide conhecido, visto em foto mais antiga". Os mesmos campos de uma pista. O programa mede duas vezes antes de pôr aqui. Não conta como pista, não tem limite por dia e não passa pela IA |
| `id` | Letras minúsculas, números e hífen. A mesma pista nunca volta com outro nome, e a que já foi contada não volta |
| `what` | Uma frase para gente comum. Nunca "candidato", "possível erro" ou "descoberta" |
| `numbers` | Só números saídos do programa |
| `links` | Onde qualquer um confere: a foto, a linha do catálogo, o artigo |
| `soon` | Só em pista que perde o valor em dias, como um objeto em movimento visto há pouco. Vale `true`, e ela é avisada no mesmo dia. Foto antiga não conta. Nas outras, deixe o campo de fora |

**Asteroide conhecido, visto em foto mais antiga** (ordem do dono, 29/12/2026): contado à parte e sem conferência da IA. O aviso é um só por semana, na segunda-feira, com todos juntos.

Fila do "Adote": o `id` e a frase não dizem que pedaço é, nenhuma foto sai, e a memória na branch `daily` tem uma marca no lugar de cada nome.

## O dia sem nada para procurar

Quando não há o que procurar, ou quando a busca não funciona, o robô grava o motivo em `searches/<dia>/<projeto>.md`, na branch `daily`, com as palavras do programa. A última linha que o programa escreve, com o código 3, é a que aparece ali: por isso ela precisa dizer o porquê, e não só "nada novo". O arquivo some quando a busca do dia dá uma tabela.

## O que acontece com uma pista

1. Ela fica em `searches/<dia>/<projeto>.json`, na branch `daily`, e o robô abre um aviso no GitHub no mesmo dia.
2. O código mede de novo, do zero, no mesmo dia.
3. Quando o [ritmo da semana](rhythm.md) estiver ligado, o aviso passa a ser um só, na segunda-feira, com a opinião da IA ao lado. A IA não decide nada. No mesmo dia fica só a pista com `soon`.
4. Só uma sessão, com os quatro testes de [next-phase.md](next-phase.md), pode transformar uma pista em achado.

A página "O que já achamos" mostra a soma do dia: quantos lugares e quantas pistas. Zero também aparece.
