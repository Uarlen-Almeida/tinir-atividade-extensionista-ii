# Agenda online — uso e operação

A agenda está disponível em perfis que autorizam sua publicação. O [registro da implantação inicial](PROMPT_CODEX_ATUALIZAR_AGENDA.md) é material de operação.

## Para o profissional

1. Entre na conta e abra **Minha área → Minha agenda**. Se ainda não houver perfil, complete-o primeiro.
2. Toque em **Informar disponibilidade** e escolha manhã, tarde ou dia inteiro. Marque **Disponível** ou **Não posso atender** e salve.
3. Para serviços combinados pelo WhatsApp/telefone, use **Registrar serviço combinado**. A referência é opcional e privada. Se já recebeu um pedido no Tinir, confirme esse pedido em vez de criar outro.
4. Em **Pedidos**, confira a data, período, serviço e bairro; converse pelo Tinir ou pelo WhatsApp e use **Confirmar reserva** ou **Não posso atender**.
5. Para deixar a agenda pública, abra **Configurações** e marque **Mostrar minha disponibilidade no perfil**. Seu perfil precisa estar aprovado, ativo e com publicação autorizada, independentemente do WhatsApp.
6. Use **Repetir disponibilidade na próxima semana** para revisar e copiar somente marcações sem reserva para períodos ainda não preenchidos. Não há repetição automática permanente.
7. Em cancelamentos, revise os períodos e disponibilize novamente quando puder atender. Ao cancelar uma reserva própria, você também pode marcar a opção explícita de liberar os períodos.

A agenda começa privada e todos os períodos começam sem informação. Editar a agenda não reenvia o perfil para análise. Você pode mantê-la privada para uso pessoal.

## Para o cliente

1. Em **Encontrar diarista**, filtre por serviço e bairro. Com data ou período, **Ver disponibilidade** leva diretamente à agenda pública filtrada. Sem esses filtros, abra **Ver perfil** e depois **Ver disponibilidade**, se a agenda for pública.
2. Escolha manhã, tarde ou dia inteiro. Para dia inteiro, os dois períodos precisam estar disponíveis.
3. Entre ou crie sua conta; a data e os períodos escolhidos são preservados. Informe serviço e bairro, escolha se deseja compartilhar telefone e envie.
4. Acompanhe em **Minha área → Meus agendamentos**. **Pedido enviado não é reserva confirmada.**
5. Se quiser, use **Conversar pelo Tinir** quando habilitado ou **Conversar no WhatsApp** se o contato estiver disponível. O Tinir não envia mensagens automaticamente nem garante que foram lidas.
6. Quando o profissional aceitar, o estado muda para **Reserva confirmada**. Combine horário exato, valor, endereço e detalhes diretamente.

Consultar a disponibilidade e usar o contato público não exige cadastro. Pedir, acompanhar ou cancelar uma reserva exige uma conta de cliente.

## Regras

| Assunto | Regra implementada |
| --- | --- |
| Períodos | Manhã, tarde; dia inteiro ocupa ambos, atomicamente |
| Janela online | De amanhã até 30 dias à frente, no fuso America/Porto_Velho |
| Serviço hoje | Cliente conversa pelo Tinir ou WhatsApp; profissional pode registrar manualmente |
| Pedido pendente | Não bloqueia o período; confirmação exclusiva pelo profissional |
| Expiração | 24 horas ou data passada; estado calculado sem cron |
| Limite | Cinco pedidos pendentes válidos por cliente |
| Duplicatas | Chave de envio e validação de sobreposição evitam repetição |
| Conflitos | Confirmar um período encerra pedidos pendentes conflitantes; nunca confirma metade de um dia inteiro |
| Cancelamento pelo cliente | Mantém os períodos bloqueados até revisão do profissional |
| Remarcação | Cancelar e solicitar/registrar novamente; sem alteração silenciosa |
| Sem informação | Aparece como Não informado, nunca como disponível |
| Privacidade | Público vê datas/períodos/estado/revisão; cada cliente vê só seus pedidos; notas privadas só para o profissional e suporte administrativo autorizado |
| Agenda oculta | Não aceita novos pedidos públicos; compromissos e histórico continuam acessíveis aos envolvidos |

## Implementação

- Django/templates/CSS; sem serviço adicional, API de WhatsApp, Redis ou Celery.
- `Booking`: pedido ou serviço manual, data, período, estado, consentimento e vencimento.
- `AvailabilitySlot`: registro único por profissional/data/período e vínculo com reserva confirmada.
- `market/services/agenda.py`: ponto único para alterações. As transações bloqueiam a linha do profissional; criação de pedidos também bloqueia o cliente para o limite global. A ordem dos bloqueios é estável.
- `market/agenda_views.py`: páginas públicas e privadas; autorização por proprietário e respostas sem cache.
- Escritas usam POST/CSRF. IDs e links não concedem acesso. Os modelos de agenda são somente leitura no admin.
- A política de Referer usa `same-origin`, compatível com formulários e CSRF; sites externos não recebem o Referer. A proteção CSRF permanece ativa.
- Texto antigo de disponibilidade preservado como observação geral, sem conversão automática para dias livres.

## Migração e testes

A migração `0002_professionalprofile_agenda_public_and_more` é aditiva e define `agenda_public=False` nos perfis existentes. Faça backup antes de aplicá-la. Reverter essa migração apaga dados da agenda; rollback de código deve preservar o schema sempre que compatível.

Teste local rápido:

```bash
DJANGO_DEBUG=1 python manage.py test
```

Com SQLite, os cenários de concorrência são ignorados. Use PostgreSQL para a verificação completa. Há um Compose separado para banco descartável e testes:

```bash
docker compose -f compose.test.yaml -p tinir_agenda_tests up --build --abort-on-container-exit --exit-code-from tests
docker compose -f compose.test.yaml -p tinir_agenda_tests down
```

Registre a saída do primeiro comando antes da limpeza. O banco de testes não publica portas, não usa volumes de produção e tem credenciais fictícias próprias. Não execute a suíte conectada ao banco real do piloto.

## Pendências fora da implementação

- Antes de uma demonstração, conferir os horários disponíveis e o acesso das contas de ensaio no ambiente escolhido.
- Validar linguagem, leitura ampliada e facilidade de uso com profissionais/clientes reais.
- Completar canal de suporte e política de guarda do piloto antes da abertura a participantes.
- Coletar feedback e demais evidências acadêmicas reais posteriormente.

## Integração com o chat

Com `TINIR_CHAT_ENABLED=1`, novos pedidos exigem confirmação dos participantes. O telefone continua opcional e revogável no agendamento. Eventos de pedido/confirmação/cancelamento aparecem na conversa quando aplicável; enviar texto não altera a reserva. Consulte [CHAT.md](CHAT.md).
