# Próxima fase

## Página principal nova (28/12/2026)

O texto do dono, sem mudanças. Ele substitui o pedido anterior de abrir o site com "Hoje".

> PÁGINA PRINCIPAL NOVA, antes da PARADA 5
>
> A página atual confunde quem chega: não diz o que é o projeto, mistura tudo e esconde os jeitos de ajudar. Isto substitui o pedido anterior de abrir com "Hoje".
>
> 1. Em captures/pagina-principal há duas imagens e um patch pronto, feito sobre a 9cbe080. Tipos, 341 testes e build passaram. Os testes e2e não rodaram e precisam ser ajustados. Usem como base, melhorem o código se precisar, mas mantenham a ordem: o que é, novidade de hoje, projetos, como ajudar.
> 2. O menu do topo (Hoje, Projetos, Ajudar) entra em todas as páginas do site.
> 3. "A noite que se abriu hoje" sai da principal e continua em /today/. Coloquem uma chamada pequena para ela em "Também hoje".
> 4. A página diz "todo dia, um robô procura novidade". Só publiquem essa frase quando o robô disparar sozinho pelo relógio. Até lá, digam a data da última coleta.
> 5. Teste da avó: em 5 segundos, na primeira tela do celular, a pessoa sabe o que é o site e o que pode fazer.
> 6. Depois de publicar, mandem captures/pagina-principal para a Lixeira.
>
> Depois da PARADA 5: "O céu da sua cidade nesta noite", na página Hoje. A pessoa escolhe a cidade em uma lista, e a conta é feita no aparelho dela. Sem pedir localização, sem cadastro e sem chave.

A frase do item 4 mora em `site/pages.ts`, na seção `#today`. Ela entrou depois da primeira coleta marcada "woken by clock" na branch `daily`: o relógio esperou as três horas dele e chamou o robô, sem ninguém. As coletas marcadas "woken by workflow_run" vieram de uma atualização do site, e não valem como prova.

## Depois da queda de energia (28/12/2026)

Texto do dono, copiado sem mudar nada.

> A energia caiu por volta das 12h06 e o PC religou às 12h10. Conferi git, arquivos e tabelas, e não achei nada estragado.
>
> 1. Cada sessão confirma que retomou de onde parou. Foto baixada entre 11h55 e 12h06 é baixada de novo antes de virar número.
> 2. luz-1: confirme que apagar g-261-6, lhs-1478 e lhs-3154 do acervo foi de propósito. Se não foi, recupere do git.
> 3. Sim, podem apagar captures/mpc, os três arquivos. Mandem para a Lixeira do Windows, sem apagar de vez.
> 4. O pedido ao MPC está encerrado. A terceira prova fica publicada como está, com o motivo.
> 5. O robô diário ainda não disparou nenhuma vez pelo relógio. Resolvam antes da PARADA 5.
>
> Sigam para a PARADA 5.

O relógio próprio do robô está em [daily.md](daily.md), em "O relógio".

## Respostas do dono (28/12/2026)

Texto do dono, copiado sem mudar nada.

> 1. Servidor do "Adote": SIM. Podem publicar a versão nova do Worker old-light-adopt na minha conta da Cloudflare. Só esse Worker, sem mexer no banco nem em mais nada da conta. Depois confiram /done e a página no celular, sem deixar resposta de teste no banco de verdade. Se algo falhar, voltem para a versão anterior e me contem.
>
> 2. luz-4: SIM às três diferenças propostas em 2025-dd1.md: as primeiras 30 fotos, o período de março de 2018 a fevereiro de 2025 sem o limite das 60 melhores, e só fotos em que a etapa 4 tem com o que comparar. O filtro de estrelas fica fora. Os limites para passar não mudam. Registrem o meu sim e enviem a regra antes do sorteio.
>
> 3. luz-4, mais uma regra, escrita também antes do sorteio: se a prova passar, o pedido ao MPC só segue com pelo menos 2 posições do 2025 DD1, em noites diferentes, confirmadas pelas duas medidas. Só as confirmadas entram no texto e na tabela. Eu leio o texto de novo antes de enviar.
>
> 4. IRSA fora do ar: esperem, com pausas cada vez maiores, e retomem de onde pararam. Nada de consulta pesada lá. A luz-4 e a luz-2 não usam o IRSA ao mesmo tempo.
>
> 5. A página "Hoje" vem primeiro. A noite diferente por visitante, na placa de vídeo, fica para depois da PARADA 5: a medição de vocês mostrou que ela quase não ajuda na conta.
>
> PARADA 4 e PARADA 5 continuam iguais.

## Vitrine diária (28/12/2026)

Texto do dono, copiado sem mudar nada. O contrato do robô com cada módulo está em [daily.md](daily.md).

> Objetivo: os cinco projetos coletam sozinhos, todo dia, e o site conta uma história nova de cada um: ANTES, DEPOIS, AGORA. O visitante precisa querer voltar amanhã. Vale o teste da avó.
>
> A PARADA 4 e a ordem de prioridade de hoje continuam valendo. Começam agora só luz-0 e luz-5, sem conta pesada. As outras entram quando fecharem a busca atual.
>
> 1. O ROBÔ
> - Um workflow diário no GitHub Actions. Só código, sem IA, custo zero e nenhuma chave nova.
> - O catalog-diary das 09:23 UTC de hoje não tinha rodado até 11:58 UTC. Descubram por quê. O robô novo tenta mais de uma vez por dia, sem repetir trabalho, e o site mostra a data da última coleta. Mais de 36 horas sem coleta vira aviso.
> - Cada projeto roda separado: se uma fonte cair, as outras quatro saem.
> - Antes de construir, provem que cada fonte responde de dentro do GitHub. Eu só sei que respondem deste PC. Se alguma não responder, me contem. Não criem tarefa no Windows sem o meu sim.
> - No máximo 2 conexões por site. Respeitem as regras de cada fonte e deem o crédito.
> - O repositório já tem 273 MB. As fotos do dia não entram no histórico da main. Sugestão: um branch só delas, com um commit reescrito, e as tabelas guardadas à parte. O site publicado fica bem abaixo de 1 GB.
>
> 2. AS CINCO HISTÓRIAS
> - Planetas: o que mudou nos três catálogos e um possível erro nosso por dia. Agora = o valor de hoje.
> - Testemunha: as fotos públicas do ZTF abrem 60 dias depois de tiradas (campo ipac_pub_date no IRSA). Todo dia, cruzem a noite que abriu com as supernovas registradas depois dela. Agora = alerta mais recente do ZTF ou do Rubin, pelo ALeRCE.
> - Estrelas: peguem nos alertas uma estrela que mudou de brilho nesta semana e vejam o que ela fez nas placas de Harvard. Se não houver placa dela, digam.
> - Asteroides: descoberto ontem ainda não tem órbita boa para procurar em foto antiga. Então revejam todo dia os descobertos nos últimos 6 meses e procurem os que passarem a caber na regra. Fonte: API da NASA/JPL. Agora = onde ele está hoje.
> - Asteroides, fila do "Adote": quem entra nela não é aberto por nós. O primeiro olhar é do visitante.
> - Mundos: foto nova do Perseverance, o mesmo lugar visto da órbita e a chegada do robô. A Lua entra quando sair lote novo da LROC, mais ou menos uma vez por mês.
>
> 3. O SITE
> - Página "Hoje", a primeira coisa que se vê: as cinco histórias do dia. Cada uma tem três fotos com data, uma frase por foto e uma pergunta no fim.
> - "A noite que se abriu hoje": o céu daquela noite, com o que achamos e o que ninguém olhou ainda.
> - Os dias anteriores ficam guardados, para a pessoa continuar olhando.
> - "Adote": mostrar "Você é a primeira pessoa a olhar" ou "2 de 5 já olharam". Só quando o servidor confirmar.
> - Botão da placa de vídeo: uma noite diferente para cada visitante, sem repetir as já feitas. Primeiro meçam se cabe no plano grátis.
> - Nunca chamem de novo o que é velho. Sem novidade, a página diz isso e mostra uma do acervo, com a etiqueta "do acervo".
>
> 4. O QUE O ROBÔ PODE DIZER
> - Sozinho, ele publica a história e, no máximo, "pista automática, ainda não conferida".
> - "Candidato" ou "possível erro" só depois dos quatro testes de docs/next-phase.md.
> - Nada vai para MPC, TNS, VSX, NASA ou outra equipe sem o meu sim.
>
> 5. PARA OS CIENTISTAS
> - Preparem o primeiro release: tabelas, regras, resultados, buscas que não acharam nada e o que é de quem. Confiram o CITATION.cff e a ligação com o Zenodo. Deixem em rascunho: eu leio e clico em Publish. Depois, um por mês.
> - Façam o rascunho de uma Research Note da AAS com as buscas já fechadas. Confiram antes as regras atuais, inclusive sobre uso de IA. Não enviem.
>
> 6. ZTF
> - A fase atual do ZTF vai até 31/12/2026. Procurem o que vem depois. Escrevam as coletas de modo que o Rubin possa entrar no lugar.
>
> Valem as regras do CLAUDE.md, com pesquisa livre em internet, artigos, GitHub e fóruns.
>
> PARADA 5: quando a página "Hoje" estiver no ar com as cinco histórias feitas pelo robô. Mostrem no celular e no PC, com o rascunho do release, e parem. Depois disso, o robô precisa rodar 3 dias seguidos sozinho antes de vocês dizerem que está pronto.

## Rodada 4: mais caçadas e o "Adote"

Texto do dono, 27/12/2026, copiado sem mudar nada. **Vale mais que qualquer texto mais antigo, aqui e no `CLAUDE.md`.** O item A foi feito no mesmo dia.

> A. JUNTAR
> 1. Pode juntar, nesta ordem: #28, #31, #30 e #22. Os números novos foram conferidos por fora, nos catálogos originais, e os 291 testes passam com os quatro juntos. O único conflito é docs/status.md: fique com a linha mais nova de cada módulo.
> 2. O #14 continua aberto até a regra dele terminar.
> 3. Troque modules/witness/partnership-astrobin.md por captures/partnership-astrobin.md (pedido enviado, protocolo #14180). Depois apague captures/partnership-astrobin.md e captures/exoplanet-eu.md.
>
> B. CAÇADAS (regra com commit antes de abrir qualquer foto)
> 4. luz-4, prioridade máxima: terminar a noite de 19/12/2019 e fazer o teste da terceira noite, 30/01/2020. Se o ponto passar, me avisem na hora e preparem o pacote do MPC, sem enviar.
> 5. luz-2: terminar as 50 supernovas. Depois, procurar no filme do satélite TESS o que ele gravou antes do primeiro registro:
>    - Comecem pela SN 2020cxd. O filme do setor 21 acaba em 18/02/2020 às 06:29 UT, 30 horas antes do primeiro registro (JD 2458899.0306). O último "nada lá" é de JD 2458896.01. Yang et al. 2021 e Valerin et al. 2022 não citam o TESS.
>    - Depois, a lista pública do ZTF (BTS). Contei 82 supernovas com filme que acaba até 5 dias antes do primeiro registro, 28 delas com pico até mag 18. Refaçam a conta e digam se bate.
>    - A página TESS Transients, do MIT, só mostra o que foi descoberto durante o filme. Confiram lá e nos artigos de cada uma se já é conhecido.
>    - Armadilha: a luz espalhada cresce no fim da órbita, justamente nas horas que interessam. Meçam o alarme falso nas mesmas horas, em lugares vizinhos.
> 6. luz-3: chapas de Harvard de antes da descoberta. Na lista antiga (https://www.cbat.eps.harvard.edu/lists/Supernovae.html), até 1989 e até mag 15, são 180 supernovas. Contei 57 com chapa digitalizada e funda o bastante nos 30 dias anteriores, 34 em 10 dias e 18 em 3 dias. Comecem pelas 18. Gabarito: SN 1895B. Muita chapa já foi conferida na época: procurem circulares e artigos de cada uma antes de chamar de candidato.
> 7. luz-1: as erratas que não chegaram aos catálogos, como está no brief. Primeiro, meçam quantos artigos têm errata.
> 8. luz-5: 50 faixas novas da Lua, com foto mais nítida e pelo menos duas fotos anteriores. Baixem, confiram e apaguem par a par, com retomada.
>
> C. ADOTE UM ASTEROIDE
> 9. Deu 10 de 10, então a ideia segue. luz-4, depois do item 4: só pela lista, sem abrir foto, digam quantos dos 2.309 entram na mesma regra (10 em 288 sugere uns 80). Se der menos de 100, contem também asteroides do cinturão principal. As fotos da fila ficam fechadas: quem olha primeiro é o visitante.
> 10. Já tenho conta na Cloudflare. Usem só o que é gratuito e confirmem que o Workers está no plano gratuito antes de publicar. Façam o Worker e o D1 funcionarem no PC primeiro. Na hora de publicar, rodem npx wrangler login e eu autorizo no navegador. Não mexam em nada que já exista nessa conta: criem só um Worker e um banco, com nome começando por old-light. Nenhuma chave em arquivo do repositório, log, PR ou chat.
> 11. O servidor guarda só o pedaço, a resposta e a hora. Sem nome, e-mail ou IP. O site continua no GitHub Pages e funciona mesmo com o servidor fora do ar. Atualizem a regra "Sem servidor" do CLAUDE.md.
>
> D. SITE (maestro)
> 12. Aparelho em português abre o site em português. Os outros, em inglês. A escolha no botão vale mais.
> 13. Diário dos catálogos: um robô do GitHub Actions compara todo dia NASA, Exoplanet.eu e Open Exoplanet Catalogue e guarda só o que mudou. Se um catálogo corrigir uma linha dos nossos achados, o robô abre um PR para o maestro conferir e contar em "confirmados por outras pessoas".
> 14. "A estrela da sua idade", com curvas prontas e sem servidor: só se sobrar limite.
>
> E. LIMITE DE USO
> 15. O anel desta sessão marca 70%. Conta longa roda no PC sem gastar limite: deixem rodando e esperem o aviso de término, sem ficar lendo log. Se apertar, a ordem é: item 4, item 5, item 9, item 6 e depois o resto.
>
> Fora desta rodada: "Procura-se testemunha", Las Cumbres, Wikimedia Commons, Flickr e AstroBin.
>
> PARADA 3: quando o candidato tiver a resposta da terceira noite, as 50 supernovas fecharem e o "Adote" abrir no PC. Parem antes de publicar o servidor.

## Depois da PARADA 3 (decisões do dono em 28/12/2026)

- **SN 2024ahv, SN 2021qvv e SN 2021smj** foram medidas de novo, à parte, nas fotos do arquivo do ZTF. Nas três a estrela está no lugar certo e não aparece em uma foto de dias antes. Ficam como candidatas.
- **SN 1986G:** na chapa de 2 de maio há só uma mancha leve. Fica como candidata fraca, e nenhum aviso sai enquanto uma segunda foto não confirmar.
- **"Adote":** pode publicar, nesta ordem.
  1. Os dez de teste dão lugar à fila real de 93, montada sem ninguém olhar as fotos. Com cinco respostas cada, ela acaba em 465 respostas. Os 42 do cinturão principal ficam prontos para entrar antes disso.
  2. Só no plano gratuito do Workers. Um Worker e um banco, com nome começando por `old-light`, e mais nada na conta.
  3. O login é com o dono no PC. Se o endereço público mostrar algo pessoal dele, parar e avisar.
  4. Testar no ar com uma resposta, apagar essa resposta, e só então juntar o PR da página.
  **Feito em 28/12/2026.** Endereço: `old-light-adopt.old-light.workers.dev`. A resposta de teste foi apagada antes de a página entrar.
  A fila ficou com 89, e não 93, na frente dos 42: um asteroide tinha só 4 fotos boas, e em três a soma tem ruído demais ([a conta](../modules/asteroids/hunts/adopt-queue.md)). São 445 respostas. Os 13 que o dono escolheu pelas listas vêm primeiro.
- **2025 DD1, pedido ao MPC.** O MPC confere cada posição em uma foto só, sem soma. A luz-4 repete a medida do dono com um programa do repositório, sem ver a dele antes. Passa se as seis fotos claras baterem em 0,3 segundo de arco; se não baterem, para e mostra. É um asteroide já conhecido: não é descoberta e não entra no placar. O pedido fica em `modules/asteroids/drafts/mpc-verification.md` como "não enviado", e quem envia é o dono.
  Antes de medir, o programa precisa passar em uma prova com asteroides de órbita muito boa. As duas primeiras não passaram. **A terceira é a última**, com regra escrita e enviada antes do sorteio. Mudam só três coisas:
  - conta apenas a posição que passou nos quatro passos do MPC; a recusada fica na tabela, fora da prova;
  - o círculo de busca passa a 2,5 segundos de arco, na prova e no 2025 DD1;
  - três asteroides novos, com órbita de código 0, sorteados só entre os que estavam de 5 a 10 graus da linha da Via Láctea nas fotos, com no máximo duas fotos por noite.

  Cada um precisa de pelo menos 5 posições aprovadas nos quatro passos. Os outros limites não mudam. Se não passar, para de vez: o pedido ao MPC não sai, e `hunts/2025-dd1.md` conta por quê.

  **Encerrado em 28/12/2026: a terceira prova não passou.** Dois dos três asteroides passaram. O 45655 teve duas posições além de 3 erros, e o limite era uma. O 2025 DD1 não foi medido, e o pedido ao MPC não sai. [A história inteira](../modules/asteroids/hunts/2025-dd1.md).
- **Pesquisa liberada para todas as sessões.** As regras estão no `CLAUDE.md`, em "Regras comuns".
- **luz-5** pode ficar parada. A mancha nova 20-5 da Lua fica só no registro, porque nenhum dos três selos é honesto para ela.
- Depois, a Rodada 4 segue.

## A ordem de 28/12/2026, de manhã

Texto do dono, copiado sem mudar nada:

> 1. luz-2: podem começar a busca 3, com as 123 supernovas e a regra já enviada.
> 2. luz-4: façam a terceira e última prova, como combinado. Regra enviada antes do sorteio. Se passar, meçam o 2025 DD1 e comparem com captures/mpc. Se não passar, parem de vez e contem por quê.
> 3. luz-3: podem tentar as 61 que não deram para testar, com posições melhores e regra nova escrita antes. Não peçam nada a Edimburgo sem o meu sim.
> 4. luz-1: os três rascunhos (Exoplanet.eu, Open Exoplanet Catalogue e NASA) esperam as respostas das primeiras mensagens. Continuem lendo as fontes que faltam.
> 5. luz-5 continua parada.
> 6. Este PC já devolveu arquivo da memória com um bit trocado. Todo número que vira achado é medido duas vezes, em execuções separadas, com os arquivos lidos do disco. Não usem os processadores 12 e 20.
> 7. Uso o PC para trabalhar hoje: deixem os primeiros processadores livres. Conta longa precisa poder ser retomada.
> 8. Se o limite do plano apertar, a ordem é: item 2, item 1, item 3, item 4.
>
> PARADA 4: quando a prova da luz-4 tiver resposta e a busca das 123 fechar. Mostrem o resultado e parem.

Nota da luz-0-maestro: "como combinado" são as três mudanças da lista acima. O filtro de estrelas do ZTF, que a luz-4 estudou, seria uma quarta e fica de fora.

## Rodada 3: caçar de verdade

Texto do dono, 27/12/2026, copiado sem mudar nada. A PARADA 2B aconteceu em 27/12/2026. O que a Rodada 4 não mudou continua valendo.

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

O que vem abaixo foi decidido antes, no mesmo dia. **Continua só registro: nada daqui começa antes de uma rodada pedir.** O "Adote um asteroide" já foi pedido, na Rodada 4. Os trechos que as rodadas derrubaram já saíram.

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

**Primeiro passo, da luz-4-asteroides**, já na Rodada 3, depois do candidato e da placa de vídeo: pegar 10 asteroides da fila com órbita boa o bastante para a busca caber em poucos MB e medir quantos aparecem. Esse número decide se a ideia funciona. **Feito em 27/12/2026: aparecem 10 de 10** ([adopt-10.md](../modules/asteroids/hunts/adopt-10.md)).

**Onde guardar as respostas.** Decidido: Cloudflare Workers com D1. O dono já tem a conta, e as regras estão nos itens 10 e 11 da Rodada 4. Nada foi criado lá. Limites lidos nas páginas oficiais em 27/12/2026:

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

- **CC BY 4.0 vale só para o que é nosso.** Fotos e tabelas de Harvard, NASA, ESA, Pan-STARRS e outros seguem os termos de cada um. As estrelas do globo da Testemunha são do catálogo Hipparcos, da ESA, que não permite uso comercial (CC BY-NC 3.0 IGO). A base precisa dizer o que é de quem. O código continua em Apache 2.0.
- **O MPC verifica quem envia.** Sem essa verificação, ele não processa achados em arquivos públicos. É um pedido do dono, com antecedência. Ver [asteroids.md](research/asteroids.md).
- **PR aberto pelo robô espera um clique.** Com o token padrão do Actions, os testes desse PR ficam parados até alguém com acesso clicar em "Approve workflows to run" ([regra do GitHub](https://docs.github.com/en/actions/concepts/security/github_token)).
- **Tarefa agendada pode parar.** O GitHub desliga as agendadas de um repositório público depois de 60 dias sem atividade.
