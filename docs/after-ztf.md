# Depois do ZTF

Escrito em 30/12/2026 pela luz-3, a pedido do dono. Só leitura: nada foi ligado. No mesmo dia entrou o teste do ATLAS, que é a parte 4.

## A resposta

1. **O telescópio do ZTF deve continuar em 2027. Sobre os avisos públicos, nada está escrito.** O Caltech escreveu, na chamada para o primeiro semestre de 2027: ["ZTF operations will continue through CY2027"](https://sites.astro.caltech.edu/research/coo/solicit/2027A/Call2027A.html), ou seja, até o fim de 2027. O texto não diz se os avisos continuam públicos, nem se as fotos continuam abrindo depois de 60 dias. A [página pública do ZTF](https://www.ztf.caltech.edu/ztf-public-releases.html) ainda para em 31/12/2026.
2. **Se os avisos pararem, nenhuma fonte aberta que testamos entra sozinha no lugar do ZTF em Estrelas.** Estrelas passa então para o acervo antigo das placas, um pouco por dia, como o dono pediu. O ASAS-SN pode ajudar, mas precisa de regra e prova próprias.
3. **Testemunha tem de onde tirar a lista de supernovas novas.** O que ela não tem é outra foto de diferença aberta.
4. **O ATLAS confere, mas não procura.** Ele mede um lugar por vez, com a conta do dono, e a lista de lugares precisa vir de outra fonte. Serve de segunda opinião para um achado, e também viu duas das seis supernovas do sul que testamos. No lugar do ZTF, não serve.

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
| **Rubin, pelo [ALeRCE](https://tap.alerce.online/)** | Não | De 23 a 30/12: 159 objetos chegam ao brilho que as placas alcançam (15,5), 68 deles com medida confiável. Desses, 14 parecem ter mudado 0,3 magnitude ou mais, e em 5 deles a foto de comparação é fraca ou vazia, então a mudança não é certa. Dos 14, nove já estão no VSX, e nenhum dos outros cinco pode ser procurado nas placas | **Não.** O Rubin enxerga estrelas fracas demais para nós |
| **[ASAS-SN Sky Patrol V3](https://asassn-v3.ifa.hawaii.edu/)** | Não, até 500 pedidos por dia | Seis das nossas 477 estrelas, sorteadas: as seis estão lá, pelo número do Gaia DR4, com milhares de medidas desde 2012 ou depois, e a mais nova é de hoje. Também 12 estrelas que o ZTF avisou que mudaram: veja abaixo | **Talvez.** Não é uma lista do que mudou: nós é que perguntamos, estrela por estrela |
| ASAS-SN Sky Patrol V2 | | O próprio programa responde que foi aposentado em 01/12/2026 | Não existe mais |
| [LS4](https://arxiv.org/abs/2503.14579), no Chile | | Promete avisos públicos. Não achamos prova de que já começaram | Não testado |

**As 12 estrelas do ZTF no ASAS-SN.** Sorteadas entre as 2.819 que mudaram na noite de 28/12, segundo os avisos.

- Na média da semana, nenhuma das 12 mostra a mesma mudança de 0,3 ou mais. Cinco não tinham medida recente, em parte porque a curva delas estava parada em novembro
- Muitas mudam por poucas horas, e a média esconde isso. Por isso fizemos uma segunda conta, escolhida depois de ver a primeira: só as medidas da mesma hora. Seis tinham medida. Três mostram a mesma mudança, duas mudam menos para o mesmo lado, e uma muda para o lado contrário
- Três dessas cinco voltaram atualizadas no segundo pedido, minutos depois. Parece que o primeiro pedido acorda a estrela, então a falta delas não quer dizer que o ASAS-SN não viu
- O ponto do ASAS-SN no céu é grande, com 8 segundos de arco, e mistura vizinhas. Uma busca com ele precisa do próprio corte e do próprio alarme falso

### 2. A lista de supernovas novas, para a Testemunha

| Fonte | Conta? | O teste | Serve? |
| --- | --- | --- | --- |
| **[Transientes do Sky Patrol V3](https://asassn-v3.ifa.hawaii.edu/transients)** | Não | 229 supernovas com tipo, descobertas de 15/11 até 27/12. 225 têm distância. A lista foi refeita hoje. Só 97 têm o ZTF como descobridor. As outras são do ATLAS, do GOTO e de outros, e 10 não dizem de quem | **Sim.** Continua viva sem o ZTF. Os dados vêm do TNS |
| Rubin, pelo [Fink](https://api.lsst.fink-portal.org/) | Não | Nos 1.000 avisos mais novos com registro no TNS, que é o máximo que pedimos e cobre dois ou três dias, há 17 supernovas com tipo | Pouca coisa. Serve de complemento |
| [Lista de Rochester](https://www.rochesterastronomy.org/supernova.html) | Não | Responde e tem estrelas de 29/12. É uma página de texto, sem tabela para programas | Reserva |

O TNS não foi consultado hoje, porque a caçada da Testemunha está lendo as páginas dele.

### 3. As fotos de diferença, para a Testemunha

| Fonte | Conta? | O teste | Serve? |
| --- | --- | --- | --- |
| **Fotos inteiras do Rubin** | Só com direito aos dados | Pelo [texto oficial](https://prompt-products.lsst.io/access/index.html), elas saem depois de 80 horas para quem tem direito aos dados, e por mais 2 anos não podem ser passadas aos outros | **Não** |
| **Recortes e medidas do Rubin, pelo ALeRCE** | Não | Nas mesmas 17 supernovas, nenhuma tem medida de dias anteriores ao primeiro aviso do próprio Rubin: a história começa no aviso. Não comparamos esse primeiro aviso com a data da descoberta, porque isso já seria uma busca, e ela pede regra escrita antes | Para a foto de "agora", sim. Para a pergunta da Testemunha, **não testado** |
| Medidas do ASAS-SN | Não | Das 229 supernovas, 47 aparecem nele. Em 8, a primeira detecção é mais de um dia antes da descoberta | Só para as mais brilhantes. São medidas, não fotos. Ninguém conferiu essas 8, e uma busca futura precisa de outras supernovas, porque estas já foram vistas |
| Fotos antigas do ZTF | Não | Já em uso | **Sim, para olhar para trás** |

A câmera DECam, do NOIRLab, não foi testada aqui: ela já está na lista da luz-2, e não tem foto de diferença pronta.

### 4. O ATLAS, para conferir

O [ATLAS](https://fallingstar-data.com/forcedphot/) tem telescópios próprios no Havaí, no Chile e na África do Sul. As estrelas e as supernovas do teste foram escolhidas antes do primeiro pedido. As doze respostas estão em `modules/witness/hunts/atlas-south.csv`, e os pedidos foram apagados de lá. Foi uma rodada só, e as respostas inteiras não foram guardadas, então nenhum número daqui vale como achado.

**Seis supernovas do céu do sul, achadas por outros telescópios.** Entre 32 e 50 graus ao sul. A pergunta: ele vê a estrela depois da descoberta?

| Supernova | Graus ao sul | O que o ATLAS tem |
| --- | --- | --- |
| SN 2026albk | 35,6 | **Viu** nas 3 visitas depois da descoberta |
| AT 2026alxu | 32,6 | **Viu** nas 3 visitas depois da descoberta |
| AT 2026amyp | 41,2 | 22 visitas, mas a última é de uma semana antes da descoberta |
| SN 2026alzj | 35,6 | Uma foto só, que não basta para uma visita |
| AT 2026amms | 50,3 | Nenhuma foto |
| AT 2026apjr | 45,9 | Nenhuma foto |

Onde havia visitas depois da descoberta, ele viu a estrela. Mas isso só aconteceu em duas das seis. Não sabemos por que faltam fotos nas outras. Não é só por estarem mais ao sul: a SN 2026albk e a SN 2026alzj estão à mesma altura, e uma tem 19 visitas e a outra uma foto. As três quase vazias ficam no mesmo lado do céu, entre 179 e 199 graus de ascensão reta. O que ele mediu antes de cada descoberta não foi guardado nem mostrado, porque olhar ali já seria uma busca.

**As mesmas seis estrelas do ZTF que o ASAS-SN mediu na mesma hora.** São da noite de 28/12.

- Ele tem de 20 a 45 visitas de cada estrela em 62 dias, ou seja, uma a cada 1,4 a 3,1 dias
- Só uma das seis deu comparação. Para isso, ela precisava de uma visita a menos de 3 horas do aviso e de pelo menos 10 visitas no mesmo filtro. O ZTF viu essa estrela mudar 0,51, e o ATLAS 0,07. Uma estrela só não diz qual dos dois está certo, nem se os filtros diferentes explicam
- Nas outras cinco não dá para comparar. Como muitas dessas estrelas mudam por poucas horas, uma visita a cada dois ou três dias perde boa parte das mudanças

**Profundidade e atraso.** Ele alcança perto de 19,1 no filtro laranja e 19,5 no ciano, muito mais do que as placas pedem. A foto mais nova que veio é de 30/12, às 2h26 UTC, e o nosso pedido ia só até as 12h. Ela é das estrelas, medidas sem comparação. O atraso das fotos de diferença não foi medido.

**As fotos de comparação novas atrapalharam?** O ATLAS trocou as dele em 17/12/2026, às 19h45 UTC.

- **Nas supernovas, não dá para dizer:** nenhuma foto de diferença que veio é de depois da troca, e a mais nova é de 15/12. Isso vale também para as duas supernovas em que o nosso pedido passava do dia 17
- **Nas estrelas, não:** pedimos a medida na própria foto, sem comparação

**Quanto custa**

| | Tempo da máquina deles | Pelo relógio, com a fila |
| --- | --- | --- |
| Um pedido | 34 segundos por estrela de 62 dias, em média de seis | De 0,7 a 4,3 minutos, nas três rodadas de hoje, contando as das supernovas |
| 25 estrelas por dia | 14 minutos | De 18 minutos a 1h50 |
| As nossas 477 estrelas, uma vez | 4 horas e meia | De 6 a 34 horas |

A fila é dividida com os outros usuários. Um pedido tão grande quanto o último da tabela pediria antes uma conversa com eles, e isso depende do sim do dono.

**De onde viria a lista**

- **Estrelas:** de lugar nenhum que já tenhamos. Sem os avisos do ZTF, alguém precisa dizer quais estrelas mudaram, e o ATLAS só responde sobre as que perguntarmos. Ele poderia conferir uma pista que já existe
- **Testemunha:** da lista de transientes do Sky Patrol V3, ou do TNS. Procurar fotos mais antigas nas medidas do ATLAS seria uma busca nova, com regra escrita antes. E cuidado: muitas supernovas foram achadas pelo próprio ATLAS

## O que proponho, se os avisos pararem

1. **Estrelas:** passa a olhar o acervo antigo das placas, um pouco por dia. A APPLAUSE pode somar a Harvard, se passar na prova dela, que é outro trabalho.
2. **Testemunha:** troca a lista de supernovas pela do Sky Patrol V3 e continua nas fotos que o ZTF já abriu. As noites de dezembro ganhariam de volta as estrelas que só outros telescópios notaram. Isso muda a regra dela, então pede regra nova, escrita antes.
3. **ASAS-SN para Estrelas:** só depois de regra escrita antes, exemplo conhecido e alarme falso medido, como toda fonte.
4. **ATLAS:** só para conferir achados e pistas, poucos lugares por vez.

Antes de ligar o Sky Patrol V3 falta:

- Saber se ele responde sempre ao GitHub. Em 30/12 foram dois testes da página de estado dele: às 15h16 UTC, duas tentativas de 60 segundos sem resposta, e às 17h37, resposta em meio segundo. A curva de uma estrela ainda não foi pedida de lá. O limite sem conta é de 500 pedidos por dia para cada endereço, e o GitHub divide endereços com outras pessoas
- Achar a licença por escrito. A página pede [citação](https://asassn-v3.ifa.hawaii.edu/docs/citation.html), e não encontramos um texto de licença para os dados
- Respeitar o aviso do site: robôs que varrem páginas não podem entrar nos dados, e programas que usam a consulta podem ([robots.txt](https://asassn-v3.ifa.hawaii.edu/robots.txt))
- Não criar conta sem o sim do dono. Sem conta cabe um pedido por estrela, direto pelo número do Gaia DR4: cerca de 200 KB e 2 a 7 segundos cada

As outras fontes, vistas do GitHub nos mesmos dois testes: o Rubin pelo ALeRCE respondeu em menos de meio segundo nas duas vezes. O serviço da APPLAUSE também respondeu, mas o banco de dados dela estava sem conexão livre no primeiro teste, e não foi perguntado no segundo.

## O sinal para agir

Uma noite sem nenhum aviso não basta: a cúpula fecha. Proponho agir com um texto oficial, ou com mais de sete dias seguidos sem aviso.

## Crédito do ATLAS

A frase oficial está em `modules/witness/README.md`, na seção Sources. Artigos: [Tonry e outros, 2018](https://doi.org/10.1088/1538-3873/aabadf), [Smith e outros, 2020](https://doi.org/10.1088/1538-3873/ab936e) e [Shingles e outros, 2021](https://www.wis-tns.org/astronotes/astronote/2021-7).
