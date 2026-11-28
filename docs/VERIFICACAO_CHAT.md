# Verificação técnica — chat do piloto

Data: 28/11/2026. Alteração sobre a agenda existente; verificação em ambiente isolado. Este documento não atesta implantação na VPS nem uso por participantes reais.

## Testes automatizados

- Python 3.12, Django 5.2.19 e PostgreSQL 16.2 temporário, sem conexão com a VPS.
- **56 testes passaram**, sem cenários ignorados: 34 testes existentes de mercado/agenda e 22 testes do chat, incluindo 4 cenários de concorrência PostgreSQL.
- `manage.py check`: sem problemas.
- `makemigrations --check --dry-run`: nenhuma alteração pendente.
- `collectstatic` com armazenamento de produção/WhiteNoise: concluído, incluindo CSS/JavaScript novos.
- `node --check static/messaging/chat.js`: sintaxe válida.
- Migração ensaiada desde `market.0001` com perfis existentes: texto/estado preservados; agenda inicialmente privada; perfil antes oculto por não publicar telefone permanece oculto; perfil público permanece público; nenhuma validação automática de participantes.

### Cenários cobertos

| Área | Verificações |
| --- | --- |
| Autorização | Páginas, feed, envio, leitura, ações e denúncias negados a terceiros, inclusive administrador que não participa |
| Confirmação | Permissão específica, auditoria, ausência de autovalidação e suspensão após alteração de dados |
| Convites | Uma primeira mensagem; aceite/recusa somente por quem recebe; envio liberado após aceite |
| Privacidade | Perfil/agenda sem WhatsApp; autorização e retirada de número; novo telefone não herda permissão antiga do chat |
| Reservas | Consentimento de contato opcional e revogável; acontecimentos não confirmam reservas; cancelamento preserva regras |
| Segurança de conteúdo | Texto escapado, POST/CSRF, GET sem mutação de leitura, respostas privadas sem cache |
| Abuso | Limites de mensagens/conversas, bloqueio nos dois sentidos, revogação e conta inativa |
| Histórico | Paginação de 50, ordem, cursor de leitura monotônico sem consumir nova chegada, duplicatas idempotentes |
| Moderação | Somente mensagem recebida pode ser denunciada; painel mostra mensagem selecionada, acesso auditado e encerramento registrado |
| Retenção | Prévia sem apagar; denúncia pendente preservada; vencidos removidos sem apagar conta/reserva; serviço futuro estende o prazo |
| Concorrência | Dois envios ordenados; primeiro envio duplicado produz uma conversa/mensagem; confirmação de reserva com envio sem deadlock; bloqueio versus envio |
| Pausa | Sem novos envios; histórico/denúncia/retirada de contato/bloqueio continuam disponíveis |

## Conferência visual e funcional no navegador

Prévia interna de desenvolvimento com participantes fictícios e adaptador de sessão apenas de QA, fora do repositório. Esse adaptador não integra a aplicação nem o deploy e não substitui os testes de autenticação/permissão.

- Layout de computador: lista lateral, conversa e compositor; mensagens próprias à direita e recebidas à esquerda, com eventos centralizados.
- Quadros de visualização com largura real de 390px e 320px no navegador: sem overflow horizontal; envio e caixa de texto dentro da largura; lista/conversa separadas e botão voltar.
- Envio pelo formulário real, inclusive texto com várias linhas; confirmação visível e limpeza do texto enviado.
- Opções de privacidade visíveis em 320px; bloqueio desabilitou envio, desbloqueio o reativou.

Limites: a conferência responsiva foi feita em quadros de navegador, não em aparelhos físicos. Teclado móvel, zoom/fonte ampliada, conexão intermitente em aparelho real e latência da VPS devem ser conferidos no aceite do deploy. O teste visual não executou envio de WhatsApp.

## Ambiente e publicação

Docker não foi executado nesta verificação. O schema e a concorrência foram testados diretamente em PostgreSQL temporário. A imagem, Compose, proxy Apache, certificados, rotina diária e ciclo dos backups precisam de verificação pelo Codex na VPS, seguindo o prompt específico. Não foram alterados serviços, contas ou dados de produção nesta implementação.
