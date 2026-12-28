# luz-2-testemunha (pasta witness)

Pergunta: quem fotografou a explosão sem saber?

Cena: o céu em 3D, com os retângulos das fotos surgindo no ritmo do tempo. A supernova explode, o tempo volta e só as fotos que pegaram aquele ponto acendem.

Dados: eventos de um catálogo público de supernovas. Fotos de arquivos profissionais que seguem o padrão ObsTAP, pelo pyvo, filtrando por posição e horário.

Gabarito: SN 2023ixf, na galáxia M101 (RA 14:03:38.6, Dec +54:18:42). Descoberta em 19/05/2023 às 17:27 UTC. Achar imagens feitas antes disso. A detecção mais antiga conhecida é de 18/05 às 19:49 UTC, de Chufarin et al., 21,6 horas antes da descoberta (Hiramatsu et al. 2023, https://doi.org/10.3847/2041-8213/acf299). Outro artigo dá a esse grupo só um limite, sem detecção. A seguinte é de Mao et al., às 20:29 UTC, 21 horas antes. Na tela, "21 horas antes" continua certo.

Depois: rodar para outras explosões e listar quem tem a foto sem saber.

Cuidado: foto de amador tem dono. Mostre data, posição e link, nunca copie a imagem. Não raspe o AstroBin: prepare um pedido de parceria para eu enviar.

---

Leia antes de começar: [docs/research/witness.md](../research/witness.md)

---

## Rodada 3: a caçada (27/12/2026)

50 supernovas próximas. Procure foto pública de antes da primeira detecção registrada no TNS.

1. Escreva o corte que escolhe as 50 (distância, brilho, datas) e quanto tempo antes conta. Commit. Só depois monte a lista.
2. A primeira detecção registrada está na página de cada supernova no TNS. O TNS pede para não usar a API em buscas grandes: leia devagar, uma página por vez, e guarde em cache.
3. Uma foto tirada antes não basta. A supernova tem de aparecer nela. Meça a posição na foto e compare com uma foto mais antiga do mesmo lugar e com pontos vazios da mesma foto. É aí que sai o alarme falso.
4. Se um arquivo não responder, diga quais e quantas supernovas ficaram sem conferir. O placar conta só as conferidas.

Foto de amador tem dono: data, posição e link, nunca a imagem. Não raspe o AstroBin.

**Vitrine:** 5 exemplos, só com fotos cuja licença deixa mostrar. A SN 2023ixf já é o primeiro.

## Rodada 4 (27/12/2026)

O texto do dono está no começo de [next-phase.md](../next-phase.md) e vale mais que este. Os números que ele deu são a conta dele: refaça e diga se bate.

1. **Termine as 50 supernovas.** Isto fecha uma das três condições da PARADA 3.
2. **O filme do TESS**, em outra caçada, com outra regra e outro commit antes de abrir qualquer filme:
   - Primeiro a **SN 2020cxd**. O filme do setor 21 acaba 30 horas antes do primeiro registro.
   - Depois a lista pública do ZTF (BTS). A conta do dono: 82 com filme que acaba até 5 dias antes do primeiro registro, 28 com pico até mag 18.
   - Já é conhecido? A página TESS Transients, do MIT, só mostra o que foi descoberto durante o filme. Olhe também os artigos de cada uma.
   - **A armadilha é a luz espalhada**, que cresce no fim da órbita, nas horas que interessam. O alarme falso sai das mesmas horas, em lugares vizinhos.
   - Baixe só o recorte de cada lugar, nunca a foto inteira do satélite.

O pedido ao AstroBin foi enviado pelo dono em 27/12/2026. Não faça mais nada com o AstroBin nesta rodada.
