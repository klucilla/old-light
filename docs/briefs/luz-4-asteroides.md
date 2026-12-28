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

## Rodada 4 (27/12/2026)

O texto do dono está no começo de [next-phase.md](../next-phase.md) e vale mais que este. Os números que ele deu são a conta dele: refaça e diga se bate.

Nesta ordem:

1. **Prioridade máxima da rodada: o candidato.** Termine a noite de 19/12/2019 e faça o teste da terceira noite, 30/01/2020, com regra e commit antes de abrir as fotos. Não aparecer também é resposta. **Se o ponto passar, avise a luz-0-maestro na hora**, antes de qualquer outra coisa, e prepare o pacote do MPC em `modules/asteroids/drafts/`. Ninguém envia.
2. **O tamanho da fila do "Adote":** só pela lista, sem abrir foto, quantos dos 2.309 entram na mesma regra de `hunts/adopt-10.md`? Se der menos de 100, conte também asteroides do cinturão principal. **As fotos da fila ficam fechadas:** quem olha primeiro é o visitante. Confira o programa em asteroides que já foram olhados.
3. **O "Adote" abrindo no PC.** Feito, e no ar desde 28/12/2026. O plano da página está em `next-phase.md`.
   - O Worker e o banco D1 ficam em `modules/asteroids/adopt-server/` e no PC rodam com `npx wrangler dev`. Não rode `wrangler login` nem `wrangler deploy`: cada versão nova pede o sim do dono, e quem publica é a luz-0-maestro.
   - O banco guarda só o pedaço, a resposta e a hora. Sem nome, e-mail ou IP, nem no registro de erros.
   - Com o servidor desligado, a página continua funcionando. Teste assim também.
   - A página nova precisa de um lugar em `site/pages.ts`. Diga à luz-0-maestro o que precisa, e ela faz.
4. Os 20 pedaços novos de céu ficam para depois destes três.
