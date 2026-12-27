# Próxima fase

## Rodada 3: caçar de verdade

Texto do dono, 27/12/2026, copiado sem mudar nada. **Vale mais que qualquer texto mais antigo, aqui e no `CLAUDE.md`.**

> Resposta à PARADA 2: aprovada. As cinco sessões caçam ao mesmo tempo, cada uma nos processadores que já tem. A placa de vídeo fica com a luz-4.
>
> O objetivo do projeto é achar coisas novas. O desfile de exemplos é a vitrine da caçada, não o contrário.
>
> Maestro: antes de distribuir, grave este bloco em docs/next-phase.md e ajuste o CLAUDE.md. Ele vale mais que o texto antigo.
>
> **A. PÁGINAS (maestro)**
>
> 1. Página inicial: a primeira tela continua (Cruzeiro do Sul e o nome). Logo abaixo, cinco cartões, um por projeto, só com a imagem em movimento e a pergunta, sem parágrafos. No computador, os cinco cabem em uma tela. No celular, em duas no máximo. Tocar em qualquer parte do cartão abre a página do projeto. Anime só o cartão que está na tela.
> 2. Cada projeto fica na sua página, com nome: /planets, /witness, /stars, /asteroids, /worlds. Mais tarde, /adopt.
> 3. Dentro de cada página, um assunto só, em desfile. Passar o dedo para cima (ou roda do mouse, setas para cima e para baixo, espaço) traz outro exemplo do mesmo assunto, em tela cheia. O gesto de lado continua sendo da faixa de luz. No fim, um convite para a próxima página.
> 4. A tela do exemplo tem só a imagem, uma frase curta e o selo. Um botão "Como sabemos?" abre números, limites e fontes.
> 5. Modo contemplar: o mesmo desfile sozinho, com botão de parar.
> 6. Placar em cada página, com número real: "Procuramos em X. Candidatos: Y. Confirmados por outras pessoas: Z." Zero também aparece. A inicial mostra a soma dos cinco em uma linha.
> 7. As ações de digitar um planeta (Planetas) e informar onde e quando fotografou (Testemunha) saem do plano, porque não passam no teste da avó.
>
> **B. CAÇADA (cada sessão, com o gabarito que já passou)**
>
> 8. luz-4-asteroides, nesta ordem: o candidato em outra noite, a placa de vídeo, os 10 asteroides do "Adote" (quantos aparecem?) e 20 pedaços novos de céu.
> 9. luz-1-planetas: a mesma conferência em outras colunas (temperatura, tamanho, massa, distância) e em mais dois catálogos públicos.
> 10. luz-3-estrelas: 500 estrelas, juntando as chapas de Harvard e o Gaia DR4. Procure explosões e sumiços. Mudança lenta menor que 0,2 magnitude por século não conta.
> 11. luz-5-mundos: primeiro um teste cego em uma faixa nova, depois 10 faixas da Lua.
> 12. luz-2-testemunha: 50 supernovas próximas. Procure foto pública de antes da primeira detecção registrada no TNS.
> 13. Em toda caçada: regras com commit antes de olhar, alarme falso medido, e busca no ADS e nas listas oficiais antes de chamar de candidato. Não achar nada também vai para o placar. Apague o arquivo bruto de cada pedaço já conferido.
>
> **C. VITRINE**
>
> 14. O que a caçada encontrar e já for conhecido vira exemplo do desfile, com o selo "já conhecido". O que não estiver em lista nenhuma vai para claims/, com o selo "candidato".
> 15. Teste da avó: se em 3 segundos a imagem não der vontade de perguntar "o que é isso?", fica fora do desfile.
> 16. Cada exemplo tem número com fonte, foto com crédito e permissão de uso, e aviso no que for desenho nosso. Site inteiro abaixo de 500 MB, cada exemplo abaixo de 1,5 MB.
>
> **D. ENVIO OFICIAL**
>
> 17. Nenhuma chave de envio fica guardada, nem no GitHub nem no PC. O ambiente registro-oficial sai do plano. Achado pronto vira um pacote no formato do site oficial, e vocês me avisam. Eu envio pelo formulário, com a minha conta.
> 18. O MPC aceita envio sem chave. Ponham um hook PreToolUse em .claude/settings.json que barre os endereços de envio do MPC (submit_psv e submit_xml) e a API de envio do TNS, em comandos e em arquivos de código. Só passam os de teste (submit_psv_test, submit_xml_test e a sandbox do TNS). Testem com um echo do endereço, que não envia nada, e me mostrem que barrou. Depois, cada sessão traz a main para a sua branch.
>
> **E. ACERTOS**
>
> 19. Servidor do "Adote": Cloudflare Workers com D1, como o maestro sugeriu. Só depois da medida dos 10 asteroides, e eu crio a conta.
> 20. luz-5: em modules/worlds/tests/test_worlds.py, a cratera foi publicada em 2010, não em 2024. A página da LROC é de 27/07/2010.
>
> PARADA 2B: 5 exemplos por página, a página inicial nova e o primeiro placar no ar. Publiquem e parem, para eu ver no celular.

---

O que vem abaixo foi decidido antes, no mesmo dia. **Continua só registro: nada daqui começa antes de a Rodada 3 pedir.** Os trechos que a Rodada 3 derrubou já saíram.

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

**Primeiro passo, da luz-4-asteroides**, já na Rodada 3, depois do candidato e da placa de vídeo: pegar 10 asteroides da fila com órbita boa o bastante para a busca caber em poucos MB e medir quantos aparecem. Esse número decide se a ideia funciona.

**Onde guardar as respostas.** Decidido: Cloudflare Workers com D1, só depois da medida dos 10 asteroides. O dono cria a conta. Nada foi criado. Limites lidos nas páginas oficiais em 27/12/2026:

| Opção | De graça | Pede cartão? | Se passar do limite | Ponto fraco |
| --- | --- | --- | --- | --- |
| [Cloudflare Workers](https://developers.cloudflare.com/workers/platform/limits/) com [D1](https://developers.cloudflare.com/d1/platform/pricing/) | 100 mil visitas e 100 mil linhas gravadas por dia, 5 GB | [não](https://workers.cloudflare.com/) | dá erro até o dia seguinte, sem cobrar | é preciso escrever um programa pequeno |
| [Firebase Firestore](https://firebase.google.com/docs/firestore/quotas) | 20 mil gravações e 50 mil leituras por dia, 1 GB | [não](https://firebase.google.com/docs/projects/billing/firebase-pricing-plans) | para de funcionar, sem cobrar. As páginas oficiais divergem: volta no dia seguinte ou só no mês seguinte | é do Google, e o navegador fala direto com o banco |
| [Deno Deploy](https://deno.com/deploy/pricing) | 1 milhão de visitas por mês, 1 GB | não achado na página oficial | não conferido | menos conhecido |
| [Supabase](https://supabase.com/pricing) | 500 MB, 2 projetos | não achado na página oficial | não conferido | o projeto dorme depois de 1 semana sem uso |

Por que essa: não pede cartão, não dorme e, se passar do limite, para em vez de cobrar.

## Uma ação do visitante por página

| Página | O que a pessoa faz |
| --- | --- |
| Estrelas | escolhe uma estrela |
| Asteroides | ajuda com a placa de vídeo |
| Mundos | marca o que mudou entre duas fotos |

Planetas e Testemunha ficam só com o desfile.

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

## Faixa amarela: o dono envia

TNS, MPC, VSX e NASA. As sessões montam o pacote no formato de cada site, em `modules/<pasta>/drafts/`, e param. O dono envia pelo formulário, com a conta dele.

- Nenhuma chave de envio fica guardada, nem no GitHub nem no PC.
- No TNS, só achado seguro, visto em mais de uma imagem.
- Teste de envio só nas áreas de teste do TNS e do MPC. O hook em `.claude/hooks/` barra as outras.

## Chaves

- As de consulta (`ADS`, `STARGLASS`, `ATLAS`) ficam nos segredos do repositório. O workflow manual `check-keys` testa as três.
- Nunca escreva chave em arquivo, log, PR ou chat.

## Autor

O dono do projeto, ORCID [0009-0002-4519-5457](https://orcid.org/0009-0002-4519-5457). Uso de IA sempre declarado.

## GPU e CPU de voluntários

1. Primeiro pelo site, com botão de ajudar e de parar.
2. BOINC Central, depois que o gabarito de asteroides passar.
3. Cada pedaço vai para dois voluntários, com asteroides falsos plantados para conferir.

## Pontos a resolver antes de começar

Notas da luz-0-maestro, 27/12/2026.

- **A regra "Sem servidor" do `CLAUDE.md`** muda quando as respostas dos visitantes começarem a ser guardadas.
- **CC BY 4.0 vale só para o que é nosso.** Fotos e tabelas de Harvard, NASA, ESA, Pan-STARRS e outros seguem os termos de cada um. As estrelas do globo da Testemunha são do catálogo Hipparcos, da ESA, que não permite uso comercial (CC BY-NC 3.0 IGO). A base precisa dizer o que é de quem. O código continua em Apache 2.0.
- **O MPC verifica quem envia.** Sem essa verificação, ele não processa achados em arquivos públicos. É um pedido do dono, com antecedência. Ver [asteroids.md](research/asteroids.md).
- **PR aberto pelo robô espera um clique.** Com o token padrão do Actions, os testes desse PR ficam parados até alguém com acesso clicar em "Approve workflows to run" ([regra do GitHub](https://docs.github.com/en/actions/concepts/security/github_token)).
- **Tarefa agendada pode parar.** O GitHub desliga as agendadas de um repositório público depois de 60 dias sem atividade.
