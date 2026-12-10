# Prompt para o Codex — data e período das oportunidades

No Codex conectado à VPS, atualize o Tinir com a alteração de **Publicar oportunidade** da branch `main` de https://github.com/Uarlen-Almeida/tinir-atividade-extensionista-ii. O formulário de cliente agora exige data de hoje ou futura, conforme o horário de Ariquemes, e uma opção: **Manhã**, **Tarde** ou **Dia inteiro**. O texto dos registros antigos é preservado; ao editá-los pela área do cliente, é preciso escolher data e período. Para a versão atual com publicação automática, siga também [o prompt da nova regra](PROMPT_CODEX_PUBLICAR_OPORTUNIDADES_AUTOMATICAMENTE.md).

1. Confira o commit atual da VPS, o commit alvo e o diff. Preserve alterações locais, configurações, credenciais e a tag ou o ID da imagem anterior. Confirme a saúde dos serviços e margem para build e backup. O Compose já usou `/opt/tinir/app`, `.env`, `compose.yaml`, projeto `tinir_extensionista` e serviço `app`; confirme os nomes efetivos. Garanta um backup PostgreSQL do Tinir em local restrito antes da migração.
2. Obtenha o código novo e prepare a imagem somente do `app`. Confira `migrate --plan`: é esperada `market.0005_opportunity_schedule` e, se Bairros ainda não tiver sido atualizado, sua dependência `market.0004_neighborhood_admin_labels`. A migração nova adiciona campos e valida sua combinação, sem inventar datas ou sobrescrever o texto anterior. Investigue migrações inesperadas antes de aplicar. Com caminhos padrão conferidos, em `/opt/tinir/app`, o fluxo é:

   ```bash
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml build app
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml run --rm --no-deps app python manage.py migrate --plan
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml run --rm --no-deps app python manage.py migrate --noinput
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml up -d --no-deps --no-build --pull never --wait app
   ```

3. Em banco descartável, confira `python manage.py test market.tests --noinput`. Em produção, confira por HTTPS que o formulário de cliente pede data e período, que as oportunidades antigas mantêm o prazo anterior e que a listagem de administração exibe a nova coluna quando a conta já tem acesso a **Oportunidades**. Não publique oportunidades reais para testar. Preserve as permissões e as configurações de chat e agenda.
4. Confirme saúde do Tinir e dos demais sites. Informe SHA, migrações aplicadas e resultados. Se o app precisar de reversão, recoloque a imagem imediatamente anterior mantendo a estrutura aditiva do banco. A versão antiga não apresenta os novos campos; depois de haver dados em produção, não reverta a migração sem um plano que preserve esses dados.

Não recrie o PostgreSQL, não derrube o Compose inteiro e não altere Apache, aaPanel, certificados, firewall ou outros serviços.
