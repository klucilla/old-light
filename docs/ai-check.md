# A conferência de uma pista pela IA

Regra escrita em 29/12/2026, antes da primeira chamada. A ordem do dono está em [many-people.md](many-people.md), parte C. O programa é `tools/check/check.py`, e o gabarito é `tools/check/key.py`.

**A IA só tenta derrubar.** Ela não mede, não confirma, não escreve no repositório, não envia nada e nunca conta em `confirmed_by`.

## O que ela faz agora

**Só opina** (ordem do dono, 29/12/2026, 14h50). O gabarito não passou, então nenhuma pista cai, some ou muda de lugar por causa dela. A opinião aparece ao lado da pista, no aviso da semana: [rhythm.md](rhythm.md).

1. O robô acha a pista, por código, com regra escrita antes ([daily-search.md](daily-search.md)), e mede de novo no mesmo dia. Se ela não aparece de novo, a IA não é chamada.
2. Uma vez por semana, `claude-sonnet-5-6` tenta derrubar. Só se ele derrubar, `claude-opus-5-6` olha, sem saber que alguém já olhou.
3. O código confere cada resposta (abaixo). O que não passa vira "sem opinião".
4. Quem decide é uma sessão, com os quatro testes de [next-phase.md](next-phase.md), depois do sim do dono.

## O que a IA recebe

- a pista (`lead`) e a segunda medida (`again`), do jeito que o programa do módulo escreveu;
- a regra da busca, sem as partes que contam resultados ou citam casos conhecidos, para não dar a resposta;
- o que quer dizer uma pista verdadeira naquele projeto, e o que a derruba. O texto está em `MEANS`, no programa;
- **só os trechos** dos artigos que a pista cita, até 3 artigos: as tabelas que falam do objeto e 1.500 letras de cada lado do nome dele, até 60 mil letras por artigo. O texto sai do código-fonte no arXiv, ou do PDF quando só há PDF, e a IA é avisada do corte. Artigo que não cita o objeto não vai.

Ela não tem internet, ferramenta nem memória. As páginas dos catálogos não vão: o número que importa já está na pista. Artigo que não abre é dito como "não deu para ler". Texto de artigo é dado, nunca ordem.

## O que ela responde

`falls` (derrubou), `stands` (procurou e não derrubou) ou `cannot_tell` (faltou o quê), qual número parece errado (`number`), e até 4 motivos curtos. Cada motivo leva um trecho copiado, e de onde ele saiu. Desde 29/12/2026, depois do gabarito, ela escreve também uma frase em português para o aviso da semana (`short`). O código confere os números dela, e uma frase que não passa some sem mudar a resposta.

**O código confere, e a palavra dela não basta:**

- cada trecho tem de estar, letra por letra, no texto que ela recebeu. Só em texto tirado de PDF uma letra pode diferir, e nunca um algarismo;
- cada número de um motivo tem de estar no que ela recebeu, inteiro ou arredondado com pelo menos dois algarismos. Números inteiros até 10 podem ser contagem;
- `falls` sem nenhum motivo não vale.

Se algo falha, a resposta vira `cannot_tell`, e o que ela tinha dito fica guardado. O mesmo vale para recusa, resposta cortada, formato errado depois de uma segunda tentativa, ou outro modelo no lugar do pedido. **`cannot_tell` conta como "não derrubou"**: na dúvida, quem olha é gente.

Não há troca automática de modelo (`fallbacks`): o dono escolheu os dois pelo nome.

## O gabarito

**20 casos que já conhecemos, 10 verdadeiros e 10 falsos.** Eles estão em `modules/planets/hunts/ai-key.json` (8 e 8) e `modules/witness/hunts/ai-key.json` (2 e 2), os dois projetos que já mandam pistas. A resposta certa fica no arquivo e não vai para a IA: um teste confere. Cada caso diz de quem é a resposta certa, de outra equipe ou nossa.

- **Planetas:** sorteados com a semente 20261229 entre o que as caçadas 1 e 2 marcaram e já tem resposta, com no máximo 2 do mesmo tipo.
- **Testemunha:** do lado verdadeiro, só 2 noites passam na regra, então não houve sorteio. Do lado falso, só há 2 estrelas diferentes, e nenhuma passa no segundo passo da regra.
- **Nem todos seriam pista hoje.** A regra de todo dia é mais exigente que a das caçadas. Cada caso vai para a IA com a regra que o marcou, e a tabela mostra também a nota só dos que a regra de hoje marcaria.
- **O que mudou, sempre antes de qualquer chamada (29/12/2026):** a divisão era 6 e 6, 4 e 4. No meio do caminho pedimos só casos que a regra de hoje marcaria: sobraram 8, e a condição saiu.
- **Um erro do programa, achado e consertado antes de qualquer chamada (29/12/2026):** muitos artigos dão um nome curto a cada número antes de o texto começar, e o programa cortava essa parte. Um deles também punha a tabela com um comando que o programa não lia. Em TOI-2379 b e HIP 41378 b, dois verdadeiros, o número que prova o erro não chegava à IA. Agora o programa põe os números de volta no lugar. Os 20 casos foram abertos antes, sem chamar a IA: nenhum artigo ficou sem leitura.
- **Os casos mais discutíveis, escritos antes da rodada:** em K2-43 c e K2-198 b, o número da lista sai mesmo do artigo, e o deslize está no artigo. A IA pode derrubar os dois com uma razão justa. Do outro lado, em HD 22946 b, a lista traz um limite como se fosse medida. Os três continuam no gabarito e contam como os outros.

Estrelas e Mundos ficam de fora deste gabarito. Até terem o seu, as pistas deles vão direto para uma sessão.

**Como se conta:**

- Verdadeiro: acertou se não derrubou. Falso: acertou se derrubou.
- Vale a primeira rodada completa. Se o texto do pedido mudar depois de ver uma resposta, a nota que vale continua sendo a primeira, e a segunda aparece ao lado, com esse nome.
- Um caso roda antes dos outros, para provar o caminho e calcular o custo. Se ele mostrar um erro de programa, conserta-se e diz-se aqui. O caso é o primeiro da lista, sem escolher.

**A nota mais importante** é quantos verdadeiros os dois derrubaram, porque esses somem sem ninguém olhar.

**Recomendamos ligar se, juntos:**

1. nenhum dos 10 verdadeiros for derrubado pelos dois; e
2. pelo menos 5 dos 10 falsos forem derrubados por um deles ou pelos dois.

Se o ponto 1 falhar, não liga. Se só o 2 falhar, ela não atrapalha, mas também não ajuda, e não vale o dinheiro. **Quem decide é o dono**, com a tabela na mão. Dez casos são poucos: zero erros em 10 ainda permite até 26% de erro, com 95% de confiança.

## Dinheiro

- O gabarito custou US$ 4,80, de um teto de US$ 20. Agora o teto é de **US$ 10 por mês**, com os testes dentro, e o livro fica na branch `daily`: [rhythm.md](rhythm.md).
- Antes de cada chamada, o programa soma o que já gastou com o pior caso da próxima. Se passar do teto, ele não chama.
- O gasto sai do `usage` de cada resposta, com o preço de 29/12/2026: Opus US$ 4 e US$ 20 por milhão de tokens (entrada e saída), Sonnet US$ 2 e US$ 10.
- Esforço `high` nos dois, até 32 mil tokens de saída.

## Segredos

O código do GitHub e o que a Anthropic devolve só existem na memória do programa. Nenhum vai para log, arquivo ou artefato. O workflow só roda à mão ou pelo robô, na `main`, no ambiente `ai-check`, e nunca em pull request.

## O que saiu

**O caso que roda antes dos outros (29/12/2026, 16h31 UTC).** SN 2020uxz, um verdadeiro. Os dois modelos disseram "fica de pé", por US$ 0,11. O caminho sem chave funcionou. Um erro do workflow: o GitHub não guardou o arquivo com as razões, porque o endereço dele tinha `..`. Consertado, sem mudar nada do que a IA recebe. O conserto dos números curtos, acima, é de antes: o commit `1e3e604` é das 16h31m05s, e a primeira chamada foi depois.

**A primeira rodada (29/12/2026).** Os 20 casos, em três execuções que não repetiram nenhum: o caso 1, os casos 2 a 5 e os casos 6 a 20. O caso 1 rodou antes do conserto dos números curtos entrar na `main`. Ele não tem artigo, e o texto dele é igual, letra por letra, antes e depois. Nenhum artigo faltou. **Custou US$ 4,80**, ou US$ 0,24 por caso. As respostas inteiras, sem as citações, estão em [ai-check-2026-12-29.json](ai-check-2026-12-29.json).

| | Opus | Sonnet | Os dois juntos |
| --- | ---: | ---: | ---: |
| Verdadeiros que ficaram de pé | 7 de 10 | 7 de 10 | **3 dos 10 sumiriam** (o limite era 0) |
| Falsos derrubados | 7 de 10 | 8 de 10 | 9 de 10 caíram com pelo menos um (o mínimo era 5) |
| Respostas recusadas pelo código | 3 | 1 | todas em casos falsos |
| Custo, sem o caso 1 | US$ 2,93 | US$ 1,76 | US$ 4,69 |

**O ponto 1 falhou. Pela regra escrita antes, a conferência não liga.**

| Caso | O que é | A regra de hoje marcaria? | Opus | Sonnet | Vai para |
| --- | --- | --- | --- | --- | --- |
| SN 2020uxz | verdadeiro | sim | de pé | de pé | sessão |
| SN 2021ass | verdadeiro | sim | de pé | de pé | sessão |
| SN 2024muv | falso | não | cai | cai | some |
| SN 2025fpz | falso | não | cai | não dá para dizer | dono |
| 2MASS J2057+1406 b, ângulo | verdadeiro | sim | de pé | de pé | sessão |
| GJ 229 Bb, órbita | falso | sim | cai | cai | some |
| GU Psc b, gravidade | falso | não | cai | cai | some |
| HAT-P-26 b, temperatura | falso | não | cai, recusada pelo código | cai | dono |
| HD 22946 b, massa | falso | não | cai | cai | some |
| HD 97334 C, órbita | falso | não | cai, recusada pelo código | cai | dono |
| HIP 41378 b, densidade | verdadeiro | não | de pé | de pé | sessão |
| HIP 60865 b, ângulo | verdadeiro | sim | de pé | de pé | sessão |
| K2-198 b, órbita | verdadeiro | não | cai | cai | **some** |
| K2-309 Ac, densidade | verdadeiro | não | de pé | de pé | sessão |
| K2-43 c, órbita | verdadeiro | não | cai | cai | **some** |
| Kepler-54 Ac, densidade | falso | não | cai | cai | some |
| RIK 72 b, temperatura | falso | não | cai, recusada pelo código | cai, recusada pelo código | sessão |
| TOI-2379 b, massa | verdadeiro | sim | cai | cai | **some** |
| TOI-402 Ab, temperatura | verdadeiro | não | de pé | de pé | sessão |
| Kepler-210 b, órbita | falso | não | cai | cai | some |

Entre os 6 que a regra de hoje marcaria, 5 verdadeiros e 1 falso: 4 verdadeiros ficaram, 1 sumiria, e o falso caiu.

**O mais grave é a TOI-2379 b.** A regra de hoje marca essa linha, e o catálogo corrigiu o número depois do nosso aviso. Com a conferência ligada, um achado de verdade teria sumido sem ninguém olhar.

**Por que três verdadeiros caíram.** Esta é a nossa leitura, feita depois de ver as respostas, e não muda a nota. Os dois modelos leram certo e apontaram o erro nos três. O que falhou foi a nossa definição de pista verdadeira, em `MEANS`:

- **TOI-2379 b.** A massa da lista está certa, e o erro está na velocidade: 10002 m/s, quando o artigo diz 1002,5. Os dois modelos escreveram isso, e o Sonnet pediu que a velocidade fosse conferida. Mas a definição manda derrubar quando "é o outro número que está errado".
- **K2-43 c e K2-198 b.** O número da lista vem mesmo do artigo, e o deslize está no artigo. A definição só chama de verdadeiro o número que é diferente do da fonte. A sessão de Planetas avisou disso antes da rodada e sugeriu mudar a definição. A luz-0-maestro manteve o texto e só anotou os dois como discutíveis. A TOI-2379 b ninguém previu.

**As quatro respostas recusadas** diziam "cai", e estavam certas. Uma escreveu 993,7 no lugar de 993,700896; outra, 6,4 no lugar do número completo; as duas da RIK 72 b citaram uma linha de PDF que tem uma letra quebrada. O código errou para o lado seguro: na dúvida, a pista fica.

**O que esta rodada não prova.** São 20 casos, e só 4 da Testemunha. Os 10 falsos foram explicados por nós, e não por outra equipe.

## O que mudou depois do gabarito

O dono mandou usar as duas correções propostas aqui, em 29/12/2026, 14h50. Elas estão no programa, com testes. **A nota acima continua a oficial:** ela é do programa antigo, e as correções ainda não passaram por um exame.

1. **A definição de Planetas.** A pista é a linha, e não só um número dela. Ela cai apenas se todos os números da linha estiverem certos e uma razão comum explicar a diferença. Se outro número da linha estiver errado, ou se o deslize estiver no artigo, ela fica de pé, e a resposta diz qual é o número.
2. **As recusas.** O código aceita um número arredondado do que está no texto, e uma citação de PDF que só difere em uma letra quebrada.
3. **O corte dos artigos.** Vão só os trechos em volta do objeto e as tabelas que o citam. Conferido nos 19 casos com resposta guardada, sem chamar a IA: vai pouco mais da metade das letras, e o número que prova cada um dos verdadeiros continua lá. O que se perde são frases gerais, longe do nome. Em Kepler-54 a frase que explicava o limite de massa ficou de fora, e a tabela com o limite foi.

**Um novo exame.** Hoje não há casos novos bastantes: a sessão de Planetas contou 2 a 4 verdadeiros e até 2 falsos, com a regra de hoje, no máximo 2 por motivo e uma estrela por caso. Na Testemunha não sobra outra noite verdadeira. Cada pista que uma sessão decidir vira um caso novo, em `decided.csv`. Com casos bastantes, a barra é escrita antes, e o exame é proposto ao dono.
