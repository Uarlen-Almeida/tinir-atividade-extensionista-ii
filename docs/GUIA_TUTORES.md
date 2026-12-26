# Tinir | Guia do tutor

[Site do piloto](https://tinir.com.br/) · [Código e instalação](../README.md) · [Apresentação](apresentacao/Tinir_Meet.pdf) · [Roteiro do Google Meet](apresentacao/Roteiro_Meet_Tinir.pdf) · [Verificação técnica](VERIFICACAO.md)

**Uarlen Almeida Lopes** — Atividade Extensionista II, CST em Análise e Desenvolvimento de Sistemas, UNINTER. Público: diaristas e pessoas que buscam serviços de limpeza em Ariquemes–RO.

A proposta é facilitar a divulgação do trabalho e a busca pelo celular. Na atividade comunitária, a pergunta é observável: uma pessoa consegue encontrar alguém que atende o bairro e distinguir uma data livre de uma reserva confirmada? O roteiro prevê registrar também onde cada pessoa precisou de ajuda.

## Visita de três minutos, sem conta

| Ação | O que verificar |
| --- | --- |
| Abra [Encontrar diarista](https://tinir.com.br/diaristas/). Selecione **Faxina residencial**, **Setor 09** e **Buscar**, sem data. | Os perfis devem oferecer o serviço e atender o bairro. **Profissional Teste**, quando disponível, é uma demonstração. |
| Abra **Ver perfil** e depois **Ver disponibilidade** em um perfil com agenda pública. | Confira os períodos de cada dia. **Não informado** não significa livre. A agenda pública não exibe nomes de clientes. |
| Selecione uma data futura com manhã e tarde livres e filtre por **Dia inteiro**. | Os dois períodos precisam estar livres no mesmo dia. Se não houver resultado, use **Limpar filtros**. A disponibilidade muda com o uso. |
| Visite [Encontrar oportunidade](https://tinir.com.br/oportunidades/), [Cuidados](https://tinir.com.br/cuidados/) e [Privacidade](https://tinir.com.br/privacidade/). | A lista de pedidos requer perfil profissional aprovado e publicado. As orientações de cuidado e privacidade são abertas. |

A visita termina aqui. Não é preciso solicitar serviços, enviar mensagens, divulgar o telefone ou ter acesso à administração. O código e os documentos podem ser lidos e baixados sem convite.

## Avaliação completa em ambiente local

**Atalho para demonstrar os dois lados:** o [ensaio da live](../README.md#ensaio-da-live) prepara um banco temporário, duas contas fictícias validadas, chat e horários de exemplo. Confira a faixa **Ensaio local** e use uma janela normal e outra privativa. Para avaliar também o cadastro e a administração, siga a instalação manual abaixo.

Para reproduzir os cenários abaixo, siga o [README](../README.md#executar-localmente) numa instalação isolada. O catálogo inicial inclui bairros e serviços, sem usuários. Antes de iniciar o servidor, defina `TINIR_CHAT_ENABLED=1` no ambiente de teste se quiser avaliar as conversas. Use dados de ensaio, sem acionar o WhatsApp.

1. **Contas.** Crie duas contas pela página de cadastro: **Cliente** e **Diarista**. Use sessões separadas e telefones de teste distintos do administrador local. Mantenha a administração em um terceiro perfil do navegador. Duas abas na mesma sessão compartilham o login.
2. **Perfil.** Como diarista, selecione **Faxina residencial** e **Setor 09**, autorize a publicação do perfil e deixe o WhatsApp desmarcado. Até a aprovação, o perfil fica em análise e fora da busca. No [admin local de perfis](http://127.0.0.1:8000/admin/market/professionalprofile/), revise e use **Aprovar perfis selecionados**. Editar o perfil pela área profissional exige nova revisão.
3. **Participação.** Em [Usuários](http://127.0.0.1:8000/admin/market/user/), use **Validar participante** para cada conta de ensaio sob seu controle. Identifique o procedimento como teste local. Aprovar o perfil não valida a conta. Não valide o administrador. Em produção, a organização precisa confirmar o controle do contato e a participação real.
4. **Agenda.** Em **Minha área → Minha agenda → Informar disponibilidade**, escolha uma data de amanhã até 30 dias à frente, **Dia inteiro** e **Disponível**. Salve e ative **Configurações → Mostrar minha disponibilidade no perfil**. Ao ver seu próprio perfil, a diarista recebe opções de gestão em vez de contato consigo mesma.
5. **Oportunidade.** Em **Minha área → Publicar oportunidade**, o cliente validado informa serviço, bairro, data, período e descrição. Ao salvar, o pedido entra automaticamente na busca. Entre como profissional e filtre em **Encontrar oportunidade**. Verifique a data e o período exatos. Ao encerrar a oportunidade na conta cliente, ela sai da lista. Publicar não reserva a agenda.
6. **Conversa.** Com o chat ligado, o cliente abre o perfil e escolhe **Conversar pelo Tinir**. A primeira mensagem é um convite. Na conta profissional, abra **Conversas**, aceite e responda. Confirme a posição das mensagens e que o número continua oculto na conversa. O WhatsApp é independente. Para testar bloqueio e denúncia, siga [CHAT.md](CHAT.md) após os testes de reserva.
7. **Reserva.** O cliente busca a data e **Dia inteiro**, abre **Ver disponibilidade** e envia o pedido. **Aguardando confirmação** ainda não ocupa a agenda. Em **Minha agenda → Pedidos**, a profissional confirma. Verifique **Reserva confirmada** em **Meus agendamentos** do cliente e os dois períodos ocupados. Se o cliente cancelar, a profissional deve revisar a disponibilidade. Veja [AGENDA.md](AGENDA.md).
8. **Controle e privacidade.** No admin local, verifique que um bairro vinculado não pode ser excluído. Em [Eventos de uso](http://127.0.0.1:8000/admin/market/usageevent/), confira usuário, ação, data e horário de um acesso autenticado. Em **Meus dados**, peça a ocultação do perfil e confira sua saída da busca.

Para executar os testes de concorrência, use o banco PostgreSQL descartável descrito em [Agenda: migração e testes](AGENDA.md#migração-e-testes). A suíte não precisa de credenciais do site.

## Material para avaliação acadêmica

- O [planejamento inicial](apresentacao/prd.html) registra hipóteses e decisões de outubro. O comportamento atual está descrito acima.
- Para apresentar localmente, baixe e extraia o repositório completo e abra [index.html](apresentacao/index.html) no navegador. Use as setas do teclado. O [roteiro](apresentacao/kit.html) contém as falas do apresentador. Os PDFs no topo dispensam instalação.
- O vídeo de desenvolvimento de até cinco minutos, a comprovação de aplicação com a comunidade e os resultados pertencem à entrega acadêmica. Os testes internos e a ilustração do site não comprovam participação externa. Os registros pessoais ficam fora do GitHub.
