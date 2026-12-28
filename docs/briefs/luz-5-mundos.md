# luz-5-mundos (pasta worlds)

## Agora: o acervo de 60 histórias (28/12/2026)

A ordem do dono e a regra do acervo estão em [many-people.md](../many-people.md). Leiam inteiro antes de começar: vale mais que o resto deste arquivo. O que é só de vocês:

- Vocês voltam a trabalhar: faltam 33.
- As 22 de hoje são todas do mesmo robô em Marte. Elas precisam de `cover: "now"`, porque a pergunta fala da terceira foto, e ficam em no máximo 8 por ideia, então agrupem por ideia: pedra estranha, paisagem, marcas do vento.
- Ideias para puxar: crateras novas na Lua e em Marte, antes e depois; avalanches e redemoinhos de Marte; dunas que andam; o gelo que some e volta; os vulcões de Io; Titã, Europa e Encélado; cometas antes e depois de passar perto do Sol; os lugares de pouso na Lua, com as pegadas vistas de cima; os rastros dos robôs; a Terra vista de longe em épocas diferentes.
- A quota do IRSA não é com vocês. Usem os arquivos da NASA, da ESA e da JAXA, lendo a licença de cada um.

---

Pergunta: o que mudou aqui enquanto ninguém olhava?

Cena: a Lua gira, a câmera mergulha num ponto e a faixa de luz troca a foto de 1971 pela de 2009. A cratera nova aparece.

Dados: o par publicado pela equipe da LRO, com uma cratera de uns 10 metros que não está na foto da Apollo 15: https://lroc.im-ldi.com/posts/205. Depois, a API ODE da NASA (https://oderest.rsl.wustl.edu), que cobre Lua, Marte, Mercúrio e Vênus.

Gabarito: alinhar o par e achar essa cratera sem ajuda.

Depois: outros lugares e outros mundos.

Cuidado: sombra diferente imita mudança. Meça o alarme falso antes de mostrar um achado. Siga a regra de crédito das imagens.

---

Leia antes de começar: [docs/research/worlds.md](../research/worlds.md)

---

## Rodada 3: a caçada (27/12/2026)

1. **Acerto rápido:** em `modules/worlds/tests/test_worlds.py`, a cratera foi publicada em 2010, não em 2024. A página da LROC é de 27/07/2010.
2. **Teste cego** em uma faixa nova, que nenhuma regra viu. A regra fica congelada no commit. Se ela falhar, conserte e faça outro teste cego, em outra faixa.
3. **10 faixas da Lua,** só depois de o teste cego passar. A lista das faixas entra no commit antes de baixar.
4. Alarme falso: o mesmo par com a ordem trocada e pares de fotos tiradas com pouco tempo entre elas, onde nada mudou.
5. Já conhecida? A lista de crateras novas da equipe da LROC, os artigos e o ADS.

Sombra diferente imita mudança. Compare fotos com o Sol em posição parecida, ou diga na regra como o corte trata isso.

**Vitrine:** 5 exemplos. A cratera ao lado da Apollo 15 já é o primeiro. Outros mundos valem aqui, se a mudança já for conhecida e a foto puder ser mostrada.

## Rodada 4 (27/12/2026)

O texto do dono está no começo de [next-phase.md](../next-phase.md) e vale mais que este. Os números que ele deu são a conta dele: refaça e diga se bate.

**A caçada: 50 faixas novas da Lua.**

1. Use o que a primeira ensinou: a foto era grossa demais para mostrar um buraco. Agora só entram faixas com **foto mais nítida e pelo menos duas fotos anteriores**.
2. Regra e lista das 50 com commit antes de baixar. Se a regra mudar por causa da foto mais nítida, faça outro teste cego, em faixa que ninguém olhou.
3. **Baixe, confira e apague par a par**, com retomada: se parar no meio, continua do par seguinte.
4. Alarme falso como na primeira.
