# Próxima fase

Decidido pelo dono em 27/12/2026. **Só registro: nada daqui começa antes da PARADA 2.**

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

- **A aprovação é uma regra, não uma trava.** As sessões usam o GitHub com a conta do dono. Tecnicamente, uma delas conseguiria aprovar o `registro-oficial`.
- **CC BY 4.0 vale só para o que é nosso.** Fotos e tabelas de Harvard, NASA, ESA, Pan-STARRS e outros seguem os termos de cada um. As estrelas do globo da Testemunha são do catálogo Hipparcos, da ESA, que não permite uso comercial (CC BY-NC 3.0 IGO). A base precisa dizer o que é de quem. O código continua em Apache 2.0.
- **O MPC verifica quem envia.** Sem essa verificação, ele não processa achados em arquivos públicos. É um pedido do dono, com antecedência. Ver [asteroids.md](research/asteroids.md).
- **PR aberto pelo robô espera um clique.** Com o token padrão do Actions, os testes desse PR ficam parados até alguém com acesso clicar em "Approve workflows to run" ([regra do GitHub](https://docs.github.com/en/actions/concepts/security/github_token)).
- **Tarefa agendada pode parar.** O GitHub desliga as agendadas de um repositório público depois de 60 dias sem atividade.
