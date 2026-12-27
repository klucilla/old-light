# luz-3-estrelas (pasta stars)

Pergunta: o que esta estrela fez em 130 anos?

Cena: T Coronae Borealis. A faixa de luz anda de 1890 até hoje, a curva se desenha à tinta e a estrela brilha conforme o ano, com som opcional. Em 1946 ela explode.

Dados: chapas de Harvard (DASCH DR7), API pública sem chave: https://api.starglass.cfa.harvard.edu/public/dasch/dr7/ (querycat, lightcurve, cutout). Documentação: https://dasch.cfa.harvard.edu/dr7/web-apis. O limite é por IP, então guarde em cache. Parte moderna: ASAS-SN, ZTF e Gaia.

Gabarito: reencontrar dez estrelas variáveis conhecidas e não inventar mudança em dez estáveis. Se as chapas não pegaram o pico de 1946, diga na tela.

Depois: procurar variáveis que ainda não estão no catálogo VSX, da AAVSO. É aqui que uma estrela pode ganhar o meu nome. O envio é meu.

Cuidado: trocar de telescópio ou de chapa cria mudança de brilho falsa. Toda curva mostra a margem de erro.

---

## Nota da luz-0-maestro, 27/12/2026

O texto acima é o original. Até 11/12/2026 não havia registro de nova explosão da T Coronae Borealis. Confira de novo antes de publicar qualquer frase sobre a próxima.

---

Leia antes de começar: [docs/research/stars.md](../research/stars.md)

---

## Rodada 3: a caçada (27/12/2026)

500 estrelas, juntando as chapas de Harvard e o Gaia DR4. Procure explosões e sumiços.

1. Escreva como as 500 são escolhidas, o que conta como explosão e o que conta como sumiço. Commit antes de baixar as curvas.
2. **Mudança lenta menor que 0,2 magnitude por século não conta.** Troca de telescópio ou de chapa cria isso sozinha.
3. Sumiço só vale se a chapa chegava fundo o bastante para mostrar a estrela. Explosão só vale em mais de uma chapa, ou numa só com a imagem recortada, olhada e sem defeito.
4. Alarme falso: a mesma busca em estrelas estáveis e em posições vazias do céu.
5. O Gaia DR4 já entrou na primeira cena: use o mesmo caminho. Onde ele não tiver a curva de uma estrela, diga quantas ficaram só com as chapas.
6. Já conhecida? VSX, SIMBAD e ADS.

O limite da API de Harvard é por IP: cache sempre.

**Vitrine:** 5 exemplos. A T Coronae Borealis já é o primeiro.
