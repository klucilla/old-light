# O ritmo da semana

Regra do dono, 29/12/2026, 14h50. A ordem inteira está no fim de [many-people.md](many-people.md). O programa é `tools/week/`, e o fluxo no GitHub é `week.yml`.

**O horário semanal está ligado.** O relógio acorda o fluxo a cada três horas, e ele só segue da segunda, 4h de Brasília, até o aviso sair. Por isso o aviso pode atrasar algumas horas, e nunca some: se a segunda falhar, ele sai na próxima acordada.

## O caminho

| Quando | O quê | Quem faz |
| --- | --- | --- |
| Todo dia | Puxa, procura e mede de novo cada pista, no mesmo dia. A pista entra na fila da semana | código |
| No mesmo dia | Aviso só do que perde valor em dias, como um objeto em movimento (`soon`) | código |
| Segunda, das 4h às 7h | Junta os fatos: pistas, segundas medidas, propostas, testes, caixa de saída, dias de espera, gasto e problemas do robô | código |
| Na mesma hora | Relê, na fonte, cada achado que está em pé | código |
| Em seguida | Lote 1: o Sonnet 5.6 tenta derrubar cada pista | IA |
| Se o Sonnet derrubou | Lote 2: o Opus 5.6 olha a mesma pista, sem saber que alguém já olhou | IA |
| Por último | Lote 3: o Opus 5.6 revisa a semana, já com a opinião dos outros na mão | IA |
| Segunda, 9h | Um aviso só, no GitHub: em cima, o que pede resposta | código |
| Depois do sim | Item por item: uma sessão confere com os quatro testes, abre o achado, e a mensagem vai para um destino de cada vez | sessão e dono |

## O que a IA pode

**Ela só opina.** Nenhuma pista some, muda de estado ou muda de lugar na fila por causa dela, nem quando os dois modelos derrubam. Um teste prova isso, comparando os arquivos antes e depois.

- **A opinião.** Só para pista que continuou lá na segunda medida, e só em projeto com a definição escrita em `MEANS`, no `tools/check/check.py`: hoje, Planetas, Testemunha e Estrelas. Só os dois primeiros passaram por um gabarito, e ele não foi bom o bastante para decidir. Até 10 por semana. Semana sem pista não chama esta parte.
- **O que ela recebe:** a pista, a segunda medida, a regra, os trechos do artigo em volta do objeto e as tabelas que o citam. Mais em [ai-check.md](ai-check.md).
- **O revisor.** Uma chamada por semana, com até 5 itens: "sim", "não" ou "pergunte antes", com uma frase e um link. Ele vai sozinho no último lote, porque precisa ler o que os outros disseram de cada pista. Ele fala toda semana, também sem pista, porque há mensagens e propostas à espera.
- **O código confere o revisor:** o fato tem de existir, o link tem de ser desse fato, e cada número do motivo também. O que não passa é recusado, e o aviso diz quantos e por quê.
- **Texto de fora é dado, nunca ordem.** Título de proposta de alguém de fora do projeto não vai para a IA nem para o aviso.
- **Quem fala com a IA não escreve, e quem escreve não fala com a IA.** São duas máquinas separadas no GitHub, com permissões diferentes.

## O aviso

Regra do dono, 29/12/2026, 16h30: ele responde em dois minutos, no celular.

- **Em cima, só o que pede resposta.** Cada item tem até quatro linhas curtas: o que vimos, por que pode estar errado, o que a IA achou e o que acontece com um sim. A opinião do revisor vai nessa terceira linha.
- **Se os dois modelos acham que cai, o aviso sugere "não"** e diz por quê. A pista continua na fila do mesmo jeito, até ele responder.
- **O resto fica fechado**, atrás de "Ver detalhes", com uma linha de resumo. Lá há uma linha por projeto, com o que foi procurado na semana e o que falta (ordem do dono, 30/12/2026). A página inteira é [coverage.md](coverage.md). Uma linha diz quais fontes ligaram na semana.
- **Onde ele responde** (regra do dono, 29/12/2026, 18h): ele copia o aviso, responde pelos números e cola na sessão luz-0-maestro. Nenhum programa lê comentário no GitHub, e o aviso diz isso. A luz-0-maestro confere os números com o campo `asked` da semana do título.
- **Português simples.** Nenhum código interno, nenhuma palavra em inglês. Para a sessão que lê a resposta, o número de cada item está em um comentário escondido no fim do aviso e em `week/<segunda>.json`, no campo `asked`.
- **Uma proposta do GitHub só vai para cima se pedir o dono**, com esta linha no texto dela, em português: `Precisa do dono: o quê | por que pode dar errado | o que acontece com um sim`. Só vale em proposta do próprio projeto.
- **Uma mensagem pronta** vai para cima. O cabeçalho dela pode ter `about`, que completa "É sobre ...", e `doubt`, que diz por que pode estar errada.
- **A frase curta da IA passa pelo código.** Se for longa, tiver inglês, código ou um número que não está nos textos, ela não entra, e no lugar vai a primeira razão.

## Reler os nossos achados

Ordem do dono, 30/12/2026. Uma vez por semana, `tools/reread/reread.py` pergunta às fontes se algo mudou. É só código, e a IA não olha.

| Achados | Fonte | O que ele procura |
| --- | --- | --- |
| As supernovas | A página de cada uma no TNS, como visitante, com 12 segundos entre páginas. Lida do PC do projeto | Primeira detecção diferente da que está no achado, tipo que deixou de ser supernova, ou nota nova |
| A estrela de 1986 | VSX | Linha diferente da que lemos |
| O ponto de 2020 | JPL e MPC | Um asteroide conhecido, ou um relato solto daquela noite, no mesmo lugar |

Os achados de Planetas ficam de fora, porque o diário dos catálogos já os relê todo dia.

- **Se algo mudou**, vira item do aviso de segunda. Nenhum achado muda de estado sozinho.
- **O item volta toda segunda** até uma sessão corrigir o achado, anotar a leitura em `tools/reread/read.csv`, ou escrever a decisão em `decided.csv`.
- **O TNS recusa as máquinas do GitHub** (erro 403, testado em 30/12/2026), e ninguém contorna isso. As páginas são lidas do PC pela luz-0-maestro, toda segunda, depois do aviso, com `python tools/reread/reread.py pc`, que leva dois minutos e escreve `tools/reread/tns.json`. O robô confere esse arquivo com os achados. A leitura vale para o aviso da segunda seguinte. Com mais de 8 dias, ela não vale, e o aviso diz.
- **Fonte sem resposta é "sem resposta"**, nunca "nada mudou". O aviso diz quais ficaram sem reler.

## A fila

- Uma pista sai da fila quando uma sessão decide. A decisão vai para `modules/<pasta>/hunts/decided.csv`: `id,decision,who,url,day`, com `real`, `not real` ou `unclear`.
- Cada linha desse arquivo é um caso novo do gabarito, que nenhum modelo viu com a resposta. Com casos bastantes, a barra é escrita antes, e um novo exame é proposto ao dono.
- A pista que não apareceu na segunda medida é mostrada uma vez, com o motivo, e sai.
- A que não deu para medir de novo fica, com o motivo, e o robô tenta de novo no dia seguinte.

## O dinheiro

- **Teto: US$ 10 por mês**, com os testes dentro. Pela Batch API, que custa a metade.
- Antes de cada pedido, o código soma o que já foi gasto com o pior caso do pedido. Se passar do teto, o pedido não sai, e o aviso diz.
- O livro fica na branch `daily`, em `spent/<mês>/`, um arquivo por lote. Se uma rodada morrer depois de pagar, a seguinte acha o lote na Anthropic e anota.
- Dezembro de 2026 já começa com os US$ 4,80 do gabarito.

## Quando algo quebra

O aviso sai sempre. Ele é de outra máquina, e não espera a IA dar certo.

| Problema | O que acontece |
| --- | --- |
| O lote atrasa | É cancelado. O aviso diz, e as pistas sem opinião entram na semana seguinte |
| A resposta vem cortada, ou fora do formato | Não vale. O aviso diz, e o gasto conta |
| Um site de dados não responde | A pista fica sem segunda medida, a IA não é chamada, e o robô tenta no dia seguinte |
| Uma fonte dos nossos achados não responde | O aviso diz quais não foram relidos. O programa não insiste |
| Semana sem pista | Não há opinião. O aviso sai com o resto |
| O teto acaba | Nada é pedido. O aviso sai com os fatos |

## O Zenodo

Rascunho no primeiro dia útil do mês, e um extra quando um achado for confirmado por alguém de fora. O programa é `tools/week/draft.py`, e o fluxo é `draft.yml`. Os números saem dos arquivos, e o texto diz o que mudou desde a versão anterior.

- **O dono publica.** Um rascunho não vai a lugar nenhum: o Zenodo só fica sabendo quando ele clica em Publish.
- Um rascunho de cada vez. Enquanto um espera, não nasce outro, e o aviso da semana lembra.
- À mão, `draft.yml` só mostra o que escreveria. Ele nunca toca em uma versão que já saiu.

## O que já funciona, e o que falta

Em 29/12/2026. O ensaio está em [rhythm-example.md](rhythm-example.md).

| Já visto no GitHub, com dado de verdade | Só nos testes do programa | Nunca rodou |
| --- | --- | --- |
| Os fatos da semana | A recusa de uma linha do revisor: nas rodadas de verdade ele não escreveu nenhuma que o código recusasse | O horário: o relógio acordando a semana, a espera até as 9h e a publicação do aviso |
| Medir uma pista de novo no mesmo dia, em Planetas | O aviso quando a primeira máquina quebra | Uma pista de verdade, de qualquer projeto. As do ensaio eram de TESTE |
| O Sonnet, e o Opus quando o Sonnet derruba | O aviso diário só com o que perde valor em dias | A segunda medida, no GitHub, de uma pista de Testemunha ou de Estrelas |
| O revisor com os fatos reais e com a opinião dos outros na mão | A pergunta ao dono na segunda semana de uma pista sem boa medida | O rascunho no Zenodo: à mão, ele só mostra o que escreveria |
| O aviso refeito, com cada um dos cinco problemas | Um caso novo do gabarito, vindo de `decided.csv` | |
| O livro do dinheiro, e o lote pago que uma rodada não conhecia | | |

**O que pode atrasar.** O relógio bate a cada três horas, e o lote pode levar horas. O aviso sai às 9h ou depois, e às vezes só à tarde. No ensaio, o GitHub deixou uma rodada parada para sempre, sem conseguir cancelar, e a seguinte ficou presa atrás dela. Por isso as rodadas do relógio não esperam em fila: uma que não termina em oito horas deixa de contar, a próxima acordada faz o aviso, e nunca saem dois na mesma semana. Isso só foi visto nos testes do programa.

**Opinião sem gabarito.** Planetas e Testemunha passaram pelo gabarito, e o programa mudou depois dele. Estrelas nunca passou por um. Por isso a opinião aparece no aviso como opinião, e nada muda por causa dela.

## Como se liga

Ligado em 29/12/2026, com o sim do dono. O primeiro aviso é o de segunda, 04/01/2027 (`FIRST`), e se ela falhar os dias seguintes tentam de novo. São duas mudanças que andam juntas: `ON = True` em `tools/week/week.py`, e as linhas do `week.yml` e do `draft.yml` no relógio (`clock.yml`), que já acorda os outros robôs. Um teste exige que tudo mude junto. Para desligar, basta desfazer as duas. O horário do próprio GitHub não serve: neste repositório ele não disparou.
