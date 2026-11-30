# Validação de participante e aprovação do perfil

## Problema observado

A captura do responsável mostrava o formulário de validação para sua conta administrativa. O formulário era exibido no GET; no POST, o serviço barrava a autovalidação com 403. A interface não explicava o bloqueio. A causa foi identificada no código e reproduzida em testes; não houve acesso aos logs da VPS nesta etapa.

Separadamente, a edição do perfil pelo profissional muda sua publicação para **Em análise**, conforme a regra existente. Essa revisão ocorre em **Perfis profissionais**, e não em **Validar participante**. A captura também não mostrava Perfis profissionais no menu, o que sugere uma permissão ausente; a configuração efetiva da conta deve ser conferida na VPS.

## Correção

- Contas administrativas mostram **Não se aplica** na participação e não oferecem links de validar/revogar.
- URLs antigas ou tentativas de autovalidação mostram uma explicação dentro do painel, sem formulário. O status 403 e a proteção no serviço são preservados.
- A lista de usuários diferencia as duas revisões e permite filtrar por papel. O formulário do participante mostra o estado do perfil e um link para ele quando o operador tem acesso.
- Quem não pode consultar perfis recebe uma orientação sobre a permissão necessária. Quem só pode consultar é avisado de que a aprovação exige alteração.
- Ações de aprovar/ocultar perfis exigem `change_professionalprofile`. A ação de gerar link de redefinição de senha exige `change_user`. Isso impede que um acesso apenas de consulta execute essas ações.
- A mensagem ao salvar o perfil esclarece a nova análise. A regra de revisão e os consentimentos permanecem iguais.

Não há migrações, novos serviços ou concessão automática de permissões no código. O [prompt da VPS](PROMPT_CODEX_CORRIGIR_VALIDACAO.md) orienta a conferir e completar somente as permissões de perfis da conta administrativa do proprietário.

## Testes

`market.test_admin_validation` cobre oito cenários: conta administrativa; autovalidação; falta de permissão; validação independente da aprovação; ausência de acesso a perfis; proteção das ações para quem apenas consulta perfis; proteção de links de senha; edição seguida de aprovação com preservação de validação e consentimentos.

O teste existente `messaging.tests.ChatTests.test_manual_validation_permission_audit_and_identity_changes` verifica o fluxo normal, auditoria e invalidação após mudança de identificação. Verificação local é técnica e não representa aplicação à comunidade nem teste na produção.
