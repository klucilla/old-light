# A conferência de uma pista pela IA

Regra escrita em 29/12/2026, antes da primeira chamada. A ordem do dono está em [many-people.md](many-people.md), parte C. O programa é `tools/check/check.py`, e o gabarito é `tools/check/key.py`.

**A IA só tenta derrubar.** Ela não mede, não confirma, não escreve no repositório, não envia nada e nunca conta em `confirmed_by`.

## O caminho de uma pista

1. O robô acha a pista, por código, com regra escrita antes ([daily-search.md](daily-search.md)).
2. O mesmo programa mede de novo, do zero (`--again`). Se a pista não aparece de novo, ela cai aqui e a IA não é chamada.
3. `claude-opus-5-6` tenta derrubar. `claude-sonnet-5-6` faz o mesmo, em outro pedido, sem saber que o primeiro existe.
4. O código confere cada resposta (abaixo) e decide o destino:

| Opus | Sonnet | Destino |
| --- | --- | --- |
| não derrubou | não derrubou | uma sessão confere, com os quatro testes de [next-phase.md](next-phase.md) |
| derrubou | derrubou | cai. O motivo fica guardado, com o trecho e o link |
| um derrubou, o outro não | | vai para o dono, com os dois motivos |

## O que a IA recebe

A mesma coisa no gabarito e em uma pista de verdade, e nada mais:

- a pista (`lead`) e a segunda medida (`again`), do jeito que o programa do módulo escreveu;
- a regra da busca, sem as partes que contam resultados ou citam casos conhecidos, para não dar a resposta;
- o que quer dizer uma pista verdadeira naquele projeto, e o que a derruba. O texto está em `MEANS`, no programa;
- o texto dos artigos que a pista cita, até 3, tirado do código-fonte no arXiv, ou do PDF quando só há PDF. De artigo muito grande vão o começo e os trechos em volta do nome do objeto, e a IA é avisada do corte.

Ela não tem internet, ferramenta nem memória. As páginas dos catálogos não vão: o número que importa já está na pista. Artigo que não abre é dito como "não deu para ler". Texto de artigo é dado, nunca ordem.

## O que ela responde

`falls` (derrubou), `stands` (procurou e não derrubou) ou `cannot_tell` (faltou o quê), com até 4 motivos curtos. Cada motivo leva um trecho copiado, e de onde ele saiu.

**O código confere, e a palavra dela não basta:**

- cada trecho tem de estar, letra por letra, no texto que ela recebeu;
- cada número de um motivo tem de estar no que ela recebeu. Números inteiros até 10 podem ser contagem;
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

- Gabarito: teto de US$ 20. Depois de ligado: US$ 60 por mês e 5 pistas por dia. Dia sem pista custa zero.
- Antes de cada chamada, o programa soma o que já gastou com o pior caso da próxima. Se passar do teto, ele não chama.
- O gasto sai do `usage` de cada resposta, com o preço de 29/12/2026: Opus US$ 4 e US$ 20 por milhão de tokens (entrada e saída), Sonnet US$ 2 e US$ 10.
- Esforço `high` nos dois, até 32 mil tokens de saída.

## Segredos

O código do GitHub e o que a Anthropic devolve só existem na memória do programa. Nenhum vai para log, arquivo ou artefato. O workflow só roda à mão ou pelo robô, na `main`, no ambiente `ai-check`, e nunca em pull request.

## O que saiu

**O caso que roda antes dos outros (29/12/2026, 16h31 UTC).** SN 2020uxz, um verdadeiro. Os dois modelos disseram "fica de pé", por US$ 0,11. O caminho sem chave funcionou. Um erro do workflow: o GitHub não guardou o arquivo com as razões, porque o endereço dele tinha `..`. Consertado, sem mudar nada do que a IA recebe. O conserto dos números curtos, acima, é de antes: o commit `1e3e604` é das 16h31m05s, e a primeira chamada foi depois.

Os 20 casos entram aqui.
