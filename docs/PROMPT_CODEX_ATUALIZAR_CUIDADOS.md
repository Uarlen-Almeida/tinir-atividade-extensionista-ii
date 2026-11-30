# Prompt para o Codex — publicar Cuidados e segurança

Execute no Codex conectado à VPS. Esta atualização acrescenta conteúdo e navegação ao Tinir existente.

---

Atualize o Tinir com a seção pública **Cuidados e segurança**, em `/cuidados/`, obtendo o código de https://github.com/Uarlen-Almeida/tinir-atividade-extensionista-ii, branch `main`.

## Contexto

- VPS 46.202.150.126, Ubuntu 24.04, aaPanel/Apache com outros sites em produção.
- Domínio https://tinir.com.br; certificados e proxy já configurados.
- Instalação informada: `/opt/tinir/app`, ambiente `/opt/tinir/app/.env`, Compose `/opt/tinir/app/compose.yaml`, projeto `tinir_extensionista`. Confirme os caminhos, overrides e serviços efetivos antes de executar comandos.
- Django/PostgreSQL em Docker; serviço `app`, banco `db`. Há chat e agenda já implantados. Preserve o estado atual de `TINIR_CHAT_ENABLED`, validações, permissões e rotina de descarte.
- Esta entrega inclui página pública, CSS, URL/view e links no início, menu, rodapé, ajuda, perfil, agendamento e chat. Não inclui migrações nem dependências novas.

## Execução

1. Confira o commit atual, alterações locais e imagem efetiva. Leia `docs/CUIDADOS.md` e revise o diff do novo commit. Se houver melhorias feitas diretamente na VPS, preserve e concilie essas mudanças. Não use reset destrutivo nem sobrescreva `.env`.

2. Registre o estado do app, uso de recursos, resposta HTTPS do Tinir e a linha de base já usada para os outros sites. Preserve a referência exata da imagem atual e uma cópia restrita da configuração necessária para recuperação. Se os serviços estiverem degradados ou os recursos insuficientes, pare antes da troca e informe o achado.

3. Prepare a nova imagem antes de substituir o app, sem builds simultâneos. Execute `python manage.py check` com a nova imagem e confira a coleta de estáticos durante o build. Confira que esta mudança não introduz migrações. Não rode testes que criem dados no banco de produção e não execute seeds.

4. Mantendo os caminhos efetivos confirmados, o fluxo padrão é:

   ```bash
   docker compose --env-file /opt/tinir/app/.env -p tinir_extensionista -f /opt/tinir/app/compose.yaml build app
   docker compose --env-file /opt/tinir/app/.env -p tinir_extensionista -f /opt/tinir/app/compose.yaml up -d --no-deps --no-build --pull never --wait app
   ```

   Se a instalação utiliza tags ou overrides, adapte apenas a referência do app. Não recrie o banco. Não aplique o prompt antigo de instalação do chat: ele pode pausar uma configuração que já foi habilitada. Preserve o valor atual da flag e das demais variáveis.

5. Verifique HTTP 200 de `/cuidados/` sem login, título, conteúdo, CSS e links. Confira início, ajuda, perfil público e entrada. Com uma sessão de teste já autorizada, confira também agendamento e chat, se habilitado, sem enviar mensagens reais. A orientação deve aparecer mesmo quando o chat está pausado. Verifique layout no celular e ausência de rolagem horizontal, sem afirmar teste em aparelho físico se não o executou.

6. Confira saúde do app, estado efetivo da flag e comparação da linha de base dos demais sites. Se a nova versão falhar, recoloque somente a imagem do app que estava em execução imediatamente antes desta atualização, preservando configuração e banco. Não volte a uma imagem anterior à implantação do chat. Esta mudança não exige restauração do banco nem reversão de migrações.

## Limites desta atualização

Não altere senhas, contas, validações, dados de participantes, reservas ou conteúdo de conversas. Não mude DNS, firewall, SSH, certificados, proxy ou vhosts. Não reinicie VPS, Docker, Apache ou aaPanel. Não execute `docker compose down`, limpeza de volumes, `docker system prune` nem atualizações de pacotes do sistema.

## Entrega

Informe commit e imagem implantados, URL https://tinir.com.br/cuidados/, verificações realmente executadas, estado preservado do chat e confirmação dos demais serviços. Não publique credenciais ou dados pessoais. Se houver impedimento, indique o motivo específico e o próximo passo necessário.
