# Cobertura: o que cada projeto olha, e o que não olha

Feita por `python tools/coverage/coverage.py`, a partir das tabelas das caçadas. Não edite aqui.

O que muda todo dia, como o tamanho da fila da Testemunha, está no aviso de segunda, em "Ver detalhes".

| Projeto | Já olhamos | Falta | Fontes que usamos | Fontes que faltam, e por quê |
| --- | --- | --- | --- | --- |
| Planetas | 8.626 planetas e 2.610 artigos | 150 artigos sem saber se têm errata | NASA Exoplanet Archive; Exoplanet.eu; Open Exoplanet Catalogue; Crossref | TEPCat: o servidor recusa a conexão desde 30/12/2026, do PC do projeto e do GitHub. Uma tentativa por dia até 05/01/2027. |
| Testemunha | 201 explosões | 8.319 supernovas que passam na lista e nunca foram olhadas | ZTF, no IRSA; Bright Transient Survey, do ZTF; TNS; TESS; ATLAS, medida sob pedido | NOIRLab, câmera DECam: vem depois da caçada das brilhantes. Não tem foto de diferença pronta, então a medida precisa ser nossa. AstroBin: eles não fazem buscas para outros projetos. |
| Estrelas | 492 estrelas | as estrelas fora do sorteio, que ninguém contou | Chapas de Harvard, DASCH; Avisos do ZTF, no ALeRCE; Gaia; VSX | APPLAUSE (tentada): chapas de outros observatórios. Testada em 02/01/2027 e desligada: só 12 das 200 estrelas conhecidas da prova tinham 20 medidas boas, e a regra pede 15. A busca não chegou a ser testada. |
| Asteroides | 1 pedaço de céu com busca própria, e 131 asteroides na fila do "Adote" | cinco respostas para cada um dos 131 asteroides da fila | ZTF, no IRSA; JPL; SkyBoT; Minor Planet Center; SSOIS, só à mão, como segunda olhada | nenhuma |
| Mundos | 60 faixas da Lua, 3.998 km² | 99,99% da Lua | LRO, câmera NAC | Mars Reconnaissance Orbiter, câmera CTX (tentada): as fotos de Marte. Testada em 30/12/2026 e desligada: no ajuste, achou 43 de 120 impactos conhecidos com no máximo um alarme falso, e precisava de 60. |

## Planetas

**Olha:**

- As tabelas da NASA, do Exoplanet.eu e do Open Exoplanet Catalogue, procurando números que não combinam entre si
- Todo dia, só as linhas novas ou alteradas desses três catálogos
- Os artigos que a NASA cita, procurando errata que o catálogo não viu

| Não olha | Por quê | Quanto |
| --- | --- | ---: |
| Artigos que não deu para conferir | São de lugares sem busca por revista, volume e página, como o arXiv | 150 de 2.760 |
| Erratas achadas e não lidas | O site da revista estava fora do ar ou o texto é fechado | 4 |
| Casos resolvidos só com os números | Ninguém abriu o artigo. Um sorteio de 30 não achou erro escondido, e isso ainda permite até 11,6% | 270 |
| Artigos que só os outros dois catálogos usam | A lista de artigos vem da NASA | não contado |
| Número antigo que ficou depois de uma errata | A busca diária não abre o artigo. Só a caçada das erratas vê isso | não se conta |
| Planeta sem massa ou sem tamanho | Não há com o que comparar | não contado |

## Testemunha

**Olha:**

- As fotos do telescópio ZTF, nos dias antes do primeiro registro de cada estrela que explodiu
- Todo dia, a noite do ZTF que se abriu ao público, e a fila do que ficou para trás
- Os filmes do satélite TESS, em uma caçada só

| Não olha | Por quê | Quanto |
| --- | --- | ---: |
| Supernovas da mesma lista | Cada uma leva minutos. A caçada que começou em 30/12/2026 é das 681 mais brilhantes | 8.319 |
| Supernovas que saíram antes das fotos | Pela página do TNS, o ZTF foi o primeiro a ver, ou a data não serve para a pergunta | 127 |
| Supernovas já procuradas, sem nenhuma foto boa no período | O ZTF não passou por ali, muitas vezes porque o Sol estava perto | 43 |
| Filmes do TESS cegos | A luz espalhada da Terra e da Lua cobre a estrela | 84 de 113 |
| O céu do sul, abaixo de 28 graus | O ZTF fica na Califórnia e não vê | não contado |
| Fotos de amadores | O AstroBin não faz buscas para outros projetos, e cada foto tem dono | não se conta |
| Estrelas fracas, perto do limite da foto | O corte é alto de propósito, porque ninguém está olhando | não se conta |

## Estrelas

**Olha:**

- As chapas de vidro de Harvard, do fim do século 19 até 1989, atrás de estrelas que explodiram ou sumiram
- Todo dia, as estrelas que mudaram nesta semana nos avisos do ZTF e não estão em lista nenhuma de variáveis

| Não olha | Por quê | Quanto |
| --- | --- | ---: |
| Estrelas fora do sorteio de 500 | A caçada começou pelos tipos que mais explodem ou somem | não contado |
| Estrelas do sorteio que não valeram | Par errado, sem curva nas chapas, ou já vistas antes da regra | 23 |
| Supernovas antigas que não deu para testar | As chapas da época não mostram estrelas tão fracas, ou não se comparam | 60 de 75 |
| Lugares cheios de estrelas | Na chapa uma imagem encosta na outra. É cerca de metade, e quase toda a Via Láctea | não contado |
| De 1989 a 2014 | As chapas de Harvard acabam, e o satélite Gaia ainda não tinha começado | 25 anos |
| O extremo sul do céu | A lista do dia vem do ZTF, que fica na Califórnia | não contado |

## Asteroides

**Olha:**

- As fotos do ZTF tiradas antes do primeiro registro de cada asteroide conhecido, somadas no lugar onde ele devia estar
- Todo dia, os pedaços do "Adote" que já têm cinco respostas de visitantes

| Não olha | Por quê | Quanto |
| --- | --- | ---: |
| A fila do "Adote", antes das cinco respostas | Quem olha primeiro é o visitante. É regra do dono | 131 |
| Asteroides que não couberam na fila | Fotos boas de menos, ou ruído fora do limite | 4 |
| Asteroides próximos da Terra que não servem | Têm fotos antigas de menos, ou a soma ficaria fraca demais | 2.206 de 2.309 |
| O cinturão principal | Só 500 de 41.348 foram sorteados, e 42 servem. O número ao lado é uma conta a partir do sorteio | cerca de 3.500 |
| Asteroide que ninguém conhece | A busca parte de uma órbita já calculada. A procura no escuro existe para um pedaço só | não se conta |

## Mundos

**Olha:**

- Pares de fotos do satélite LRO do mesmo chão da Lua, tiradas com anos de diferença

| Não olha | Por quê | Quanto |
| --- | --- | ---: |
| O resto da Lua | Cada faixa pede duas fotos boas, com o Sol na mesma altura | 37,9 milhões de km² |
| Pares já escolhidos e ainda fechados | A busca diária está desligada: as duas regras falharam nos próprios testes | 234 de 274 |
| Perto dos polos, além de 50 graus | A regra só sorteia lugares até 50 graus. Mais perto dos polos as sombras são longas | quase um quarto da Lua |
| Buracos de menos de 5 metros | Ficam menores que o detalhe da foto | não se conta |
| Marte | Só histórias. Não há busca | não se conta |
