# O ensaio de 29/12/2026

**Tudo aqui é TESTE.** Duas pistas foram postas de propósito em uma cópia do estado do robô. Elas não são achados novos, não entraram em `claims/`, no placar nem no site, e nenhum aviso foi publicado. O resumo de cada rodada fica na página dela no GitHub, também marcado TESTE. O fluxo está em [rhythm.md](rhythm.md).

- `eu-toi-677-mass` é um possível erro que já está em `claims/`: a velocidade na lista é cerca de 560 vezes menor que a do artigo. O certo é ficar de pé.
- `eu-gj-229-orbit` é um alarme falso conhecido: a órbita é de duas anãs marrons, uma em torno da outra, e a conta usou a massa da estrela. O certo é cair.

As duas já eram do gabarito, então acertar aqui não prova nada de novo sobre a IA. O ensaio testa o caminho.

## Os cinco problemas

Todos rodaram no GitHub, com a API de verdade. Em todos, o aviso saiu. O que está entre aspas foi copiado do aviso de cada rodada. O lote atrasado e o site fora do ar rodaram duas vezes: o primeiro ensaio mostrou frases a melhorar, e aqui está a segunda.

| Problema | Como foi provocado | O que o aviso disse | Versão |
| --- | --- | --- | --- |
| [Lote atrasado](https://github.com/klucilla/old-light/actions/runs/52590400397) | O lote foi cancelado antes de a resposta chegar | "O lote da IA atrasou e foi cancelado." "O revisor não falou nesta semana: o lote atrasou e foi cancelado." "2 pistas ficaram sem opinião da IA. Elas entram de novo na semana que vem." | `436008c` |
| [Resposta cortada](https://github.com/klucilla/old-light/actions/runs/52585763035) | A IA só pôde escrever 300 tokens | "O revisor não falou nesta semana: a resposta veio cortada." "2 pistas ficaram sem opinião da IA. Elas entram de novo na semana que vem." | `f402e31` |
| [Site de dados fora do ar](https://github.com/klucilla/old-light/actions/runs/52589567102) | A segunda medida rodou sem internet | "Pista automática "eu-toi-677-mass", de Planetas, hoje: TESTE. Em uma lista mundial, o peso de um planeta não combina com os outros números dele. A segunda medida não deu certo: sem resposta de Exoplanet.eu." "O robô mede de novo amanhã. Se ela continuar sem segunda medida, o próximo aviso pergunta." "Pista automática "eu-gj-229-orbit", de Planetas, hoje: TESTE. Em uma lista mundial, a órbita de um companheiro não combina com os outros números dele. A segunda medida não deu certo: sem resposta de Exoplanet.eu." | `436008c` |
| [Semana sem pista](https://github.com/klucilla/old-light/actions/runs/52582809517) | Nenhuma pista foi posta | "**Nada pede a sua resposta nesta semana.**" "Nenhuma pista nova nesta semana." | `ed0f8fd` |
| [Teto atingido](https://github.com/klucilla/old-light/actions/runs/52584467750) | O teto foi baixado para o que já estava gasto | "O revisor não falou nesta semana: o teto de gasto do mês não deixou." "2 pistas ficaram sem opinião da IA. Elas entram de novo na semana que vem." | `3b74fc1` |

Um problema apareceu sem ser provocado: na [primeira rodada inteira](https://github.com/klucilla/old-light/actions/runs/52582794702), uma das duas medidas não deu certo, porque o Exoplanet.eu não respondeu ao robô. O aviso saiu e disse isso. O motivo da falha não ficou guardado. No mesmo dia, o arquivo da NASA também esteve fora do ar por horas.

## O dinheiro

O ensaio inteiro custou **US$ 0,43**, em 10 lotes, pela soma do livro. Com os US$ 4,80 do gabarito, dezembro está em US$ 5,23, de US$ 10,00.

## O revisor, com os fatos reais da semana

Na [semana sem pista](https://github.com/klucilla/old-light/actions/runs/52582809517), ele leu só os 18 fatos de verdade, e respondeu:

- **não aprovar**, sobre "Mensagem para LROC team, "lroc-change-8-1", ainda não pronta. Falta: A medida do tamanho por quem não viu a primeira, e o sim do dono. Depende de luz-5 e dono." Ainda não daria o sim. Falta a medida do tamanho feita por quem não viu a primeira, e é ela que mostra se o resultado se repete sem influência. Quando essa medida chegar, compare as duas e então decida.
- **não aprovar**, sobre "Proposta 149, "Asteroids: the daily search measures a piece of Adopt after five answers", aberta hoje, com os testes verdes. O próprio texto dela pede para esperar." Os testes estão verdes, mas o próprio texto da proposta pede para esperar. Eu deixaria aberta e só voltaria a ela quando o motivo da espera estiver resolvido.
- **perguntar**, sobre "Proposta 32, "asteroids: twenty new pieces of sky, the rule first", aberta há 2 dias, com os testes verdes, ainda rascunho." Os testes estão verdes, mas a proposta ainda é um rascunho, e o fato não diz por quê. Pergunte o que falta para ela ficar pronta e se a regra da busca já está escrita e fechada antes de olhar os novos pedaços do céu.

**O que o código recusou:** nas 5 rodadas em que ele falou, foram 19 linhas, e o código não recusou nenhuma. A recusa só foi vista nos testes do programa: fato que não existe, link de outro lugar, número que não está no fato, linha repetida, link ou nome no meio do texto, e a palavra "descoberta".

Na primeira rodada inteira, ele disse "aprovar" para uma pista que os dois modelos tinham acabado de derrubar. Ele está no mesmo lote e não lê a opinião deles. O aviso passou a dizer isso ao lado da linha.

## O aviso de exemplo

Saiu [desta rodada](https://github.com/klucilla/old-light/actions/runs/52588358894), na versão `f402e31`, sem nenhuma mudança à mão.

---

## TESTE. Isto é um ensaio, e não um aviso de verdade

As pistas marcadas TESTE foram postas aqui de propósito. Elas não são achados e não contam em lugar nenhum.

### A semana do Old Light, de 28/12/2026

**Pedem a sua resposta: 1, 2.** Responda pelo número, por exemplo "sim para 1". Sem resposta, nada sai e nada muda.

Uma pista é automática: um programa achou, por uma regra escrita antes, e ninguém conferiu ainda.

#### Pistas

1. Pista automática "eu-toi-677-mass", de Planetas, hoje: TESTE. Em uma lista mundial, o peso de um planeta não combina com os outros números dele. Medida de novo no mesmo dia, ela continua lá. [ver](https://arxiv.org/abs/2402.07346)
   - Sonnet: **procurou e não derrubou**. Número que parece errado: speed of the star, pulled by the planet: 0.2 m/s. O artigo do link dá a velocidade da estrela como 112.9 m/s no ajuste combinado, e 112.3 m/s em cada ajuste separado. A linha traz 0.2 m/s. A massa do planeta na linha, 1.234 massas de Júpiter, é a mesma do artigo. Então a massa não é o número que parece errado.
   - Para dar o passo seguinte, responda sim: uma sessão confere com os quatro testes.
2. Pista automática "eu-gj-229-orbit", de Planetas, hoje: TESTE. Em uma lista mundial, a órbita de um companheiro não combina com os outros números dele. Medida de novo no mesmo dia, ela continua lá. [ver](https://arxiv.org/abs/2410.11953)
   - Sonnet: **acha que cai**. Nesta órbita de 12,1 dias, GJ 229 Bb não gira diretamente em torno da estrela. Ela e outra anã marrom, Ba, giram uma em torno da outra. O artigo dá um período de 12,134 dias e um semieixo maior de 0,0424 UA para esse par. Os dois concordam com a linha.
   - Opus, sem saber que o Sonnet olhou: **acha que cai**. Gliese 229 Bb não dá a volta na estrela a cada 12,1 dias. Ele gira com outra anã marrom, Gliese 229 Ba, e o par junto é que gira em torno da estrela. A checagem usou a massa da estrela, 0,544 sóis, para calcular a órbita esperada. Para este objeto a fórmula pede a massa do par de anãs marrons, cerca de 72,5 Júpiteres, que é bem menor, e por isso a órbita real é mais apertada.
   - Para dar o passo seguinte, responda sim: uma sessão confere com os quatro testes.

#### Procurado na semana

Planetas: 2 linhas de TESTE; Testemunha: 9 lugares onde uma estrela explodiu; Estrelas: 7 estrelas que mudaram nesta semana.
Sem busca nesta semana: Asteroides, Mundos.

#### Asteroides conhecidos, vistos em foto mais antiga

Nenhum nesta semana.

#### Prontas, e só saem com o seu sim

Nenhuma.

#### Propostas abertas no GitHub

3. Proposta 32, "asteroids: twenty new pieces of sky, the rule first", aberta há 2 dias, com os testes verdes, ainda rascunho. [ver](https://github.com/klucilla/old-light/pull/32)
4. Proposta 149, "Asteroids: the daily search measures a piece of Adopt after five answers", aberta hoje, com os testes verdes. O próprio texto dela pede para esperar. [ver](https://github.com/klucilla/old-light/pull/149)
5. Proposta 186, "Turn on the weekly hour", aberta hoje, com os testes rodando, ainda rascunho. O próprio texto dela pede para esperar. [ver](https://github.com/klucilla/old-light/pull/186)

#### À espera de resposta de fora

6. Exoplanet.eu: a mensagem "exoplanet-eu-2" saiu há 2 dias, o catálogo já corrigiu uma parte. [ver](https://github.com/klucilla/old-light/blob/main/modules/planets/drafts/exoplanet-eu-2.md)
7. Exoplanet.eu: a mensagem "exoplanet-eu" saiu há 2 dias, sem resposta ainda. [ver](https://github.com/klucilla/old-light/blob/main/modules/planets/drafts/exoplanet-eu.md)
8. NASA Exoplanet Archive: a mensagem "nasa-email" saiu há 2 dias, sem resposta ainda. [ver](https://github.com/klucilla/old-light/blob/main/modules/planets/drafts/nasa-email.md)
9. Open Exoplanet Catalogue: a mensagem "open-exoplanet-catalogue" saiu há 2 dias, sem resposta ainda. [ver](https://github.com/klucilla/old-light/blob/main/modules/planets/drafts/open-exoplanet-catalogue.md)

#### Mensagens que ainda esperam outra coisa

10. Mensagem para Minor Planet Center, "2020-01-14", ainda não pronta. Falta: Outra noite que confirme. Procuramos em três, e nenhuma confirma. Depende de luz-4, se houver outra noite com fotos. [ver](https://github.com/klucilla/old-light/blob/main/modules/asteroids/drafts/2020-01-14.md)
11. Mensagem para Exoplanet.eu, "exoplanet-eu-3", ainda não pronta. Falta: O catálogo terminar esta rodada: ele ainda está mexendo nas linhas das duas primeiras mensagens. Depende de Exoplanet.eu. [ver](https://github.com/klucilla/old-light/blob/main/modules/planets/drafts/exoplanet-eu-3.md)
12. Mensagem para NASA Exoplanet Archive, "nasa-second-email", ainda não pronta. Falta: A resposta à primeira mensagem. Depende de NASA Exoplanet Archive. [ver](https://github.com/klucilla/old-light/blob/main/modules/planets/drafts/nasa-second-email.md)
13. Mensagem para Open Exoplanet Catalogue, "open-exoplanet-catalogue-2", ainda não pronta. Falta: A resposta à primeira mensagem. Depende de Open Exoplanet Catalogue. [ver](https://github.com/klucilla/old-light/blob/main/modules/planets/drafts/open-exoplanet-catalogue-2.md)
14. Mensagem para Central Bureau for Astronomical Telegrams, "sn-1986g", ainda não pronta. Falta: Uma segunda foto. Procuramos em dez arquivos e não achamos. Depende de luz-3, se aparecer outro arquivo de fotos. [ver](https://github.com/klucilla/old-light/blob/main/modules/stars/drafts/sn-1986g.md)
15. Mensagem para Transient Name Server, "early-photos-2", ainda não pronta. Falta: Medir de novo no serviço do ZTF, nas mesmas fotos. Sai depois da outra mensagem ao mesmo registro. Depende de você: rodar o comando do ZTF, quando der. Este aviso só lembra, e não pede. [ver](https://github.com/klucilla/old-light/blob/main/modules/witness/drafts/early-photos-2.md)
16. Mensagem para Transient Name Server, "early-photos", ainda não pronta. Falta: Medir de novo no serviço do ZTF, nas mesmas fotos. Depende de você: rodar o comando do ZTF, quando der. Este aviso só lembra, e não pede. [ver](https://github.com/klucilla/old-light/blob/main/modules/witness/drafts/early-photos.md)
17. Mensagem para Transient Name Server, "sn-2024jz", ainda não pronta. Falta: Medir de novo no serviço do ZTF. Se ele não confirmar, não sai. Depende de você: rodar o comando do ZTF, quando der. Este aviso só lembra, e não pede. [ver](https://github.com/klucilla/old-light/blob/main/modules/witness/drafts/sn-2024jz.md)
18. Mensagem para LROC team, "lroc-change-8-1", ainda não pronta. Falta: A medida do tamanho por quem não viu a primeira, e o sim do dono. Depende de luz-5 e dono. [ver](https://github.com/klucilla/old-light/blob/main/modules/worlds/drafts/lroc-change-8-1.md)

#### O que faltou ou deu errado

19. O robô "ai-key" falhou 1 de 3 vezes na semana. A última rodada funcionou. [ver](https://github.com/klucilla/old-light/actions/runs/52564462686)
20. Testemunha: em 3 casos um site de dados não respondeu nesta semana, e eles não contam como procurados. [ver](https://github.com/klucilla/old-light/tree/daily/searches)

#### Gasto

21. US$ 0,18 nesta semana, e US$ 5,21 no mês, de US$ 10,00.

#### O que o revisor diria (é uma IA, e não decide)

22. Sobre o item 1: **perguntar**. A pista está marcada como teste, então pergunte primeiro se ela é para valer. Falta também saber qual peso está na lista e qual está no artigo original. Medir de novo no mesmo dia mostra que a diferença continua lá, mas não diz qual número está errado. Ele falou sem ver a opinião da IA que está no item 1. [ver](https://arxiv.org/abs/2402.07346)
23. Sobre o item 2: **perguntar**. Esta também está marcada como teste, e convém confirmar se pede mesmo uma decisão sua. Pergunte qual número da órbita não combina e o que o artigo original diz sobre ele. Sem isso, não dá para saber se o erro é da lista ou da nossa conta. Ele falou sem ver a opinião da IA que está no item 2. [ver](https://arxiv.org/abs/2410.11953)
24. Sobre o item 5: **não aprovar**. Ainda não: a proposta é um rascunho, os testes não terminaram e o próprio texto dela pede para esperar. Volte a olhar quando ela deixar de ser rascunho e os testes passarem. [ver](https://github.com/klucilla/old-light/pull/186)
25. Sobre o item 4: **não aprovar**. Os testes passaram, mas isso não basta: o próprio texto da proposta pede para esperar. Antes de dizer sim, veja no texto o que ela está esperando e se isso já aconteceu. [ver](https://github.com/klucilla/old-light/pull/149)
26. Sobre o item 18: **não aprovar**. Seu sim faz parte do que falta, mas ainda não é a hora. Primeiro, alguém que não viu a primeira medida precisa medir o tamanho de novo. Assim você decide com uma conferência independente na mão. [ver](https://github.com/klucilla/old-light/blob/main/modules/worlds/drafts/lroc-change-8-1.md)
