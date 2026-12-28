# luz-1-planetas (pasta planets)

## Agora: o acervo de 60 histórias (28/12/2026)

A ordem do dono e a regra do acervo estão em [many-people.md](../many-people.md). Leiam inteiro antes de começar: vale mais que o resto deste arquivo. O que é só de vocês:

- Faltam 39, e as 16 de hoje são uma ideia só, a estrela que andou.
- Ideias para puxar: planetas fotografados de verdade, que andam em volta da estrela de um ano para outro; discos de poeira onde nascem planetas; os planetas do nosso Sol em fotos com décadas de diferença, como a mancha de Júpiter que encolhe, os anéis de Saturno que somem de lado, e as manchas de Netuno que nascem e morrem; Vênus e Mercúrio passando na frente do Sol; o eclipse que fez as pessoas verem um planeta; números errados que alguém consertou, com os seus achados pelo campo `claim`.
- A superfície dos mundos é da luz-5. Vocês ficam com o planeta inteiro, visto de longe.

---

Pergunta: este planeta está com o número errado?

Cena: TOI-6478 b. No lado antigo, como o catálogo da NASA o descreve, quase sem luz (0,0003 da luz que a Terra recebe). No novo, como a física manda, aceso (cerca de 0,3, cerca de mil vezes mais). Na página do módulo, mostre a faixa de 0,29 a 0,44 e explique de onde vem cada conta. Embaixo, uma fita do tempo em que os planetas do catálogo mudam de tamanho ano a ano.

Dados: NASA Exoplanet Archive (TAP, tabela pscomppars). Histórico: github.com/OpenExoplanetCatalogue/open_exoplanet_catalogue.

Gabarito: apontar sozinho TOI-6478 b, TOI-178 f e TOI-1136 d. Regra: Teq / (278,3 x S^0,25), com S em relação à Terra, é normal entre 0,7 e 1,4. Na cópia de abril em github.com/nktkt/nasa-exoplanet-research (pscomppars_small_transit.csv), 60 de 3.129 ficam fora.

Depois: na tabela da NASA de 27/12/2026, dos 60 valores de luz que mais fogem da conta (mais de 5 vezes), 40 vêm do ExoFOP. Não são os 60 da cópia de abril: aqui a conta compara a luz com a estrela e o período. Confirmar essa causa e deixar pronto o rascunho do e-mail para a NASA.

Cuidado: a tabela junta números de artigos diferentes. Diferença não prova erro.

---

## As contas do TOI-6478 b

Decidido em 27/12/2026. O 0,34 é uma conta nossa, não um valor da NASA. Não procure a origem dele em artigos.

| Conta | Órbita | Luz recebida (Terra = 1) |
| --- | --- | --- |
| Temperatura do planeta no artigo (204,4 K, sem reflexão) | não usa | 0,29 |
| Terceira lei de Kepler (34,005 dias, estrela de 0,230 massa solar), raio 0,234 e 3.230 K | 0,126 UA | 0,34 |
| Órbita do artigo, raio 0,234 e 3.230 K | 0,1136 UA | 0,42 |
| Luminosidade da estrela no TIC e órbita do artigo | 0,1136 UA | 0,44 |

- Todas ficam perto de mil vezes o valor do catálogo. A conclusão não muda com a escolha da conta.
- Na tela, escreva "cerca de 0,3" e "cerca de mil vezes mais".
- Na página do módulo, mostre a faixa de 0,29 a 0,44 e explique cada conta.
- A órbita do artigo (0,1136 ± 0,0060 UA) e a de Kepler (0,126 UA) diferem em 2 sigmas. Isso não é erro. Não apresente como erro.

## O que a luz-0-maestro conferiu no TAP da NASA em 27/12/2026

| Planeta | S (pl_insol) | Teq (pl_eqt) | Teq / (278,3 x S^0,25) |
| --- | --- | --- | --- |
| TOI-6478 b | 0,0003 | 204,4 K | 5,58 |
| TOI-178 f | 0,6071 | 521 K | 2,12 |
| TOI-1136 d | 626,362 | 843 K | 0,61 |

- Os três ficam fora da faixa de 0,7 a 1,4, como o gabarito espera.
- O 0,0003 vem do ExoFOP, que traz junto Teq de 37 K. (37/278,3)^4 = 0,0003, então os dois números do ExoFOP combinam entre si, mas não com a estrela nem com a órbita de 34 dias. O 204,4 K vem de Scott et al. 2025 (arXiv 2504.06848). A linha de pscomppars junta as duas fontes.

---

Leia antes de começar: [docs/research/planets.md](../research/planets.md)

---

## Rodada 3: a caçada (27/12/2026)

A mesma conferência em outras colunas e em mais dois catálogos públicos.

1. **Outras colunas** da tabela da NASA: temperatura, tamanho, massa e distância. Para cada uma, a conta que liga a coluna às vizinhas (temperatura e luz recebida, raio e profundidade do trânsito, massa e velocidade, distância e paralaxe). Escreva a faixa normal de cada conta antes de olhar.
2. **Mais dois catálogos**, por exemplo o Exoplanet.eu e o Open Exoplanet Catalogue. Confira a licença de cada um antes de publicar qualquer número. O mesmo planeta com valores que não combinam entre catálogos também conta.
3. Alarme falso: quantos planetas saem da faixa só pela margem de erro publicada.

Um valor que foge da conta é "possível erro", nunca erro provado: a tabela junta números de artigos diferentes. Agrupe os que têm a mesma causa. Dez casos com uma causa são um achado, não dez.

**Vitrine:** 5 exemplos. O TOI-6478 b já é o primeiro.

## Próxima caçada, depois da PARADA 2B (pedido do dono em 27/12/2026)

Erratas que não chegaram aos catálogos. Para cada artigo da tabela `ps` com correção publicada, ver se a NASA, o Exoplanet.eu e o Open Exoplanet Catalogue ainda mostram o número velho. Comece medindo quantos artigos têm errata. Regra escrita antes, como sempre.

O caso que deu a ideia: a errata de Hedges et al. (2022, AJ 163, 143, doi 10.3847/1538-3881/ac4477) mudou os raios de TOI-2076 e TOI-1807, e o Open Exoplanet Catalogue ainda mostra os antigos.

## Rodada 4 (27/12/2026)

O texto do dono está no começo de [next-phase.md](../next-phase.md) e vale mais que este. Os números que ele deu são a conta dele: refaça e diga se bate.

**A caçada: erratas que não chegaram aos catálogos**, como está logo acima. Nesta ordem:

1. Regra com commit.
2. **Meça quantos artigos da tabela `ps` têm errata** (`updated-by`, no Crossref) e diga o número antes de seguir. Use cache e devagar. Quando o artigo não tem DOI ou o Crossref não responde, conte como "não conferido", nunca como "sem errata".
3. Só então compare com a NASA, o Exoplanet.eu e o Open Exoplanet Catalogue.

O **diário dos catálogos** (`tools/diary/`, da luz-0-maestro) é um robô que compara os três todo dia e vigia cada célula dos seus achados. Ele lê `01-slips.csv`, `01-other-quantity.csv` e `02-oec-labels.csv`, em `modules/planets/hunts/`. Para um achado novo entrar na vigia, ponha as linhas dele em uma das duas primeiras, com as mesmas colunas. Se não houver uma célula para vigiar, diga à luz-0-maestro. Um teste confere: `python -X utf8 -m unittest discover tools/diary`, na raiz.

**Depois das erratas, as marcas que faltam ler (pedido do dono em 27/12/2026).** Das 629 marcas da caçada 1, 134 têm veredito. A massa de TOI-2374 b estava entre as marcadas e não tinha sido lida. Leia as outras, começando pelas que têm cara de dígito trocado, vírgula no lugar errado ou unidade trocada.
