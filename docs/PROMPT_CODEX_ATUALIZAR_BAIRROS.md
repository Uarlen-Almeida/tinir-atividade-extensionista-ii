# Prompt para o Codex — publicar administração de bairros

No Codex conectado à VPS, atualize o Tinir a partir da branch `main` de https://github.com/Uarlen-Almeida/tinir-atividade-extensionista-ii. A atualização troca o botão da página inicial para **Encontrar profissionais** e melhora a listagem **Administração → Bairros**, com busca, filtro por ativo, indicação de uso e inclusão, edição e exclusão individual.

1. Confira o commit, o Compose efetivo e diferenças locais. A instalação anterior usava `/opt/tinir/app`, `.env` e `compose.yaml` nesse diretório, projeto `tinir_extensionista`. Preserve alterações locais, segredos, overrides, a imagem anterior, o estado do chat e os demais sites. Registre saúde e margem de recursos antes da troca.
2. Prepare a nova imagem somente do serviço `app`. Confira `migrate --plan`: a migração `market.0004_neighborhood_admin_labels` apenas registra os rótulos do Django; não recria tabelas nem altera dados de bairros. Se surgirem migrações não previstas, investigue antes de aplicá-las. Com os caminhos padrão conferidos, em `/opt/tinir/app`, use:

   ```bash
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml build app
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml run --rm --no-deps app python manage.py migrate --plan
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml run --rm --no-deps app python manage.py migrate --noinput
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml up -d --no-deps --no-build --pull never --wait app
   ```

3. Confira a conta administrativa existente de Uarlen Almeida Lopes. Para o CRUD solicitado, se faltarem, conceda **somente** `market.view_neighborhood`, `market.add_neighborhood`, `market.change_neighborhood` e `market.delete_neighborhood` a essa conta, após confirmar o titular. Preserve as demais permissões e não conceda superusuário. A autorização de excluir não dispensa a conferência de vínculos.
4. Confira a página inicial por HTTPS e o acesso a `/admin/market/neighborhood/` com a conta autorizada. Em banco descartável, execute `python manage.py test market.test_admin_neighborhood --noinput`. O fluxo permite excluir um bairro livre e protege vínculos com perfis profissionais, oportunidades e agendamentos, incluindo registros encerrados ou cancelados. Não crie, renomeie, desative ou exclua bairros reais para testar. O menu de exclusão em lote fica desativado para permitir a revisão individual.
5. Confirme que o app e os sites existentes continuam saudáveis. Informe o SHA implantado, a migração, as permissões efetivas e as verificações realizadas. Em caso de falha, recoloque apenas a imagem imediatamente anterior do app; essa migração de rótulos não exige reversão de banco.

Preserve o PostgreSQL, os volumes, o Apache, os certificados, o aaPanel e as configurações de rede. Não use `docker compose down`, prune, atualização do sistema ou reinicialização da VPS.
