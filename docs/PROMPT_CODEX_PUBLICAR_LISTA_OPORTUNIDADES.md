# Prompt para o Codex — publicar a busca de oportunidades

No Codex conectado à VPS, atualize o Tinir com a página **Encontrar oportunidade** da branch `main` de https://github.com/Uarlen-Almeida/tinir-atividade-extensionista-ii. A página fica em `/oportunidades/` e tem entrada no menu ao lado de **Encontrar diarista**, na página inicial e no painel do profissional.

1. Confira o commit atual na VPS, o commit alvo e o diff. Preserve alterações locais, configurações, credenciais e a imagem anterior. Confirme saúde e folga de recursos. A última configuração conhecida era `/opt/tinir/app`, projeto Compose `tinir_extensionista`, arquivo `compose.yaml` e serviço `app`.
2. Gere somente a imagem do app. A busca não cria migração, mas depende da atualização anterior de data e período (`market.0005_opportunity_schedule`). Confira `migrate --plan`. Se ainda faltar a migração anterior, siga [o prompt de data e período](PROMPT_CODEX_ATUALIZAR_OPORTUNIDADES.md) para backup e migração antes da troca. Se já estiver aplicada, com os caminhos conferidos, em `/opt/tinir/app`:

   ```bash
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml build app
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml up -d --no-deps --no-build --pull never --wait app
   ```

3. Confira HTTPS, o menu e `/oportunidades/`. Sem login a página orienta a entrar; para clientes oferece **Publicar oportunidade**; profissionais com perfil aprovado e publicado podem consultar os pedidos. Confira filtros, data e período, além dos links de chat e WhatsApp conforme as regras existentes. A listagem não exibe nome, descrição ou telefone do cliente, nem mostra pedidos de contas bloqueadas, pendentes, encerrados ou com data vencida. Se não houver pedidos reais habilitados, confira a tela vazia em produção e execute `python manage.py test market.test_opportunity_list --noinput` em banco descartável. Não altere contas, autorizações ou oportunidades reais para testar.
4. Confirme a saúde dos demais sites e informe SHA, ações e verificações. Se necessário, recoloque somente a imagem anterior do app. Preserve banco, volumes, Apache, certificados e aaPanel. Não use `docker compose down`, prune, atualização do sistema ou reinicialização da VPS.
