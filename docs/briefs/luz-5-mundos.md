# luz-5-mundos (pasta worlds)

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
