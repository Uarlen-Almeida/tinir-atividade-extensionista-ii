# Prompt para o Codex — atualizar Tinir com agenda

Copie o conteúdo abaixo para o Codex com acesso autorizado à VPS. Esta atualização já tem código e migração; a execução na VPS deve ser feita por esse ambiente.

---

Atualize o projeto **Tinir**, no domínio `tinir.com.br`, com a agenda por manhã/tarde e reservas confirmadas pelo profissional.

## Repositório e leitura inicial

- Repositório correto: https://github.com/Uarlen-Almeida/tinir-atividade-extensionista-ii (branch `main`). Não use o outro repositório chamado `tinir`.
- Leia `README.md`, `docs/AGENDA.md`, `docs/VERIFICACAO_AGENDA.md`, `docs/DEPLOY_AAPANEL.md`, `Dockerfile`, `compose.yaml`, `compose.test.yaml` e a migração `market/migrations/0002_professionalprofile_agenda_public_and_more.py`.
- Faça `git fetch origin`, identifique e registre o commit remoto que contém esta entrega. Antes de atualizar, registre também o commit e a imagem Docker atualmente implantados. Preserve mudanças locais legítimas e não faça reset forçado.
- Se ainda não houver implantação Docker do Tinir, execute o procedimento inicial de `docs/PROMPT_CODEX_DEPLOY.md`, incorporando as verificações desta agenda. Não presuma que a VPS já foi atualizada.

## Preservar os serviços existentes

- Diretório esperado: `/opt/tinir/app`; confirme o caminho real. O código Python deve ficar fora da raiz pública `/www/wwwroot/tinir.com.br`.
- Use os serviços existentes do projeto Compose `tinir_extensionista`: `app` e `db`. A aplicação continua acessível somente pelo loopback, normalmente `127.0.0.1:8011`.
- Preserve banco PostgreSQL, volume, `.env`, chave Django, senhas, porta, conta administrativa e dados já existentes.
- Reutilize o Apache e o certificado SSL configurados pelo aaPanel. Esta funcionalidade não exige alteração do proxy, TLS, DNS ou renovação. Se encontrar uma necessidade real, faça backup e restrinja a mudança ao Tinir.
- Não reinicie Docker/Apache globalmente, não execute limpezas globais, não use `down -v` e não altere outros sites, volumes, redes ou versões PHP.
- Não exponha `.env`, segredos, dumps, dados de clientes ou referências privadas em logs, chat ou repositório.

## Procedimento

1. Inspecione a implantação atual e a saúde do Tinir e dos demais sites. Verifique disco, memória e capacidade para construir a imagem e executar os testes temporários. Se houver risco concreto de impacto nos outros serviços, prepare a alternativa e informe antes de executar a etapa de risco.
2. Faça backup verificável do PostgreSQL do Tinir, fora da raiz pública e com permissões restritas. Registre caminho, tamanho e como restaurar; não mostre o conteúdo. Preserve uma cópia restrita do `.env`, do Compose efetivamente usado e da configuração do virtual host. Preserve/tagueie a imagem anterior para rollback.
3. Atualize o código para o commit identificado, com avanço normal da branch e revisão das alterações. Não gere novas migrações na VPS. A migração incluída adiciona estruturas de agenda e deixa a publicação desativada em perfis existentes.
4. Execute os testes com PostgreSQL isolado, sem conectar a suíte ao banco de produção. O arquivo `compose.test.yaml` usa outro projeto, rede própria, banco temporário em memória e nenhuma porta publicada. Suas credenciais fixas são exclusivamente do ambiente descartável de teste.

   ```bash
   docker compose -f compose.test.yaml -p tinir_agenda_tests config --quiet
   docker compose -f compose.test.yaml -p tinir_agenda_tests up --build --abort-on-container-exit --exit-code-from tests
   docker compose -f compose.test.yaml -p tinir_agenda_tests down
   ```

   Registre o código de saída do comando de testes antes da limpeza; a limpeza não pode esconder uma falha. Se houver outro teste em execução com esse nome, escolha um nome exclusivo para estes contêineres. Não prossiga se a suíte falhar. A suíte deve executar os cenários de concorrência em PostgreSQL, sem marcá-los como ignorados.

5. Valide o Compose de produção com `docker compose config --quiet`, construa `app` e revise `showmigrations`/`migrate --plan` com a nova imagem. O build já executa `collectstatic`; não tente escrever os arquivos estáticos dentro do contêiner final somente leitura.
6. Combine uma breve indisponibilidade restrita ao Tinir se necessária para aplicar o schema e trocar o código. Preserve `db` em execução. Após confirmar backup e plano, execute as migrações uma única vez com a nova imagem:

   ```bash
   docker compose build app
   docker compose run --rm --no-deps app python manage.py migrate --plan
   docker compose run --rm --no-deps app python manage.py migrate --noinput
   docker compose run --rm --no-deps app python manage.py check
   docker compose run --rm --no-deps app python manage.py check --deploy
   docker compose up -d --no-deps app
   ```

   Confirme os nomes reais dos serviços e o diretório antes de usar os comandos. Explique eventuais avisos de `check --deploy`; não silencie verificações. A política de HSTS existente deve permanecer compatível com o deploy anterior.

7. Aguarde o healthcheck e verifique erros de inicialização, migração, consultas e arquivos estáticos. Confirme a resposta HTTP local com `Host: tinir.com.br` e `X-Forwarded-Proto: https` e depois a resposta externa HTTPS.
8. Verifique, em ambiente isolado ou com contas de teste autorizadas, os fluxos abaixo. Não cadastre participantes fictícios como se fossem usuários reais e não envie mensagens a números de teste:
   - Agenda inicialmente privada; disponibilidade não preenchida aparece como “Não informado”.
   - Profissional informa manhã/tarde, registra serviço manual e publica a agenda somente com perfil aprovado e contato autorizado.
   - Cliente consulta sem login e mantém data/período escolhidos após entrar ou criar conta.
   - Cliente solicita um período ou o dia inteiro; o pedido fica pendente e não bloqueia a agenda.
   - Profissional confirma; o dia inteiro ocupa dois períodos de uma vez. A suíte automatizada cobre conflitos simultâneos.
   - Cancelamento pelo cliente mantém os períodos bloqueados até revisão do profissional.
   - Cópia de semana preserva reservas e períodos já preenchidos.
   - A agenda pública não contém nomes/telefones de clientes, referência privada nem links de detalhes de reservas.
   - Agenda oculta não fica acessível por URL direta. As partes ainda podem consultar os próprios compromissos.
   - CSS e formulários funcionam em celular; nomes, datas, botões e estados permanecem legíveis.
9. Confirme que os demais sites mantêm o estado observado antes da atualização e que o certificado/renovação do aaPanel continuam intactos.

## Regras do produto a preservar

- Dois períodos por dia. “Dia inteiro” reúne manhã e tarde; não define preço nem horas de serviço.
- Solicitação online de amanhã até 30 dias à frente. Para hoje, o cliente conversa pelo WhatsApp; o profissional pode registrar manualmente.
- Pedidos expiram em 24 horas ou após a data do serviço. A verificação é feita pela aplicação; não depende de Celery, Redis ou cron.
- Limite de cinco pedidos pendentes válidos por cliente, prevenção de duplicatas e confirmação exclusiva por período.
- Detalhes do serviço e pagamentos são combinados diretamente. WhatsApp usa link com mensagem para a pessoa revisar e enviar; não há envio automático.
- A edição da agenda não reenvia o perfil para moderação.
- A agenda começa privada. Não publique agendas em massa e não transforme textos antigos de disponibilidade em períodos livres.

## Rollback

- Se a nova aplicação falhar, restaure a imagem/commit anterior apenas do Tinir e mantenha o banco e seu volume.
- A migração é aditiva. Não reverta automaticamente para `0001`, pois isso remove tabelas e dados da agenda. Valide a compatibilidade do código anterior mantendo o schema adicional.
- Se houver necessidade real de restaurar o banco, pare apenas as escritas do Tinir, explique a perda potencial de dados posteriores ao backup e obtenha a decisão do responsável antes de restaurar. Nunca sobrescreva dados recentes silenciosamente.
- Registre o procedimento efetivamente usado e verifique saúde novamente.

## Entrega

Informe commit implantado, URL HTTPS verificada, estado dos contêineres, migração aplicada, testes executados (incluindo concorrência), backup e rollback disponíveis, situação dos outros sites e pendências. Explique ao responsável como entrar em **Minha área → Minha agenda** e ativar **Configurações → Mostrar minha disponibilidade no perfil**.

Não declare aplicação na comunidade ou coleta de evidências reais. Fotos, feedback e testes de usabilidade com participantes continuam pendentes. Não declare o deploy concluído sem verificar os contêineres e o domínio.
