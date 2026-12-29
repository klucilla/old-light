# O ensaio de 29/12/2026

**Tudo aqui é TESTE.** Duas pistas foram postas de propósito em uma cópia do estado do robô. Elas não são achados novos, não entraram em `claims/`, no placar nem no site, e nenhum aviso foi publicado. O fluxo está em [rhythm.md](rhythm.md).

- **TOI-677 b** é um possível erro que já está em `claims/`: a velocidade na lista é cerca de 560 vezes menor que a do artigo. O certo é ficar de pé.
- **GJ 229 Bb** é um alarme falso conhecido: a órbita é de duas anãs marrons, uma em torno da outra, e a conta usou a massa da estrela. O certo é cair.

As duas já eram do gabarito, então acertar aqui não prova nada de novo sobre a IA. O ensaio testa o caminho.

Esta página mostra o aviso refeito, depois da resposta do dono às 16h30. O primeiro ensaio, com o aviso antigo, está no histórico deste arquivo.

## Os cinco problemas

Todos rodaram no GitHub com o aviso novo e a API de verdade. Em todos, o aviso saiu. O que está entre aspas foi copiado do aviso de cada rodada.

| Problema | Como foi provocado | O que o aviso disse | Versão |
| --- | --- | --- | --- |
| [Lote atrasado](https://github.com/klucilla/old-light/actions/runs/52603043532) | O lote foi cancelado antes de a resposta chegar | "**A IA:** não opinou: o lote atrasou e foi cancelado." "O revisor não falou nesta semana: o lote anterior atrasou, e não sobrou tempo." "2 pistas ficaram sem opinião da IA. Elas entram de novo na semana que vem." | `418b77b` |
| [Resposta cortada](https://github.com/klucilla/old-light/actions/runs/52603726508) | A IA só pôde escrever 300 tokens | "**A IA:** não opinou: a resposta veio cortada." "O revisor não falou nesta semana: a resposta veio cortada." "2 pistas ficaram sem opinião da IA. Elas entram de novo na semana que vem." | `418b77b` |
| [Site de dados fora do ar](https://github.com/klucilla/old-light/actions/runs/52601714339) | A segunda medida rodou sem internet | "A segunda medida não deu certo: sem resposta de Exoplanet.eu." "2 pistas esperando" | `ec4883d` |
| [Semana sem pista](https://github.com/klucilla/old-light/actions/runs/52601695183) | Nenhuma pista foi posta | "**2 itens pedem a sua resposta.**" "Planetas: 0 linhas de planetas em três listas." | `ec4883d` |
| [Teto atingido](https://github.com/klucilla/old-light/actions/runs/52610228377) | O teto foi baixado para o que já estava gasto | "**A IA:** não opinou: o teto de gasto do mês não deixou." "O revisor não falou nesta semana: o teto de gasto do mês não deixou." | `481b45b` |

**Um problema apareceu sem ser provocado.** O GitHub deixou [uma rodada](https://github.com/klucilla/old-light/actions/runs/52604841572) parada: diz que ela já terminou e que ela ainda espera, e por isso ninguém consegue cancelar. A seguinte, da mesma fila, nunca começou. Em uma segunda de verdade não haveria aviso. O conserto está em [rhythm.md](rhythm.md), e só os testes do programa viram esse caso.

## O dinheiro

As seis rodadas desta página custaram **US$ 0,31**. Pelo livro, dezembro está em US$ 5,70, de US$ 10,00: US$ 4,80 do gabarito e US$ 0,90 dos ensaios, em 21 lotes.

## O revisor

Ele vai no último lote, sozinho, porque lê o que os outros modelos disseram de cada pista. Antes ele ia junto com o primeiro, e uma vez disse "aprovar" para uma pista que os dois tinham derrubado. Nas 3 rodadas em que ele falou, foram 8 linhas, e o código não recusou nenhuma.

## O aviso de exemplo

Saiu [desta rodada](https://github.com/klucilla/old-light/actions/runs/52601675991), na versão `ec4883d`, sem nenhuma mudança à mão. Depois dela, o programa só ganhou o conserto da rodada parada, o título de uma pista sem nome, a recusa de código e de inglês nas frases da IA e a frase que diz onde o dono responde. Na página do GitHub, "Ver detalhes" vem fechado. Em um e-mail, pode vir aberto: isso ninguém testou.

---

## TESTE. Isto é um ensaio, e não um aviso de verdade

### A semana do Old Light, de 28/12/2026

**4 itens pedem a sua resposta.** Responda pelo número, por exemplo: "1 não". Sem resposta, nada sai e nada muda.

#### 1. TESTE: TOI-677 b, na lista de planetas

- **Vimos:** Em uma lista mundial, o peso de um planeta não combina com os outros números dele. Medimos duas vezes, e continua lá. [ver](https://arxiv.org/abs/2402.07346)
- **Pode estar errado:** A nossa conta pode não valer neste caso, ou o artigo pode explicar a diferença.
- **A IA:** não achou erro nosso. A velocidade da estrela aparece como 0,2 m/s, mas o artigo dá 112,9 m/s. O peso do planeta confere. **Revisor:** sim. Conferir não envia nada, e o alvo certo parece ser a velocidade, não o peso.
- **Se sim:** uma sessão confere com quatro testes. Nada é enviado. **Se não:** ela sai da fila.

#### 2. TESTE: GJ 229 Bb, na lista de planetas

- **Vimos:** Em uma lista mundial, a órbita de um companheiro não combina com os outros números dele. Medimos duas vezes, e continua lá. [ver](https://arxiv.org/abs/2410.11953)
- **Pode estar errado:** A órbita está certa: ele gira em torno de um objeto parceiro, e a conta usou a massa da estrela.
- **A IA:** as duas acham que cai, pelo motivo acima. **Sugestão: não.** **Revisor:** não. Dois pareceres explicam a diferença pela nossa conta, não por erro da lista.
- **Se sim:** uma sessão confere com quatro testes. Nada é enviado. **Se não:** ela sai da fila.

#### 3. Mensagem para a equipe da câmera LROC, da Lua

- **Vimos:** Está pronta. É sobre uma mudança no chão da Lua, entre 2013 e 2016. [ver](https://github.com/klucilla/old-light/blob/main/modules/worlds/drafts/lroc-change-8-1.md)
- **Pode estar errado:** A equipe pode já conhecer: a lista completa dela não é pública.
- **Revisor:** sim. Só a equipe pode dizer se já conhece, e cada linha é relida antes do envio.
- **Se sim:** uma sessão relê cada linha no dia, e você envia com a sua conta.

#### 4. Uma proposta do projeto

- **Vimos:** Ligar o aviso de toda segunda, às 9h. [ver](https://github.com/klucilla/old-light/pull/186)
- **Pode estar errado:** O relógio nunca acordou este fluxo: a primeira vez será de verdade.
- **Revisor:** não. Ainda não: é rascunho e pede para esperar; antes, pergunte o que falta.
- **Se sim:** o aviso passa a sair sozinho. Para desligar, basta pedir.

<details>
<summary>Ver detalhes: 12 mensagens à espera, 1 proposta, 2 problemas e US$ 0,18 nesta semana</summary>

**Procurado na semana**

- Planetas: 2 linhas de TESTE.
- Testemunha: 9 lugares onde uma estrela explodiu.
- Estrelas: 7 estrelas que mudaram nesta semana.
- Asteroides: sem busca.
- Mundos: sem busca.

**Mensagens à espera**

- Para Minor Planet Center, sobre "Um ponto fraco que anda entre as estrelas em 144 fotos de uma noite, 14 de janeiro de 2020. Ele não está em nenhuma das duas listas de asteroides que consultamos". Falta: Outra noite que confirme. Procuramos em três, e nenhuma confirma. Agora depende de a sessão de Asteroides, se houver outra noite com fotos. [ver](https://github.com/klucilla/old-light/blob/main/modules/asteroids/drafts/2020-01-14.md)
- Exoplanet.eu, sobre 6 dos nossos achados: enviada há 2 dias, e o catálogo já corrigiu uma parte. [ver](https://github.com/klucilla/old-light/blob/main/modules/planets/drafts/exoplanet-eu-2.md)
- Para Exoplanet.eu, sobre 5 dos nossos achados. Falta: O catálogo terminar esta rodada: ele ainda está mexendo nas linhas das duas primeiras mensagens. Agora depende de Exoplanet.eu. [ver](https://github.com/klucilla/old-light/blob/main/modules/planets/drafts/exoplanet-eu-3.md)
- Exoplanet.eu, sobre 2 dos nossos achados: enviada há 2 dias, respondida, e ainda sem a correção. [ver](https://github.com/klucilla/old-light/blob/main/modules/planets/drafts/exoplanet-eu.md)
- NASA Exoplanet Archive, sobre 2 dos nossos achados: enviada há 2 dias, sem resposta ainda. [ver](https://github.com/klucilla/old-light/blob/main/modules/planets/drafts/nasa-email.md)
- Para NASA Exoplanet Archive, sobre 4 dos nossos achados. Falta: A resposta à primeira mensagem. Agora depende de NASA Exoplanet Archive. [ver](https://github.com/klucilla/old-light/blob/main/modules/planets/drafts/nasa-second-email.md)
- Para Open Exoplanet Catalogue, sobre 3 dos nossos achados. Falta: A resposta à primeira mensagem. Agora depende de Open Exoplanet Catalogue. [ver](https://github.com/klucilla/old-light/blob/main/modules/planets/drafts/open-exoplanet-catalogue-2.md)
- Open Exoplanet Catalogue, sobre 5 dos nossos achados: enviada há 2 dias, sem resposta ainda. [ver](https://github.com/klucilla/old-light/blob/main/modules/planets/drafts/open-exoplanet-catalogue.md)
- Para Central Bureau for Astronomical Telegrams, sobre "Uma mancha leve no lugar onde surgiu a supernova 1986G, em uma chapa de vidro da véspera da descoberta". Falta: Uma segunda foto. Procuramos em dez arquivos e não achamos. Agora depende de a sessão de Estrelas, se aparecer outro arquivo de fotos. [ver](https://github.com/klucilla/old-light/blob/main/modules/stars/drafts/sn-1986g.md)
- Para Transient Name Server, sobre 4 dos nossos achados. Falta: Medir de novo no serviço do ZTF, nas mesmas fotos. Sai depois da outra mensagem ao mesmo registro. Agora depende de você, quando der: rodar o comando do ZTF. Este aviso só lembra, e não pede. [ver](https://github.com/klucilla/old-light/blob/main/modules/witness/drafts/early-photos-2.md)
- Para Transient Name Server, sobre 3 dos nossos achados. Falta: Medir de novo no serviço do ZTF, nas mesmas fotos. Agora depende de você, quando der: rodar o comando do ZTF. Este aviso só lembra, e não pede. [ver](https://github.com/klucilla/old-light/blob/main/modules/witness/drafts/early-photos.md)
- Para Transient Name Server, sobre "Um ponto fraco no lugar onde surgiu a supernova SN 2024jz, 26 horas antes do registro mais antigo que achamos". Falta: Medir de novo no serviço do ZTF. Se ele não confirmar, não sai. Agora depende de você, quando der: rodar o comando do ZTF. Este aviso só lembra, e não pede. [ver](https://github.com/klucilla/old-light/blob/main/modules/witness/drafts/sn-2024jz.md)

**Propostas abertas**

- Proposta 149, de Asteroides, aberta hoje, com os testes verdes. Pede para esperar. [ver](https://github.com/klucilla/old-light/pull/149)

**Problemas**

- O exame da IA: falhou 1 de 3 vezes na semana. A última funcionou. [ver](https://github.com/klucilla/old-light/actions/runs/52564462686)
- Testemunha: em 3 casos um site de dados não respondeu nesta semana, e eles não contam como procurados. [ver](https://github.com/klucilla/old-light/tree/daily/searches)

**Gasto com a IA**

- US$ 0,18 nesta semana, e US$ 5,59 no mês, de US$ 10,00.

</details>
<!-- 1: eu-toi-677-mass -->
<!-- 2: eu-gj-229-orbit -->
<!-- 3: https://github.com/klucilla/old-light/blob/main/modules/worlds/drafts/lroc-change-8-1.md -->
<!-- 4: https://github.com/klucilla/old-light/pull/186 -->
