# Caixa de saída

Feita por `python tools/outbox/outbox.py`, a partir de `claims/` e das primeiras linhas de cada mensagem em `modules/<pasta>/drafts/`. Não edite aqui.

Nada sai sozinho. Quem envia é o dono do projeto, com a conta dele, e só depois do sim. Uma mensagem por destino de cada vez, e cada linha é relida no dia do envio.

**29 achados. 1 mensagem pronta para sair.**

## Depende do dono

- Dar o sim: [Message to the LROC team: a change at 15.924 S, 73.067 E](../modules/worlds/drafts/lroc-change-8-1.md)
- Rodar o comando do ZTF

## As mensagens

| Destino | Mensagem | Estado | O que falta | De quem depende |
| --- | --- | --- | --- | --- |
| Central Bureau for Astronomical Telegrams | [sn-1986g](../modules/stars/drafts/sn-1986g.md) | em conferência | Uma segunda foto. Procuramos em dez arquivos e não achamos | luz-3, se aparecer outro arquivo de fotos |
| Exoplanet.eu | [exoplanet-eu-2](../modules/planets/drafts/exoplanet-eu-2.md) | enviada em 27/12/2026, e o catálogo já corrigiu uma parte | a correção do resto | Exoplanet.eu |
| Exoplanet.eu | [exoplanet-eu](../modules/planets/drafts/exoplanet-eu.md) | enviada em 27/12/2026, e respondida | a correção do resto | Exoplanet.eu |
| Exoplanet.eu | [exoplanet-eu-3](../modules/planets/drafts/exoplanet-eu-3.md) | em conferência | O catálogo terminar esta rodada: ele ainda está mexendo nas linhas das duas primeiras mensagens | Exoplanet.eu |
| LROC team | [lroc-change-8-1](../modules/worlds/drafts/lroc-change-8-1.md) | pronta | o sim | dono |
| Minor Planet Center | [2020-01-14](../modules/asteroids/drafts/2020-01-14.md) | em conferência | Outra noite que confirme. Procuramos em três, e nenhuma confirma | luz-4, se houver outra noite com fotos |
| NASA Exoplanet Archive | [nasa-email](../modules/planets/drafts/nasa-email.md) | enviada em 27/12/2026 | a resposta | NASA Exoplanet Archive |
| NASA Exoplanet Archive | [nasa-second-email](../modules/planets/drafts/nasa-second-email.md) | em conferência | A resposta à primeira mensagem | NASA Exoplanet Archive |
| Open Exoplanet Catalogue | [open-exoplanet-catalogue](../modules/planets/drafts/open-exoplanet-catalogue.md) | enviada em 27/12/2026 | a resposta | Open Exoplanet Catalogue |
| Open Exoplanet Catalogue | [open-exoplanet-catalogue-2](../modules/planets/drafts/open-exoplanet-catalogue-2.md) | em conferência | A resposta à primeira mensagem | Open Exoplanet Catalogue |
| Transient Name Server | [early-photos-2](../modules/witness/drafts/early-photos-2.md) | em conferência | Medir de novo no serviço do ZTF, nas mesmas fotos. Sai depois da outra mensagem ao mesmo registro | dono: rodar o comando do ZTF |
| Transient Name Server | [early-photos](../modules/witness/drafts/early-photos.md) | em conferência | Medir de novo no serviço do ZTF, nas mesmas fotos | dono: rodar o comando do ZTF |
| Transient Name Server | [sn-2024jz](../modules/witness/drafts/sn-2024jz.md) | em conferência | Medir de novo no serviço do ZTF. Se ele não confirmar, não sai | dono: rodar o comando do ZTF |

## Os achados

| | Achado | Destino | Estado | O que falta | De quem depende |
| --- | --- | --- | --- | --- | --- |
| 1 | [Um ponto fraco que anda entre as estrelas em 144 fotos de uma noite, 14 de janeiro de 2020. Ele não está em nenhuma das duas listas de asteroides que consultamos](../claims/asteroids-20200114.yaml) | Minor Planet Center | em conferência | Outra noite que confirme. Procuramos em três, e nenhuma confirma | luz-4, se houver outra noite com fotos |
| 2 | [Sete planetas com um dígito errado ou com a vírgula no lugar errado, em dois catálogos. Um deles aparece com um ano de 347 dias, e o artigo tem 547](../claims/planets-digits.yaml) | Exoplanet.eu | em conferência | O catálogo terminar esta rodada: ele ainda está mexendo nas linhas das duas primeiras mensagens | Exoplanet.eu |
|  |  | Open Exoplanet Catalogue | em conferência | A resposta à primeira mensagem | Open Exoplanet Catalogue |
| 3 | [Três planetas da mesma estrela com números de antes da correção no Exoplanet.eu. O mais próximo aparece com 684 °C, e o artigo corrigido diz 442 °C](../claims/planets-eu-before-erratum.yaml) | Exoplanet.eu | em conferência | O catálogo terminar esta rodada: ele ainda está mexendo nas linhas das duas primeiras mensagens | Exoplanet.eu |
| 4 | [Pelo menos cinco planetas com a unidade de massa trocada no catálogo Exoplanet.eu. Quatro aparecem 318 vezes mais pesados, Terras em uma coluna de Júpiteres, e um aparece 318 vezes mais leve](../claims/planets-eu-earth-masses.yaml) | Exoplanet.eu | enviado em 27/12/2026 | a resposta | Exoplanet.eu |
| 5 | [Dois planetas com a unidade de gravidade trocada no mesmo catálogo. Um deles puxaria com uma força maior que tudo o que existe na natureza](../claims/planets-eu-gravity-units.yaml) | Exoplanet.eu | enviado em 27/12/2026 | a resposta | Exoplanet.eu |
| 6 | [Pelo menos nove estrelas com o balanço, no mesmo catálogo, 1.000 vezes mais lento: quilômetros por segundo em uma coluna de metros por segundo](../claims/planets-eu-km-per-second.yaml) | Exoplanet.eu | enviado em 27/12/2026 | a resposta | Exoplanet.eu |
| 7 | [Quatro planetas pequenos que o Exoplanet.eu mostra com 8 a 9 vezes a massa de Júpiter. O artigo dá essa massa a outro companheiro, muito mais longe de cada estrela](../claims/planets-eu-other-companion.yaml) | Exoplanet.eu | enviado em 27/12/2026 | a resposta | Exoplanet.eu |
| 8 | [18 companheiros de estrelas em que a distância até a estrela, no Exoplanet.eu, é na verdade o tamanho do pequeno balanço da própria estrela](../claims/planets-eu-wobble-angle.yaml) | Exoplanet.eu | enviado em 27/12/2026, ele já corrigiu 17 das 18 linhas do achado, o resto em conferência | O catálogo terminar esta rodada: ele ainda está mexendo nas linhas das duas primeiras mensagens | Exoplanet.eu |
| 9 | [150 planetas com a luz, na tabela da NASA, mais de 2 vezes fora do que a estrela deles dá](../claims/planets-exofop-energies.yaml) | NASA Exoplanet Archive | enviado em 27/12/2026 | a resposta | NASA Exoplanet Archive |
| 10 | [Uma estrela vizinha, com planeta, que a NASA lista a 22 anos-luz. Ela está a 11,5. O catálogo de onde o número veio já corrigiu, e a cópia da NASA ainda tem o antigo. O mesmo aconteceu com duas estrelas distantes](../claims/planets-nasa-old-distance.yaml) | NASA Exoplanet Archive | em conferência | A resposta à primeira mensagem | NASA Exoplanet Archive |
| 11 | [Dois planetas com um número de antes da correção no Open Exoplanet Catalogue. Um aparece 32% mais longe da estrela do que devia. No outro, o ano está errado em só meio segundo](../claims/planets-oec-before-errata.yaml) | Open Exoplanet Catalogue | em conferência | A resposta à primeira mensagem | Open Exoplanet Catalogue |
| 12 | [Três planetas pequenos que o Open Exoplanet Catalogue mostra pelo menos 11 vezes mais largos: de novo, Terras em uma coluna de Júpiteres](../claims/planets-oec-earth-units.yaml) | Open Exoplanet Catalogue | enviado em 27/12/2026 | a resposta | Open Exoplanet Catalogue |
| 13 | [343 planetas em que o peso, no Open Exoplanet Catalogue, é só uma estimativa ou um limite máximo, sem aviso. A NASA avisa, e a cópia perdeu o aviso](../claims/planets-oec-nasa-labels.yaml) | Open Exoplanet Catalogue | enviado em 27/12/2026 | a resposta | Open Exoplanet Catalogue |
| 14 | [Três planetas com o tamanho antigo no Open Exoplanet Catalogue. Os autores corrigiram em 2022, e a correção nunca chegou lá](../claims/planets-oec-old-radii.yaml) | Open Exoplanet Catalogue | enviado em 27/12/2026 | a resposta | Open Exoplanet Catalogue |
| 15 | [Dois planetas que o mesmo catálogo mostra tão quentes quanto a própria estrela](../claims/planets-oec-star-temperature.yaml) | Open Exoplanet Catalogue | enviado em 27/12/2026 | a resposta | Open Exoplanet Catalogue |
| 16 | [19 planetas, em três catálogos, com um número que é de outra coisa. Um tem a massa do vizinho. Em outro, o tamanho foi parar no lugar da massa. Em um terceiro, o giro de uma estrela morta virou o ano da companheira](../claims/planets-other-line.yaml) | Exoplanet.eu | em conferência | O catálogo terminar esta rodada: ele ainda está mexendo nas linhas das duas primeiras mensagens | Exoplanet.eu |
|  |  | NASA Exoplanet Archive | em conferência | A resposta à primeira mensagem | NASA Exoplanet Archive |
|  |  | Open Exoplanet Catalogue | em conferência | A resposta à primeira mensagem | Open Exoplanet Catalogue |
| 17 | [Cinco artigos com um número que não combina com o resto da própria tabela, repetido por um catálogo](../claims/planets-paper-tables.yaml) | Exoplanet.eu | em conferência | O catálogo terminar esta rodada: ele ainda está mexendo nas linhas das duas primeiras mensagens | Exoplanet.eu |
|  |  | NASA Exoplanet Archive | em conferência | A resposta à primeira mensagem | NASA Exoplanet Archive |
|  |  | Open Exoplanet Catalogue | só uma parte, enviada em 27/12/2026 | a resposta | Open Exoplanet Catalogue |
| 18 | [Sete números soltos, em dois catálogos, que não são os do artigo](../claims/planets-single-cells.yaml) | Exoplanet.eu | enviado em 27/12/2026, ele já corrigiu 4 das 7 linhas do achado | a correção do resto | Exoplanet.eu |
|  |  | Open Exoplanet Catalogue | enviado em 27/12/2026 | a resposta | Open Exoplanet Catalogue |
| 19 | [Nove planetas com a órbita, na tabela da NASA, em raios do Sol, em uma coluna que conta raios da própria estrela. Em sete deles o escorregão já está no artigo](../claims/planets-solar-radii.yaml) | Exoplanet.eu | enviado em 27/12/2026, explicado por ele em uma nota | os números da tabela, que ainda são os antigos | Exoplanet.eu |
|  |  | NASA Exoplanet Archive | em conferência | A resposta à primeira mensagem | NASA Exoplanet Archive |
| 20 | [Um planeta, o TOI-6478 b, aparece, na tabela da NASA, com cerca de mil vezes menos luz do que a estrela dele dá](../claims/planets-toi-6478-b.yaml) | NASA Exoplanet Archive | enviado em 27/12/2026 | a resposta | NASA Exoplanet Archive |
| 21 | [Uma mancha leve no lugar onde surgiu a supernova 1986G, em uma chapa de vidro da véspera da descoberta](../claims/stars-1986g.yaml) | Central Bureau for Astronomical Telegrams | em conferência | Uma segunda foto. Procuramos em dez arquivos e não achamos | luz-3, se aparecer outro arquivo de fotos |
| 22 | [Três fotos da supernova SN 2020xqj da véspera do primeiro registro](../claims/witness-sn-2020xqj.yaml) | Transient Name Server | em conferência | Medir de novo no serviço do ZTF, nas mesmas fotos. Sai depois da outra mensagem ao mesmo registro | dono: rodar o comando do ZTF |
| 23 | [Duas fotos da supernova SN 2021bhd de 11 e 10 dias antes do primeiro registro](../claims/witness-sn-2021bhd.yaml) | Transient Name Server | em conferência | Medir de novo no serviço do ZTF, nas mesmas fotos. Sai depois da outra mensagem ao mesmo registro | dono: rodar o comando do ZTF |
| 24 | [Quatro fotos da supernova SN 2021qvv da véspera do primeiro aviso](../claims/witness-sn-2021qvv.yaml) | Transient Name Server | em conferência | Medir de novo no serviço do ZTF, nas mesmas fotos | dono: rodar o comando do ZTF |
| 25 | [Duas fotos da supernova SN 2021smj de duas horas antes do primeiro registro](../claims/witness-sn-2021smj.yaml) | Transient Name Server | em conferência | Medir de novo no serviço do ZTF, nas mesmas fotos | dono: rodar o comando do ZTF |
| 26 | [Uma foto da supernova SN 2022acfz de duas horas antes do primeiro registro](../claims/witness-sn-2022acfz.yaml) | Transient Name Server | em conferência | Medir de novo no serviço do ZTF, nas mesmas fotos. Sai depois da outra mensagem ao mesmo registro | dono: rodar o comando do ZTF |
| 27 | [Cinco fotos da supernova SN 2022ubg, a primeira de 12 dias antes da primeira data na página oficial dela](../claims/witness-sn-2022ubg.yaml) | Transient Name Server | em conferência | Medir de novo no serviço do ZTF, nas mesmas fotos. Sai depois da outra mensagem ao mesmo registro | dono: rodar o comando do ZTF |
| 28 | [Uma foto da supernova SN 2024ahv feita 56 horas antes de alguém avisar](../claims/witness-sn-2024ahv.yaml) | Transient Name Server | em conferência | Medir de novo no serviço do ZTF, nas mesmas fotos | dono: rodar o comando do ZTF |
| 29 | [Um ponto fraco no lugar onde surgiu a supernova SN 2024jz, 26 horas antes do registro mais antigo que achamos](../claims/witness-sn-2024jz.yaml) | Transient Name Server | em conferência | Medir de novo no serviço do ZTF. Se ele não confirmar, não sai | dono: rodar o comando do ZTF |
