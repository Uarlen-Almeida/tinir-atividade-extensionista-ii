# Prompt para o Codex — ocultar contato no próprio perfil e agenda

Atualize o Tinir na VPS com a correção de visualização do próprio perfil e da própria agenda pública, disponível na branch `main` de https://github.com/Uarlen-Almeida/tinir-atividade-extensionista-ii.

1. Confira a revisão atual, o commit alvo, o diff e a configuração Docker efetiva. Preserve alterações locais, a imagem anterior, as configurações, os volumes e os demais sites. A última configuração conhecida era `/opt/tinir/app`, projeto `tinir_extensionista`, serviço `app`.
2. Esta correção não cria migrações. Se a atualização anterior de publicação de oportunidades ainda não tiver sido aplicada, confira o plano de migração e siga também [o prompt daquela atualização](PROMPT_CODEX_PUBLICAR_OPORTUNIDADES_AUTOMATICAMENTE.md). Se o banco já estiver atualizado, com os nomes efetivos conferidos, em `/opt/tinir/app`:

   ```bash
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml build app
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml up -d --no-deps --no-build --pull never --wait app
   ```

3. Com as contas de teste autorizadas, confira o perfil público e a agenda pública. O profissional dono não vê botões de conversar ou consultar pelo Tinir e WhatsApp, nem opções para solicitar horários na própria agenda. Ele tem atalhos para editar o perfil e gerenciar a agenda. URLs antigas de contato próprio redirecionam para o perfil público quando a respectiva opção está disponível. Na conta cliente os controles continuam visíveis conforme a configuração do chat, do WhatsApp e da disponibilidade. Não abra conversa, envie mensagens ou crie reservas reais para testar.
4. Confirme HTTPS, saúde do app e dos demais sites. Informe SHA e verificações. Se necessário, recoloque só a imagem anterior do app; preserve banco, Apache, aaPanel e certificados. Não derrube o Compose inteiro nem reinicie a VPS.
