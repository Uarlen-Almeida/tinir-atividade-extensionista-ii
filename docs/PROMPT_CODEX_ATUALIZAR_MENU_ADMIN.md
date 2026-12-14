# Prompt para o Codex — menu lateral na administração do Tinir

Atualize o Tinir na VPS para incluir o novo painel de `/admin/`. Repositório: https://github.com/Uarlen-Almeida/tinir-atividade-extensionista-ii. O alvo é o commit da `main` que adiciona este arquivo (mensagem: **feat: reorganizar a administração do Tinir com menu lateral responsivo**). A mudança não exige migração, novas dependências nem alteração de permissões.

1. **Confira antes de alterar.** Identifique o checkout, o projeto e a imagem em execução. Referências: `/opt/tinir/app`, Compose `tinir_extensionista`, serviço `app`. Confira recursos, saúde do app e do banco, HTTPS do Tinir, aaPanel e a linha de base dos demais sites. Se houver instabilidade, pare. Preserve banco, volumes, `.env`, certificados, Apache, firewall e serviços vizinhos. Não exiba segredos nem dados pessoais. Não execute `compose down`, limpeza global ou reinicialização da VPS.
2. **Confira a versão.** Confirme o remoto, rode `git fetch origin main` e identifique o SHA alvo com `git log -1 --diff-filter=A --format=%H origin/main -- docs/PROMPT_CODEX_ATUALIZAR_MENU_ADMIN.md`. Revise o diff da versão implantada até o alvo. Registre SHA e ID da imagem anterior do app e guarde uma etiqueta local exclusiva para poder restaurá-la. Se houver divergência, alterações locais conflitantes, migrações pendentes ou mudanças operacionais fora do escopo, pare e informe. Se já estiver implantado, apenas valide.
3. **Atualize somente o app.** Avance o checkout por fast-forward até o SHA conferido. No diretório confirmado, execute um comando por vez e pare se houver erro. O Dockerfile coleta os estáticos durante o build.

   ```bash
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml build app
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml run --rm --no-deps app python manage.py check
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml run --rm --no-deps app python manage.py migrate --check
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml up -d --no-deps --no-build --pull never --wait app
   ```

4. **Valide.** Confira saúde, página inicial, acesso anônimo a https://tinir.com.br/admin/ com redirecionamento para o login e resposta 200 dos arquivos versionados de `tinir_admin/` (CSS, JS e SVG, pelos caminhos do manifesto). Se tiver sessão administrativa autorizada, verifique o menu no computador e no celular, a marcação da página atual e os atalhos da visão geral. Confira se cada conta vê apenas as seções permitidas. Não modifique registros para testar. Se não tiver sessão, indique a conferência manual pendente. Referências com dados fictícios: [computador](admin/painel.png) e [celular](admin/menu-celular.png).
5. **Em caso de regressão**, restaure a etiqueta da imagem do app a partir do ID preservado e recrie somente `app` com o mesmo comando `up` acima, sem build nem pull. Confirme o ID restaurado e a saúde. Preserve os dados. Informe os SHAs, o resultado da publicação ou reversão, os testes realizados e o estado dos outros sites.
