# Verificação técnica da agenda — 28/11/2026

## Executado

- **34 testes Django aprovados em PostgreSQL 16.2 isolado**, incluindo os oito testes anteriores e três testes de concorrência com conexões independentes. Nenhum teste ignorado nessa execução.
- Concorrência: duas confirmações para períodos sobrepostos; dois serviços manuais criando períodos ainda inexistentes; confirmação concorrendo com serviço manual. Apenas uma reserva prevalece.
- Permissões, CSRF, consentimento, isolamento de dados, agenda oculta, vencimento, duplicatas, limite de pedidos, cancelamento, cópia da semana e preservação da seleção após cadastro.
- Teste HTTPS de origem confiável aceita e origem externa rejeitada, mantendo CSRF ativo.
- Migração de um perfil fictício existente em `0001` para `0002`: nome/status/texto de disponibilidade preservados e publicação da agenda desativada.
- `manage.py check`: sem problemas; `makemigrations --check --dry-run`: nenhuma alteração pendente.
- `collectstatic` em configuração de produção: 135 arquivos, 393 pós-processamentos concluídos.
- `compose.test.yaml`: YAML analisado, rede isolada e ausência de portas/volumes de produção conferidas.
- Navegação real em Chromium 158 com Playwright: consulta pública, login mantendo dia inteiro selecionado, envio, confirmação pelo profissional, atualização para o cliente e cancelamento.
- Tela de 390 px sem rolagem horizontal; inspeção das capturas da agenda pública, confirmação no celular e agenda profissional em desktop.
- Nenhum erro JavaScript ou resposta HTTP 500 no fluxo de navegador verificado.
- Durante essa revisão, foi identificado e corrigido um bloqueio de formulário associado ao antigo `Referrer-Policy: no-referrer`. A configuração passou a `same-origin`, sem desativar CSRF.

Os dados de demonstração, senhas, banco de teste e ferramentas locais de navegador/PostgreSQL não integram o repositório nem as dependências de produção.

## Limites da verificação

- Docker não está disponível no ambiente de preparação. Build e execução de `compose.test.yaml` e da imagem de produção devem ser verificados na VPS antes da implantação.
- O fluxo de navegador foi verificado em HTTP local; o comportamento externo HTTPS/aaPanel deve ser confirmado no deploy. Houve também testes Django simulando requisições HTTPS e validação de origem.
- VPS, domínio, certificados e outros sites não foram alterados nesta entrega.
- Testes com participantes reais, usabilidade com tecnologias assistivas e evidências comunitárias continuam pendentes. As verificações técnicas não comprovam aplicação da atividade extensionista.

Referência da correção de formulário: [documentação oficial do Django sobre CSRF e remoção de Referer](https://docs.djangoproject.com/en/5.2/ref/csrf/#removing-the-referer-header).
