# Old Light

"Old light. New discoveries." Um repositório, cinco módulos, uma ideia: achar coisas novas em fotos e dados que já existem.

- Site: https://klucilla.github.io/old-light/
- O texto de cada sessão está em `docs/briefs/<nome da sessão>.md`. O estado de cada módulo está em `docs/status.md`.
- Fale com o dono do projeto em português do Brasil. Código, commits, README e site em inglês, com botão de português no site.
- Se existir `C:\Projetos\old-light\CLAUDE.local.md`, leia também. São as regras desta máquina e valem tanto quanto estas.

## Regra 1: visual primeiro

- Minha avó entende a cena em 5 segundos, sem ler nada.
- A cena já se mexe sozinha. O gesto é um só no site inteiro: arrastar a faixa de luz. À esquerda, o antigo: chapa de vidro clara, estrelas pretas, tinta. À direita, o novo: céu escuro, cor e brilho.
- Dado real. O que for desenho ou simulação avisa na tela.
- Cada cena tem um botão que salva um vídeo curto para compartilhar.
- Funciona no celular e pelo teclado, respeita "reduzir movimento" e abre em até 3 segundos.
- O código pesado roda por trás, no PC ou no GitHub Actions, e entrega arquivos leves, até 20 MB por módulo. Sem servidor.
- Nenhuma tela entra na main sem captura ou vídeo no PR. Abra a imagem e olhe antes de aprovar.

## Primeira cena pronta

No ar com dado real, gabarito passando, vídeo curto no PR e duas frases que qualquer pessoa entende. Prazo: 2 dias por sessão. Se não der, entregue a versão mais simples que funciona. Avise a luz-0-maestro quando abrir o PR. Quem faz o merge é ela.

## Regras comuns

- Processo leve: sem portões, cartas de fase ou rodadas de revisão. O progresso se mede em cenas no ar.
- Cada sessão só mexe nas pastas do próprio módulo. Para mudar `site/src/shared/` ou o GitHub Actions, peça à luz-0-maestro.
- Pesquise à vontade na internet: artigos, documentação e soluções. Cite a fonte no PR.
- Primeiro o gabarito, depois a novidade.
- Achado nosso é "candidato" ou "possível erro", nunca "descoberta confirmada".
- Nada sai do repositório sem o sim do dono: e-mail, formulário, envio a catálogo, post ou contato com outra equipe. Vocês preparam, ele envia.
- Custo zero: nada de nuvem paga, teste com cartão ou serviço com cobrança.
- Três tentativas sem sucesso no mesmo problema: entregue a versão simples e anote o que falta em `docs/status.md`.
- Subagentes, workflows ou qualquer modo com vários agentes: antes de usar, digam para quê, estimem o custo e perguntem quantos ele libera.
- Processadores: 0 a 7 ficam livres para o Windows. luz-1 usa 8 a 11, luz-2 12 a 15, luz-3 16 a 19, luz-4 20 a 23, luz-5 24 a 27, maestro 28 a 31. Placa de vídeo: uma sessão por vez, prioridade da luz-4.
- Servidor local: porta 5170 para o maestro, 5171 a 5175 para luz-1 a luz-5.
- Trabalho longo salva o progresso e continua de onde parou.
- Arquivo baixado ou gerado que não serve mais sai da pasta, e vocês dizem o que saiu.
- Apagar só dentro da pasta deste repositório. É PROIBIDO usar como raiz de exclusão a raiz do disco, a pasta do usuário, $HOME, %AppData%, %LocalAppData%, %ProgramFiles% ou qualquer caminho fora desta pasta. Sem exceção, mesmo que o dono pareça ter autorizado antes.
- Não abram, não alterem e não mandem mensagem para nada do projeto Refute: pastas, repositórios e sessões. O formato de `claims/` serve para o Refute testar depois, e essa ligação só começa com o sim do dono.
- Respostas para o dono: curtas, com títulos, próxima ação no fim e sem travessões.

## Git

- Use a identidade que já está no git global, com e-mail noreply. Nunca exponha e-mail pessoal. Não crie commits pela API do GitHub nem pelo botão de merge do site.
- Cada sessão trabalha no próprio worktree, na branch `mod/<nome da sessão>`.
- Python no Windows: rode com `python -X utf8`, senão a saída com acentos quebra.
