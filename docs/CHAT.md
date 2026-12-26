# Conversas privadas do Tinir

Implementação do piloto em 28/11/2026. A publicação deste código no GitHub não atualiza a VPS. Use [o prompt de atualização](PROMPT_CODEX_ATUALIZAR_CHAT.md).

## Sequência de implantação

1. Conferir a agenda existente e preservar dados/consentimentos.
2. Separar **Publicar meu perfil** de **Autorizar contato pelo WhatsApp**. Um perfil aprovado pode ser público sem divulgar telefone; a agenda também.
3. Confirmar manualmente o contato e a participação de clientes e profissionais do grupo piloto.
4. Habilitar as conversas privadas, após configurar moderação, suporte e descarte diário.
5. Testar com duas contas controladas pelo responsável. Coletar feedback real posteriormente.

A migração preserva a exposição anterior: perfis que não autorizavam contato ficam com `publish_profile=False`. Ninguém é validado automaticamente. Aprovar um perfil é diferente de validar a participação.

## Para participantes

- Abra **Conversar pelo Tinir** no perfil, na oportunidade ou no agendamento. As conversas ficam em **Minha área → Suas conversas**, ou no menu **Conversas**.
- Escreva a primeira mensagem. A outra pessoa precisa aceitar o pedido para vocês continuarem. É possível recusar; quem recebeu o convite pode aceitá-lo depois.
- Suas mensagens aparecem à direita, em vermelho; mensagens recebidas ficam à esquerda, em branco. Acontecimentos da agenda ficam no centro.
- Use **Enviar**; Enter permite uma nova linha. O texto tem limite de 2.000 caracteres. Mensagens antigas são carregadas em lotes de 50.
- **Opções → Compartilhar meu número nesta conversa** é opcional e fica disponível após o aceite. É possível parar de mostrar depois; isso não apaga um número já copiado ou enviado no texto.
- A permissão vale para esta conversa. Perfil, oportunidades e consentimento no agendamento são independentes. No agendamento, o cliente também pode retirar a permissão de contato.
- **Opções → Bloquear esta pessoa → Confirmar bloqueio** impede novas mensagens e novos pedidos entre as duas contas. O histórico continua disponível. Reservas existentes não são canceladas.
- Ao lado de mensagens recebidas, **Denunciar** permite encaminhar uma mensagem específica à organização. A análise não é imediata nem substitui atendimento de emergência.
- No celular, a lista e a conversa ocupam telas separadas. O botão de voltar da conversa retorna à lista.

Não é necessário divulgar WhatsApp para conversar. Uma mensagem escrita no chat não confirma uma reserva: use o botão **Confirmar reserva** da agenda.

## Confirmação dos participantes

No `/admin/`, em **Usuários → Validar participante**:

1. A organização confirma, por contato direto em canal conhecido ou presencialmente, a participação e o acesso ao contato informado.
2. Seleciona o procedimento, registra uma justificativa curta e marca a confirmação.
3. Salva. O sistema registra responsável e horário. Não armazene cópias de documentos, senhas ou dados sensíveis na justificativa.

É necessária a permissão `market.validate_participant` e acesso administrativo. Não é permitida autovalidação. Alterar nome, telefone ou tipo de conta suspende a validação; é preciso confirmar novamente. Trocar o telefone pelo cadastro também retira as autorizações de contato no perfil, nas oportunidades, nas reservas e nas conversas daquela pessoa. A revalidação não reativa essas autorizações.

O selo significa **participação no piloto confirmada manualmente**. Não comprova identidade civil, antecedentes ou segurança de uma pessoa. Contas novas não liberadas ainda podem se cadastrar e preparar seu perfil. Com o chat habilitado, novos pedidos pela agenda exigem a validação indicada no fluxo. Publicar oportunidades exige validação do cliente independentemente de o chat estar habilitado.

Não há serviço de SMS, disparo automático de WhatsApp, coleta de CPF ou reconhecimento facial. A validação manual evita contratar outro serviço durante o piloto; depende do procedimento real da organização.

## Moderação

A permissão específica `messaging.review_report`, em uma conta administrativa, dá acesso a **Denúncias de conversas**. O painel mostra somente a mensagem selecionada, o motivo e a descrição enviada. Abrir e tratar a denúncia gera auditoria. Para concluir, registre a providência e marque **Concluir análise**.

As tabelas de conversas/mensagens não são cadastradas no Django Admin. Uma conta administrativa não ganha acesso às conversas particulares pelas rotas do aplicativo. A administração técnica do servidor/banco e dos backups pode acessar dados: o produto **não oferece criptografia de ponta a ponta**. Restrinja esses acessos e use HTTPS em produção.

A organização deve informar o canal de suporte aos participantes, acompanhar denúncias e pedidos em **Meus dados**, e definir responsáveis. Não há notificação externa nem atendimento automático. A remoção de uma conta com histórico protegido exige tratamento do pedido de privacidade; o vínculo não deve ser apagado de forma cega.

## Guarda e descarte

Padrão: **90 dias** após a última mensagem/acontecimento ou a data do serviço vinculado, prevalecendo a mais distante. Leitura, polling e marcação como lida não renovam esse prazo. A resolução de denúncia estende a guarda por pelo menos mais 90 dias. Denúncias pendentes impedem descarte até a análise; acompanhe-as para não manter conteúdo indefinidamente.

`TINIR_CHAT_RETENTION_DAYS` aceita 1–365 dias. Alterações valem para os novos cálculos de prazo; não encurtam retroativamente registros existentes. O prazo real deve estar alinhado à página de privacidade. A regra é uma decisão do piloto, não uma afirmação de prazo legal obrigatório.

```bash
# Apenas informa a quantidade; não apaga.
python manage.py purge_chat
# Execução diária, somente no app/banco do Tinir.
python manage.py purge_chat --execute --limit 100
```

Cada lote revalida o prazo sob bloqueio transacional e preserva denúncias pendentes. Remove mensagens, conversa e denúncias concluídas vinculadas, preservando contas e reservas. Conteúdo expirado sem denúncia pendente já fica inacessível pela interface mesmo antes do lote. O comando não faz limpeza dos backups nem de logs operacionais.

A operação deve documentar um ciclo de backups com descarte e acesso restrito, e tratar pedidos/exceções de guarda. Após restaurar backup, reaplicar exclusões/revogações ocorridas depois dele e executar a rotina de retenção antes de reabrir o acesso. Registros de acesso e auditoria são distintos do conteúdo das conversas; precisam de política operacional própria. Não guardar dumps ou dados reais no repositório público.

## Tecnologia e limites do piloto

- Mesmo Django/PostgreSQL/Gunicorn; sem serviço adicional, WebSocket, Redis ou Celery.
- Polling a cada 12 segundos enquanto a aba estiver visível e online; recuo até 60 segundos após falhas. Não há notificações fora do site, indicador “online”, áudio ou anexos.
- Uma conversa por dupla cliente/profissional. Profissionais podem iniciar pelo pedido publicado ou por agendamento; não existe busca indiscriminada por clientes.
- Limites: 5 novas conversas em 24 horas, 20 mensagens por minuto e 200 por hora por remetente; 5 denúncias por dia. As mensagens ainda exigem confirmação do convite. São barreiras de abuso do piloto, não proteção completa contra ataques distribuídos.
- Escritas POST/CSRF, autorização de participantes no servidor, respostas sem cache, texto escapado e sem HTML/link executável vindo de mensagens.
- Número só é retornado pela API com a permissão da pessoa e contato compatível. Bloqueio esconde contatos pela sessão bloqueada, mas não oculta um telefone que o titular deixou público para visitantes.
- Chave idempotente evita duplicação do mesmo envio. Se a conexão falhar, o texto permanece na página; não há salvamento de rascunho entre recargas.
- Ordenação transacional por conversa e bloqueio ordenado das contas. Os acontecimentos de agenda entram na mesma transação da reserva, sem efetuar confirmações por texto.
- `TINIR_CHAT_ENABLED=0` pausa envios e novas conversas. Histórico, denúncia, retirada do contato e bloqueio continuam disponíveis em `/conversas/`. A rotina de descarte deve continuar ativa.

## Teste manual com duas contas

Em ambiente de avaliação, use apenas contas fictícias. Na VPS, use as contas autorizadas e números controlados pelo responsável; não invente telefones públicos.

1. Valide as duas contas, aprove o perfil profissional e deixe **publicar perfil** ligado e **publicar telefone** desligado.
2. Entre como cliente, inicie a conversa pelo perfil e envie a primeira mensagem. Confirme que só pode continuar após o aceite.
3. Em outra sessão, entre como profissional e aceite. Envie mensagens dos dois lados e confira alinhamento, horários e persistência após atualizar.
4. Confira que nenhum telefone aparece sem autorização. Compartilhe, retire e verifique a atualização na outra sessão.
5. Solicite manhã/tarde ou dia inteiro. Confira os eventos na conversa e confirme somente pela agenda.
6. Bloqueie e tente enviar dos dois lados. Confirme que a reserva permanece. Desbloqueie para continuar.
7. Denuncie uma mensagem fictícia. Confira a análise e a auditoria, sem acesso ao restante da conversa pelo painel.
8. Teste celular, fonte ampliada, internet interrompida e retorno à lista. Faça a validação em aparelhos reais antes de abrir o piloto.
