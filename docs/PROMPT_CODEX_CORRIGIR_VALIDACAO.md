# Prompt para o Codex — corrigir a orientação de validação e revisão de perfis

Execute no Codex conectado à VPS. O repositório já contém a correção; não é necessário reinstalar o Tinir nem recriar usuários.

---

Atualize o Tinir com a correção da interface de validação administrativa e confira o acesso do responsável à revisão dos perfis profissionais.

## Diagnóstico conhecido

Na captura enviada, o formulário “Validar participante” mostra uma conta com papel **Administração**. A versão anterior oferecia o formulário para essa conta, mas `verify_participant()` impedia a autovalidação no POST com `PermissionDenied`. Esse cenário foi reproduzido nos testes locais. Não se confirmou o log da requisição da VPS; se houver 403 em outro cenário, investigue separadamente antes de atribuir a causa.

Há duas revisões diferentes:

- **Usuário/participação no piloto:** valida contato e participação de clientes e profissionais. Alterar nome, telefone ou papel da conta invalida essa confirmação. Contas administrativas não são participantes a validar. A autovalidação continua proibida.
- **Perfil profissional/publicação:** editar o perfil pela área do prestador envia os dados para análise. A publicação é aprovada em **Perfis profissionais → Aprovar perfis selecionados**. Validar o usuário não aprova o perfil; aprovar o perfil não valida o usuário.

Não confunda o ID de `User` com o ID de `ProfessionalProfile`. Encontre o perfil pela relação `user` e confira nome e papel antes de qualquer ação.

## Atualização somente do app

1. Use https://github.com/Uarlen-Almeida/tinir-atividade-extensionista-ii, branch `main`. Confira o commit e leia o diff. A correção inclui `market/test_admin_validation.py` e os templates `templates/admin/market/`. Preserve alterações locais feitas na VPS.
2. Confira a instalação efetiva: anteriormente `/opt/tinir/app`, `.env` e `compose.yaml` nesse diretório, projeto `tinir_extensionista`. Preserve overrides, segredos, imagem atual e configuração para recuperação. Registre saúde/recursos e a linha de base HTTP dos sites existentes. Não exponha dados pessoais, tokens ou senhas no relatório.
3. Esta correção não altera schema nem dependências. Prepare a nova imagem e execute `manage.py check`. Os testes `market.test_admin_validation` e o teste existente de validação manual podem ser executados em banco descartável, nunca em produção. Preserve `TINIR_CHAT_ENABLED` e todas as configurações atuais.
4. Confirmados os caminhos e os serviços, o fluxo padrão é:

   ```bash
   docker compose --env-file /opt/tinir/app/.env -p tinir_extensionista -f /opt/tinir/app/compose.yaml build app
   docker compose --env-file /opt/tinir/app/.env -p tinir_extensionista -f /opt/tinir/app/compose.yaml up -d --no-deps --no-build --pull never --wait app
   ```

   Adapte referências de imagem/overrides somente se a instalação existente exigir. Não recrie o banco. Não mude DNS, firewall, SSH, certificados, Apache, aaPanel ou outros vhosts. Não execute `docker compose down`, prune, atualização de pacotes ou reboot.

## Conferir permissões do administrador existente

Identifique a conta administrativa do proprietário **Uarlen Almeida Lopes**, confirmando nome, papel e `is_staff`; não presuma um ID fixo. Não modifique as contas de cliente/profissional para transformá-las em administradores.

Confira se essa conta pode visualizar e alterar perfis profissionais. Se faltarem, conceda **somente** as permissões `market.view_professionalprofile` e `market.change_professionalprofile` à conta administrativa já existente, para permitir a revisão solicitada pelo proprietário. Preserve grupos e demais permissões; não conceda superusuário, permissão de excluir perfis ou permissão de alterar usuários. Não redefina senhas.

A validação de participantes continua usando `market.validate_participant`. Preserve essa permissão se já configurada. Se o problema também ocorrer ao validar outro cliente/profissional, confira o alvo, as permissões efetivas e os registros do app/proxy. Diferencie autorização, CSRF e eventual bloqueio do proxy. Não desative CSRF nem afrouxe a segurança para resolver um 403.

Não valide pessoas nem aprove perfis automaticamente. A atualização deve permitir que o responsável revise o prestador correto pelo painel, com auditoria normal.

## Conferência e entrega

- Contas administrativas devem mostrar **Não se aplica**, sem link de validar/revogar participante na lista.
- Uma URL antiga de autovalidação/conta administrativa deve exibir a explicação dentro do painel, sem formulário de envio. O status HTTP 403 é intencional nesse alvo; a proteção permanece ativa.
- A conta do responsável deve conseguir abrir `/admin/market/professionalprofile/` e ver a ação **Aprovar perfis selecionados**.
- A validação de outro cliente/profissional autorizado deve manter o fluxo normal e a auditoria. O formulário mostra o estado do perfil e o caminho para sua revisão, conforme permissões.
- Acesso apenas de visualização não deve aprovar/ocultar perfis nem gerar links de redefinição de senha; as ações agora exigem as respectivas permissões de alteração.
- Preserve publicação opcional, consentimento de WhatsApp, validações existentes, conversas, agenda e reservas. Confira HTTPS, saúde do app e linha de base dos demais sites.

Informe SHA/imagem implantados, ajustes específicos de permissão, resultado das verificações e o link do perfil correto para o proprietário revisar. Se for necessário recuperar a versão anterior, use apenas a imagem imediatamente anterior do app, compatível com o schema atual, sem restaurar banco nem reverter migrações.
