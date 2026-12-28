# luz-3-estrelas (pasta stars)

## Agora: o acervo de 60 histórias (28/12/2026)

A ordem do dono e a regra do acervo estão em [many-people.md](../many-people.md). Leiam inteiro antes de começar: vale mais que o resto deste arquivo. O que é só de vocês:

- Faltam 38, e 10 das 16 de hoje repetem a pergunta de outra: escrevam uma pergunta própria para cada uma, ou troquem a história.
- Ideias para puxar: estrelas que explodiram e cuja nuvem cresce de uma foto para outra, como Cassiopeia A e o Caranguejo; o eco de luz de V838 Monocerotis; Eta Carinae; Betelgeuse, que escureceu em 2019 e 2020; nebulosas que mudam de forma; estrelas que correm; jatos de estrelas bebês em movimento; o centro da galáxia, com estrelas girando em volta de algo que não se vê; a primeira foto de uma estrela e a de hoje.
- As placas de Harvard são a sua marca. Usem também cor: hoje todas as capas são um ponto preto em fundo claro.

---

Pergunta: o que esta estrela fez em 130 anos?

Cena: T Coronae Borealis. A faixa de luz anda de 1890 até hoje, a curva se desenha à tinta e a estrela brilha conforme o ano, com som opcional. Em 1946 ela explode.

Dados: chapas de Harvard (DASCH DR7), API pública sem chave: https://api.starglass.cfa.harvard.edu/public/dasch/dr7/ (querycat, lightcurve, cutout). Documentação: https://dasch.cfa.harvard.edu/dr7/web-apis. O limite é por IP, então guarde em cache. Parte moderna: ASAS-SN, ZTF e Gaia.

Gabarito: reencontrar dez estrelas variáveis conhecidas e não inventar mudança em dez estáveis. Se as chapas não pegaram o pico de 1946, diga na tela.

Depois: procurar variáveis que ainda não estão no catálogo VSX, da AAVSO. É aqui que uma estrela pode ganhar o meu nome. O envio é meu.

Cuidado: trocar de telescópio ou de chapa cria mudança de brilho falsa. Toda curva mostra a margem de erro.

---

## Nota da luz-0-maestro, 27/12/2026

O texto acima é o original. Até 11/12/2026 não havia registro de nova explosão da T Coronae Borealis. Confira de novo antes de publicar qualquer frase sobre a próxima.

---

Leia antes de começar: [docs/research/stars.md](../research/stars.md)

---

## Rodada 3: a caçada (27/12/2026)

500 estrelas, juntando as chapas de Harvard e o Gaia DR4. Procure explosões e sumiços.

1. Escreva como as 500 são escolhidas, o que conta como explosão e o que conta como sumiço. Commit antes de baixar as curvas.
2. **Mudança lenta menor que 0,2 magnitude por século não conta.** Troca de telescópio ou de chapa cria isso sozinha.
3. Sumiço só vale se a chapa chegava fundo o bastante para mostrar a estrela. Explosão só vale em mais de uma chapa, ou numa só com a imagem recortada, olhada e sem defeito.
4. Alarme falso: a mesma busca em estrelas estáveis e em posições vazias do céu.
5. O Gaia DR4 já entrou na primeira cena: use o mesmo caminho. Onde ele não tiver a curva de uma estrela, diga quantas ficaram só com as chapas.
6. Já conhecida? VSX, SIMBAD e ADS.

O limite da API de Harvard é por IP: cache sempre.

**Vitrine:** 5 exemplos. A T Coronae Borealis já é o primeiro.

## Rodada 4 (27/12/2026)

O texto do dono está no começo de [next-phase.md](../next-phase.md) e vale mais que este. Os números que ele deu são a conta dele: refaça e diga se bate.

**A caçada: chapas de Harvard de antes da descoberta.** Supernovas antigas que uma chapa pegou antes de alguém notar.

1. A lista antiga é https://www.cbat.eps.harvard.edu/lists/Supernovae.html, até 1989 e até mag 15: 180 supernovas. A conta do dono: 57 com chapa digitalizada e funda o bastante nos 30 dias anteriores, 34 em 10 dias e 18 em 3 dias.
2. Regra com commit antes de abrir qualquer chapa. **Comece pelas 18.**
3. Gabarito: SN 1895B.
4. Alarme falso: as mesmas chapas em lugares vizinhos sem nada e chapas de meses antes, no mesmo lugar.
5. **Já é conhecido?** Muita chapa foi conferida na época. Procure as circulares (IAUC, Harvard Bulletin, Harvard Announcement Cards) e os artigos de cada uma antes de chamar de candidato. O que ficar sem ler vai para "What was not read".

O recorte vai para o repositório, a chapa inteira não. O limite da API de Harvard é por IP: cache sempre. A luz-2 procura supernova em outros arquivos. Se acharem a mesma, avisem a luz-0-maestro.
