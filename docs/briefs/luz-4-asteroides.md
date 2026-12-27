# luz-4-asteroides (pasta asteroids)

Pergunta: tem um asteroide escondido neste ruído?

Cena: uma foto cheia de chuvisco. A pessoa escolhe direção e velocidade, as fotos se somam na placa de vídeo dela e, no rumo certo, o asteroide acende enquanto as estrelas viram riscos.

Dados: comece pelos exemplos do KBMOD (github.com/dirac-institute/kbmod, pasta data/small). Depois, imagens públicas de um campo pequeno.

Gabarito: recuperar asteroides falsos plantados por você e pelo menos um real, já conhecido e fraco demais para uma foto só.

Depois: campanha com voluntários, cada visitante processando um pedaço.

Cuidado: só use a placa de vídeo de alguém depois de um clique em "ajudar", com botão de parar. Nada vai ao MPC sem o meu sim.

---

Leia antes de começar: [docs/research/asteroids.md](../research/asteroids.md)

---

## Rodada 3: a caçada (27/12/2026)

Nesta ordem:

1. **O candidato em outra noite.** Área e velocidades com commit antes de olhar. Não achar também é resultado.
2. **A placa de vídeo:** a soma em WebGPU, o mesmo código no site e no PC. A placa é AMD (RX 7800 XT), então nada de CUDA. O gabarito tem de bater com o do numpy: 3 de 3 conhecidos, 12 de 12 plantados e 0 alarme falso. Meça o tempo dos dois.
3. **Os 10 asteroides do "Adote":** quantos aparecem? A receita da fila está em `docs/next-phase.md`. Fora das listas de risco da NASA (Sentry) e da ESA. Esse número decide se a ideia funciona.
4. **20 pedaços novos de céu,** com a lista dos pedaços no commit antes de baixar. Apague as fotos de cada pedaço depois de conferir.

A placa de vídeo é sua nesta rodada. Nada vai ao MPC: o pacote fica em `modules/asteroids/drafts/` e o dono envia.

**Vitrine:** 5 exemplos, cada um abaixo de 1,5 MB. O primeiro já está no ar, mas a pasta de dados tem 3,3 MB: emagreça.
