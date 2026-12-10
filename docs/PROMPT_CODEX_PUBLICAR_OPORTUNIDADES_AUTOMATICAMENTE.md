# Prompt para o Codex — publicar oportunidades de clientes validados

Atualize o Tinir na VPS a partir da branch `main` de https://github.com/Uarlen-Almeida/tinir-atividade-extensionista-ii. No fluxo novo, **Publicar oportunidade** e **Editar** publicam imediatamente quando a conta do cliente está ativa, com contato e participação confirmados. A publicação independe de o chat estar ligado. Preserve as regras de privacidade da listagem e a autorização de WhatsApp.

1. Confira o commit em produção e obtenha o código novo sem sobrescrever alterações locais. Confirme os caminhos e o Compose efetivos (última configuração conhecida: `/opt/tinir/app`, projeto `tinir_extensionista`, serviço `app`). Registre a imagem anterior e a saúde dos serviços. Faça um backup restrito do PostgreSQL do Tinir antes da migração.
2. Gere somente a imagem do app. Em `migrate --plan`, confira a migração `market.0006_publish_validated_opportunities` e suas dependências caso ainda não aplicadas. Ela publica pendências de clientes já validados com data de hoje ou futura e bairro e serviço ativos. Pedidos recusados, encerrados, vencidos ou sem data não são alterados. Não mude permissões ou valide contas para executar a migração. Com os caminhos conferidos, em `/opt/tinir/app`:

   ```bash
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml build app
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml run --rm --no-deps app python manage.py migrate --plan
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml run --rm --no-deps app python manage.py migrate --noinput
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml up -d --no-deps --no-build --pull never --wait app
   ```

3. Confira por HTTPS `/oportunidades/`. Com as contas de teste autorizadas, confira a situação do pedido existente sem divulgá-lo nem criar outro: conta do cliente confirmada em **Administração → Usuários**, data vigente, serviço e bairro ativos, e perfil do profissional aprovado e publicado. Se elegível, o pedido deve aparecer na lista; se não aparecer, informe a condição que faltou. Para os fluxos de criação, edição, validação e revogação, execute `python manage.py test market.tests market.test_opportunity_list --noinput` em banco descartável.
4. Confirme a saúde do Tinir e dos demais sites. Informe SHA, migrações e verificações, sem dados pessoais. Se precisar voltar a imagem do app, as oportunidades publicadas pela migração continuam registradas; a reversão da migração não volta seus status em lote. Preserve banco, volumes, Apache, certificados, aaPanel e demais serviços.
