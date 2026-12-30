# Depois do ZTF

Escrito em 30/12/2026 pela luz-3, a pedido do dono. Só leitura: nada foi ligado.

## A resposta

1. **O ZTF não deve parar agora.** O Caltech escreveu, na chamada para o primeiro semestre de 2027: ["ZTF operations will continue through CY2027"](https://sites.astro.caltech.edu/research/coo/solicit/2027A/Call2027A.html), ou seja, até o fim de 2027. O texto não diz se os avisos públicos e a abertura das fotos depois de 60 dias continuam. A [página pública do ZTF](https://www.ztf.caltech.edu/ztf-public-releases.html) ainda para em 31/12/2026.
2. **Se os avisos pararem, nenhuma fonte aberta que testamos entra sozinha no lugar do ZTF em Estrelas.** Estrelas passa então para o acervo antigo das placas, um pouco por dia, como o dono pediu. O ASAS-SN pode ajudar, mas precisa de regra e prova próprias.
3. **Testemunha tem de onde tirar a lista de supernovas novas.** O que ela não tem é outra foto de diferença aberta.

## Até quando cada busca anda sozinha

A conta supõe o pior caso: nenhum aviso novo depois da noite de 31/12/2026.

| Entrada | Quem usa | Até quando |
| --- | --- | --- |
| Os avisos do dia | Estrelas | Um ou dois dias depois do último aviso. A fila de espera está vazia, então não há reserva |
| A lista de supernovas novas | Testemunha | Cada noite procura estrelas notadas nos 30 dias seguintes. Fica inteira até a noite de 1º de dezembro, que abre em 30 de janeiro. Depois encolhe a cada dia |
| As fotos de diferença | Testemunha | A última noite, 31/12, abre em 1º de março de 2027. Nela já não há supernova para procurar, porque nenhuma teria sido notada depois |

Depois de 1º de março sobra para a Testemunha o que o ZTF já abriu: a fila, e as supernovas antigas que ninguém nosso olhou.

## O que foi testado, com dado de hoje

### 1. Os avisos do dia, para Estrelas

| Fonte | Conta? | O teste | Serve? |
| --- | --- | --- | --- |
| **Rubin, pelo [ALeRCE](https://tap.alerce.online/)** | Não | De 23 a 30/12: 159 objetos chegam ao brilho que as placas alcançam (15,5), 68 deles com medida confiável. Desses, 14 mudaram 0,3 magnitude ou mais. Nove já estão no VSX, e nenhum dos outros cinco pode ser procurado nas placas | **Não.** O Rubin enxerga estrelas fracas demais para nós |
| **[ASAS-SN Sky Patrol V3](https://asassn-v3.ifa.hawaii.edu/)** | Não, até 500 pedidos por dia | Seis das nossas 477 estrelas, sorteadas: as seis estão lá, pelo número do Gaia DR4, com milhares de medidas desde 2012 ou depois, e a mais nova é de hoje. Também 12 estrelas que o ZTF avisou que mudaram: veja abaixo | **Talvez.** Não é uma lista do que mudou: nós é que perguntamos, estrela por estrela |
| ASAS-SN Sky Patrol V2 | | O próprio programa responde que foi aposentado em 01/12/2026 | Não existe mais |
| [LS4](https://arxiv.org/abs/2503.14579), no Chile | | Promete avisos públicos. Não achamos prova de que já começaram | Não testado |

**As 12 estrelas do ZTF no ASAS-SN.** Sorteadas entre as 2.819 que mudaram na noite de 28/12, segundo os avisos.

- Na média da semana, nenhuma das 12 mostra a mesma mudança de 0,3 ou mais. Cinco não tinham medida recente
- Muitas mudam por poucas horas, e a média esconde isso. Por isso fizemos uma segunda conta, escolhida depois de ver a primeira: só as medidas da mesma hora. Seis tinham medida. Três mostram a mesma mudança, duas mudam menos para o mesmo lado, e uma muda para o lado contrário
- Algumas estrelas estavam paradas em novembro e voltaram atualizadas no segundo pedido. Parece que o primeiro pedido acorda a estrela
- O ponto do ASAS-SN no céu é grande, com 8 segundos de arco, e mistura vizinhas. Uma busca com ele precisa do próprio corte e do próprio alarme falso

### 2. A lista de supernovas novas, para a Testemunha

| Fonte | Conta? | O teste | Serve? |
| --- | --- | --- | --- |
| **[Transientes do Sky Patrol V3](https://asassn-v3.ifa.hawaii.edu/transients)** | Não | 229 supernovas com tipo, descobertas de 15/11 até 27/12. 225 têm distância. A lista foi refeita hoje. Só 97 têm o ZTF como descobridor. As outras são do ATLAS, do GOTO e de outros, e 10 não dizem de quem | **Sim.** Continua viva sem o ZTF. Os dados vêm do TNS |
| Rubin, pelo [Fink](https://api.lsst.fink-portal.org/) | Não | Dos 1.000 avisos mais novos com registro no TNS, saíram 17 supernovas com tipo | Pouca coisa. Serve de complemento |
| [Lista de Rochester](https://www.rochesterastronomy.org/supernova.html) | Não | Responde e tem estrelas de 29/12. É uma página de texto, sem tabela para programas | Reserva |

O TNS não foi consultado hoje, porque a caçada da Testemunha está lendo as páginas dele.

### 3. As fotos de diferença, para a Testemunha

| Fonte | Conta? | O teste | Serve? |
| --- | --- | --- | --- |
| **Fotos inteiras do Rubin** | Só com direito aos dados | Pelo [texto oficial](https://prompt-products.lsst.io/access/index.html), elas saem depois de 80 horas para quem tem direito aos dados, e por mais 2 anos não podem ser passadas aos outros | **Não** |
| **Recortes e medidas do Rubin, pelo ALeRCE** | Não | As mesmas 17 supernovas: 0 têm alguma medida antes do primeiro aviso | **Não para a pergunta da Testemunha.** Só para a foto de "agora" |
| Medidas do ASAS-SN | Não | Das 229 supernovas, 47 aparecem nele. Em 8, a primeira detecção é mais de um dia antes da descoberta | Só para as mais brilhantes. São medidas, não fotos, e ninguém conferiu essas 8 |
| Fotos antigas do ZTF | Não | Já em uso | **Sim, para olhar para trás** |

A câmera DECam, do NOIRLab, não foi testada aqui: ela já está na lista da luz-2, e não tem foto de diferença pronta.

## O que proponho, se os avisos pararem

1. **Estrelas:** passa a olhar o acervo antigo das placas, um pouco por dia. A APPLAUSE pode somar a Harvard, se passar na prova dela, que é outro trabalho.
2. **Testemunha:** troca a lista de supernovas pela do Sky Patrol V3 e continua nas fotos que o ZTF já abriu. As noites de dezembro ganhariam de volta as estrelas que só outros telescópios notaram. Isso muda a regra dela, então pede regra nova, escrita antes.
3. **ASAS-SN para Estrelas:** só depois de regra escrita antes, exemplo conhecido e alarme falso medido, como toda fonte.

Antes de ligar o Sky Patrol V3 falta: saber se ele responde ao GitHub, e achar a licença por escrito. A página pede [citação](https://asassn-v3.ifa.hawaii.edu/docs/citation.html), e não encontramos um texto de licença para os dados.

## O sinal para agir

Uma noite sem nenhum aviso não basta: a cúpula fecha. Proponho agir com um texto oficial, ou com mais de sete dias seguidos sem aviso.
