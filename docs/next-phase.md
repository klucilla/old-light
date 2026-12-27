# Próxima fase

Decidido pelo dono em 27/12/2026. **Só registro: nada daqui começa antes da PARADA 2.**

## Primeira ferramenta para visitantes: "Adote um asteroide"

Para quem não entende nada de astronomia e se encanta com o que vê. Vale a regra "teste da avó", do `CLAUDE.md`.

**O caminho**

1. Escolher pela história: o tamanho comparado com coisas do dia a dia e a data da descoberta.
2. Assistir às fotos se somando.
3. Responder a uma pergunta só: "Você vê um ponto no círculo?"
4. Levar uma certidão com o nome e um vídeo. O nome fica só no aparelho da pessoa.

**Só inéditos.** A pessoa nunca vê uma busca que já tem resposta. Entram dois tipos:

- Foto antiga nunca olhada de um asteroide próximo da Terra que já tem nome.
- Pedaço de céu nunca procurado, onde pode surgir um sem nome.

Antes de entrar na fila, confira no MPC e nos nossos registros se alguém já achou. Na tela, diga "até onde sabemos".

**A fila**

- Cada pedaço passa por 5 pessoas e sai. No ar ficam até 100 pedaços.
- Se acabar, a página diz que acabou por hoje. Não repete.
- Uma exceção: um exemplo real e conhecido, de 5 segundos, marcado como "exemplo".

**Quando não aparece nada.** Muitas buscas vão terminar sem ponto. Assistir tem de ser bonito por si só, e o final precisa valer: "Você está entre as primeiras pessoas a procurar aqui".

**Modo contemplar.** Tela cheia. O programa procura sozinho, um pedaço depois do outro, com um som discreto quando algo aparece. Botão de parar sempre visível.

**Sem susto.** Só entram asteroides fora das listas de risco da NASA (Sentry) e da ESA, e a tela diz isso.

**Por trás**

- **Gabarito, só nos testes e nunca na tela:** achar de novo o 2021 DG1 e o 2025 FU24, que [um artigo](https://arxiv.org/abs/2510.07588) já encontrou em fotos antigas do ZTF.
- **De onde vem a fila:** o mesmo artigo conta 2.676 asteroides próximos da Terra com chance de estar nessas fotos. Não achamos a lista publicada, então refaça a conta com a base da NASA/JPL. A receita dele: descobertos depois do começo do ZTF, com 5 fotos ou mais em que o brilho basta para entrar nos catálogos de sinal fraco.
- **"Confira um achado" é o motor:** todo ponto passa pelos testes de real, já conhecido ou acaso antes de entrar em `claims/`.

**Primeiro passo, da luz-4-asteroides**, depois do candidato e da placa de vídeo: pegar 10 asteroides da fila com órbita boa o bastante para a busca caber em poucos MB e medir quantos aparecem. Esse número decide se a ideia funciona.

**Onde guardar as respostas.** Vai exigir um servidor pequeno, gratuito e fora dos servidores do dono. Nada foi criado. Limites lidos nas páginas oficiais em 27/12/2026:

| Opção | De graça | Pede cartão? | Se passar do limite | Ponto fraco |
| --- | --- | --- | --- | --- |
| [Cloudflare Workers](https://developers.cloudflare.com/workers/platform/limits/) com [D1](https://developers.cloudflare.com/d1/platform/pricing/) | 100 mil visitas e 100 mil linhas gravadas por dia, 5 GB | [não](https://workers.cloudflare.com/) | dá erro até o dia seguinte, sem cobrar | é preciso escrever um programa pequeno |
| [Firebase Firestore](https://firebase.google.com/docs/firestore/quotas) | 20 mil gravações e 50 mil leituras por dia, 1 GB | [não](https://firebase.google.com/docs/projects/billing/firebase-pricing-plans) | para de funcionar, sem cobrar. As páginas oficiais divergem: volta no dia seguinte ou só no mês seguinte | é do Google, e o navegador fala direto com o banco |
| [Deno Deploy](https://deno.com/deploy/pricing) | 1 milhão de visitas por mês, 1 GB | não achado na página oficial | não conferido | menos conhecido |
| [Supabase](https://supabase.com/pricing) | 500 MB, 2 projetos | não achado na página oficial | não conferido | o projeto dorme depois de 1 semana sem uso |

Sugestão da luz-0-maestro: Cloudflare Workers com D1. Não pede cartão, não dorme e, se passar do limite, para em vez de cobrar.

## Uma ação do visitante por página

| Página | O que a pessoa faz |
| --- | --- |
| Planetas | digita um planeta e confere os números |
| Testemunha | diz onde e quando fotografou o céu |
| Estrelas | escolhe uma estrela |
| Asteroides | ajuda com a placa de vídeo |
| Mundos | marca o que mudou entre duas fotos |

## Toda semana, sozinho

O GitHub Actions baixa dados novos, refaz as contas e abre um PR com os candidatos. Só código, sem IA e sem custo.

## Faixa verde: publica sozinho

Site, GitHub, base aberta (CC BY 4.0) e uma versão por mês no Zenodo. O Zenodo já está ligado a este repositório: cada release do GitHub vira um DOI permanente.

Um achado só entra se passar nos quatro testes:

1. O gabarito do módulo.
2. A conta refeita do zero por uma sessão que não viu a primeira.
3. Busca no ADS e nas listas oficiais, para ver se já é conhecido.
4. Alarme falso medido.

Sai sempre como "candidato" ou "possível erro", com o aviso "conferido por IA, ainda não por outras pessoas".

Antes do primeiro release:

- Criar o `CITATION.cff` com nome, ORCID e licença.
- Ajustar no `CLAUDE.md` a regra "nada sai do repositório sem o sim do dono": o Zenodo vira exceção. Até lá, nenhuma sessão cria release.

## Faixa amarela: espera a aprovação do dono

TNS, MPC, VSX e NASA. O robô monta o pacote no formato de cada um e para.

- Ambiente do GitHub chamado `registro-oficial`, com aprovação obrigatória do dono e sem bloquear autoaprovação. Nenhuma sessão aprova por ele.
- TNS e MPC saem sozinhos depois do sim.
- VSX e NASA são formulários: o texto fica pronto para o dono colar.
- No TNS, só achado seguro, visto em mais de uma imagem.
- Teste de envio só nas áreas de teste do TNS e do MPC.

## Chaves

- As de consulta (`ADS`, `STARGLASS`, `ATLAS`) ficam nos segredos do repositório. O workflow manual `check-keys` testa as três.
- A de envio do TNS fica só no ambiente `registro-oficial`.
- Nunca escreva chave em arquivo, log, PR ou chat.

## Autor

O dono do projeto, ORCID [0009-0002-4519-5457](https://orcid.org/0009-0002-4519-5457). Uso de IA sempre declarado.

## GPU e CPU de voluntários

1. Primeiro pelo site, com botão de ajudar e de parar.
2. BOINC Central, depois que o gabarito de asteroides passar.
3. Cada pedaço vai para dois voluntários, com asteroides falsos plantados para conferir.

## Pontos a resolver antes de começar

Notas da luz-0-maestro, 27/12/2026.

- **Duas ações pedem o que o "teste da avó" proíbe.** Em Planetas, digitar um planeta e conferir números. Na Testemunha, dizer onde e quando fotografou. Falta o dono decidir como ficam.
- **A regra "Sem servidor" do `CLAUDE.md`** muda quando as respostas dos visitantes começarem a ser guardadas.
- **A aprovação é uma regra, não uma trava.** As sessões usam o GitHub com a conta do dono. Tecnicamente, uma delas conseguiria aprovar o `registro-oficial`.
- **CC BY 4.0 vale só para o que é nosso.** Fotos e tabelas de Harvard, NASA, ESA, Pan-STARRS e outros seguem os termos de cada um. As estrelas do globo da Testemunha são do catálogo Hipparcos, da ESA, que não permite uso comercial (CC BY-NC 3.0 IGO). A base precisa dizer o que é de quem. O código continua em Apache 2.0.
- **O MPC verifica quem envia.** Sem essa verificação, ele não processa achados em arquivos públicos. É um pedido do dono, com antecedência. Ver [asteroids.md](research/asteroids.md).
- **PR aberto pelo robô espera um clique.** Com o token padrão do Actions, os testes desse PR ficam parados até alguém com acesso clicar em "Approve workflows to run" ([regra do GitHub](https://docs.github.com/en/actions/concepts/security/github_token)).
- **Tarefa agendada pode parar.** O GitHub desliga as agendadas de um repositório público depois de 60 dias sem atividade.
