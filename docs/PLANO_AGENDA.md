# Plano de evolução — Agenda online do Tinir

**Data:** 28/11/2026  
**Estado atual:** implementação técnica concluída em 28/11/2026; este documento preserva o plano original. Consulte [uso e operação](AGENDA.md) e [verificação técnica](VERIFICACAO_AGENDA.md). Deploy na VPS e piloto com participantes continuam pendentes.
**Base analisada:** commit `546467998ed67a2be37fdaccb02125332804646a`.  
**Objetivo:** ajudar o profissional a organizar seus compromissos e permitir que clientes consultem e solicitem períodos disponíveis, mantendo a conversa direta pelo WhatsApp.

## 1. Decisão principal

Adotar uma agenda semanal com **dois períodos por dia**:

- **Período da manhã**.
- **Período da tarde**.
- **Dia inteiro — manhã e tarde** é um atalho para selecionar os dois períodos da mesma data.

O cliente faz uma **solicitação**. A reserva fica **confirmada somente quando o profissional aceitar**. Horário de chegada, duração, valor, endereço e detalhes do serviço continuam sendo combinados diretamente. Selecionar o dia inteiro não define preço nem quantidade de horas.

O profissional pode usar a agenda apenas para organização pessoal e escolher quando torná-la pública. Uma reserva feita por telefone ou WhatsApp também pode ser registrada por ele.

## 2. Experiência do profissional

### Primeiro uso

1. Entrar na conta existente e tocar em **Minha agenda**.
2. Ver os próximos sete dias em cartões, com manhã e tarde.
3. Tocar em um período e escolher **Estou disponível** ou **Não posso atender**.
4. Revisar a semana e, se desejar, ativar **Mostrar minha disponibilidade no perfil**.

Todos os períodos começam como **Não informado**. O sistema nunca presume que uma pessoa está livre. A publicação começa desativada.

### Rotina diária

A tela apresenta três acessos escritos: **Minha semana**, **Pedidos** e **Configurações**.

- Em **Minha semana**, consultar compromissos, disponibilizar períodos e registrar serviços combinados fora do site.
- Em **Pedidos**, ver data, período, serviço, bairro e cliente; usar **Conversar no WhatsApp**, **Confirmar reserva** ou **Não posso atender**.
- Em **Configurações**, ativar/desativar a publicação e acessar uma explicação curta.
- Um aviso como **Você tem 2 pedidos aguardando resposta** aparece na área do profissional.
- Reservas confirmadas mostram um resumo privado. Um compromisso manual pode ter apenas um apelido ou referência opcional; ninguém precisa cadastrar o cliente para bloquear sua própria agenda.
- Para folga, consulta médica ou compromisso pessoal, basta marcar **Não posso atender**, sem informar motivo.

### Ações para poupar trabalho

- **Manhã e tarde** permite marcar os dois períodos de um dia.
- **Repetir disponibilidade na próxima semana** oferece uma prévia e pede confirmação.
- A cópia leva somente marcações explícitas de disponibilidade/bloqueio para períodos ainda não preenchidos da semana seguinte.
- Não copia reservas, nomes ou observações; não sobrescreve compromissos nem marcações já existentes.
- Não cria uma repetição permanente. Compromissos recorrentes poderão ser avaliados depois do piloto.

## 3. Experiência do cliente

1. Abrir o perfil e tocar em **Ver disponibilidade**, sem precisar entrar.
2. Escolher uma data e tocar em manhã, tarde ou nos dois períodos disponíveis.
3. Ver um resumo claro: **Terça-feira, 1º de dezembro — manhã e tarde**.
4. Tocar em **Solicitar reserva**. Caso ainda não tenha entrado, usar o cadastro/login atual, preservando a seleção.
5. Informar somente serviço e bairro. Os dados da conta são reaproveitados.
6. Autorizar o compartilhamento do contato com aquele profissional e confirmar o envio.
7. Ver **Pedido enviado. Aguarde a confirmação do profissional** e o botão **Conversar no WhatsApp**.
8. Acompanhar o estado em **Meus agendamentos**, na área do cliente.

Uma solicitação exige cadastro para permitir identificação, acompanhamento e cancelamento. Consultar a agenda e conversar diretamente pelo WhatsApp continuam acessíveis sem cadastro, conforme o fluxo atual.

O link do WhatsApp abre uma mensagem preenchida com profissional, data e períodos, por exemplo:

> Olá! Encontrei seu perfil no Tinir e solicitei uma diária para 01/12, nos períodos da manhã e da tarde. Podemos combinar o serviço?

O usuário revisa e envia a mensagem. Abrir o WhatsApp não prova envio, recebimento ou confirmação. O pedido já deve estar salvo no Tinir antes de oferecer esse botão.

Não haverá envio automático de mensagens nesta primeira versão. Avisos e estados ficam disponíveis dentro do site; ambas as partes podem complementar a conversa pelo WhatsApp.

## 4. Visualização pública e privada

Exemplo ilustrativo de uma semana, sem representar a agenda de uma pessoa real:

| Data | Período da manhã | Período da tarde | Opção para o cliente |
| --- | --- | --- | --- |
| Segunda, 30/11 | Disponível | Indisponível | Solicitar manhã |
| Terça, 01/12 | Disponível | Disponível | Solicitar manhã, tarde ou dia inteiro |
| Quarta, 02/12 | Não informado | Não informado | Consultar pelo WhatsApp |

| Situação interna | O público vê | O profissional vê |
| --- | --- | --- |
| Disponibilidade cadastrada | Disponível | Disponível |
| Compromisso confirmado | Indisponível | Reservado + detalhes privados |
| Bloqueio pessoal | Indisponível | Não posso atender |
| Nenhuma informação | Não informado | Informar disponibilidade |
| Pedido ainda não confirmado | Mantém a disponibilidade atual | Pedido aguardando resposta |

**Pedido pendente não bloqueia o período.** Isso evita que solicitações abandonadas ocupem a agenda. A tela explica: **A solicitação não garante a vaga. Aguarde a confirmação.** Pode haver mais de um interessado; apenas uma reserva poderá ser confirmada para cada período.

A página pública nunca mostra nomes de clientes, telefones de clientes, endereços, observações, motivos de bloqueio ou detalhes de compromissos. Cada cliente vê apenas os próprios pedidos.

## 5. Regras de funcionamento

### Disponibilidade e publicação

- A agenda pública exige publicação ativada e um perfil que continue atendendo às regras atuais de visibilidade: aprovado, contato autorizado e conta ativa.
- A agenda privada funciona mesmo quando o profissional opta por não publicar sua disponibilidade.
- Ocultar a agenda interrompe novas consultas públicas e novos pedidos por ela. Não apaga compromissos nem altera silenciosamente reservas existentes.
- Perfil oculto/inativo não pode receber novos pedidos. Na confirmação de pedidos online, as condições de acesso devem ser revalidadas.
- Ausência de dados significa **Não informado**, nunca **Disponível**.
- Usar a data local de **America/Porto_Velho**, inclusive nos limites do dia.
- Exibir uma semana por vez e permitir navegar pelos próximos 30 dias. Esse limite é uma proposta inicial, a validar no piloto.
- Para serviços no próprio dia, oferecer **Consultar pelo WhatsApp**; o profissional pode registrar manualmente o compromisso de hoje. A solicitação online inicial cobre de amanhã até 30 dias à frente.
- Datas anteriores a hoje não aceitam novas reservas.
- Mostrar **Disponibilidade revisada em...**, atualizada somente quando o profissional revisar a agenda. Oferecer **Minha agenda continua atualizada**; não atualizar essa data apenas porque alguém consultou o perfil.

### Solicitação e confirmação

- Uma solicitação envolve um profissional, uma data e um ou dois períodos.
- O sistema revalida os períodos no envio e novamente na confirmação. Uma tela antiga não garante disponibilidade.
- **Dia inteiro** só pode ser solicitado e confirmado quando manhã e tarde estiverem disponíveis.
- Confirmar os dois períodos é uma operação única: ou ambos são reservados, ou nenhum.
- Se a disponibilidade mudar, mostrar **Esse período não está mais disponível. Escolha outra opção ou converse pelo WhatsApp**.
- Não transformar automaticamente um pedido de dia inteiro em meio período.
- Ao confirmar um pedido, os demais pedidos pendentes que coincidirem com qualquer período ocupado são encerrados como **Período indisponível**. Pedidos de dia inteiro não ficam parcialmente confirmados.
- Cliques repetidos não criam pedidos ou reservas duplicados. Impedir pedidos ativos sobrepostos do mesmo cliente para o mesmo profissional.
- Solicitações sem resposta expiram após 24 horas, ou quando a data do serviço já tiver passado, o que ocorrer primeiro. Exibir claramente **Pedido expirado — fale com o profissional ou solicite novamente**.
- Uma solicitação expirada nunca poderá ser confirmada usando um link antigo.
- O profissional pode registrar diretamente um serviço combinado pelo WhatsApp. O registro ocupa os períodos escolhidos e deve respeitar conflitos existentes. Se corresponder a um pedido já recebido, confirmar o pedido existente em vez de duplicá-lo.
- Não aceitar sobreposição em reservas manuais. Uma marcação pessoal ou não informada pode ser substituída por um serviço manual após confirmação explícita do profissional.

### Cancelamento e remarcação

- Cliente cancela somente o próprio pedido/reserva; profissional gerencia apenas a própria agenda.
- Cancelar pedido pendente não altera disponibilidade.
- Cancelar reserva confirmada mantém os períodos indisponíveis até revisão do profissional.
- O profissional recebe o aviso e pode tocar em **Disponibilizar novamente**. Se ele próprio cancelar, oferecer explicitamente a opção de liberar os períodos.
- No dia inteiro, o cancelamento abrange os dois períodos. Para alterar somente um deles, combinar e cancelar/refazer o registro nesta primeira versão.
- Remarcação segue **cancelar e solicitar novamente**, com histórico. Não mover uma reserva sem a outra parte saber.
- Um cancelamento no site deve aparecer para ambas as partes; oferecer o botão de WhatsApp para avisar diretamente. Não afirmar que o aviso externo foi entregue.

## 6. Telas e textos

| Tela | Conteúdo principal | Ação principal |
| --- | --- | --- |
| Perfil público | Agenda opcional, disponibilidade e revisão | Ver disponibilidade |
| Agenda pública | Sete dias, dois períodos por dia | Solicitar reserva |
| Revisão do pedido | Profissional, data, períodos, serviço e bairro | Enviar pedido |
| Minha agenda | Disponibilidade e compromissos privados | Informar disponibilidade |
| Pedidos do profissional | Pendências e detalhes do pedido escolhido | Confirmar reserva |
| Meus agendamentos | Pedidos, confirmações e cancelamentos próprios | Ver agendamento |

Diretrizes para pouca familiaridade tecnológica:

- Priorizar celular e uma coluna de cartões; evitar uma grade mensal pequena.
- Usar botões grandes, com meta de 48 px de altura, espaçamento e texto visível.
- Sempre escrever **Período da manhã** e **Período da tarde**; ícones de sol podem complementar.
- Estado identificado por texto e ícone, além da cor.
- Mostrar dia da semana e data; destacar **Hoje** e **Amanhã** quando aplicável.
- Permitir teclado, foco visível, leitor de tela e ampliação de texto.
- Oferecer ações explícitas; evitar depender de arrastar, gesto oculto ou toque que alterne vários estados sem explicar.
- Confirmar alterações importantes com resumo e mensagem de sucesso.
- Se ocorrer falha de conexão, preservar os dados e informar que o pedido ainda não foi enviado. Só mostrar sucesso após resposta do servidor.
- Validar com pessoas reais a distinção entre **Pedido enviado** e **Reserva confirmada**.
- Horário exato, valor e endereço são combinados pelo WhatsApp, sem exigir formulários extensos.

## 7. Integração com o código existente

A análise encontrou `ProfessionalProfile.availability` como texto livre, contato público via `professional_contact`, contas de cliente/profissional e telas distintas na área pessoal. Ainda não há modelos de agenda.

Reutilizar **Django, templates, CSS e PostgreSQL** do projeto, com JavaScript apenas onde melhorar a interação. Não há necessidade prevista de um novo serviço ou contêiner para esta versão.

### Estrutura sugerida

| Elemento | Responsabilidade |
| --- | --- |
| Campos de agenda em `ProfessionalProfile` | Publicação desativada por padrão e data da revisão manual |
| `AvailabilitySlot` | Profissional, data, período, marcação disponível/bloqueado e vínculo opcional com reserva confirmada |
| `Booking` | Pedido ou compromisso manual: profissional, cliente opcional, data, períodos, origem, serviço/bairro quando aplicável, estado, vencimento e datas de alteração |
| Referência privada opcional em `Booking` | Apelido ou anotação curta para organização; não aparece na resposta pública |
| `market/services/agenda.py` | Regras únicas para solicitar, confirmar, cancelar, disponibilizar e registrar manualmente |

Uma linha de disponibilidade é única por **profissional + data + período**. Sem linha, o período é não informado. O vínculo de reserva ocupa o período; a marcação de disponibilidade só tem efeito quando não há reserva. O registro do pedido mantém data e períodos originais para histórico, inclusive após cancelamento.

Proteger mudanças com transação e bloqueio no PostgreSQL. Como alternativa simples para o volume do piloto, bloquear primeiro a linha existente do profissional em **todas** as operações de alteração da agenda; isso também serializa a criação de períodos ainda ausentes. Confirmar os períodos, atualizar pedidos conflitantes e salvar o estado da reserva dentro da mesma transação. Usar restrição de unicidade no banco e tratar conflitos com mensagens compreensíveis.

A expiração deve ser validada por horário/data em toda consulta e ação pertinente, mesmo sem tarefa em segundo plano. Exibir o estado efetivo vencido sem depender de um processo agendado. Mudanças de estado persistidas devem ocorrer em operações de escrita, não por efeitos colaterais de páginas GET.

### Pontos de alteração previstos

- Novos modelos, migração, formulários, serviços, rotas e templates de agenda.
- Link **Minha agenda** no painel profissional e **Meus agendamentos** no painel do cliente.
- Agenda opcional em `templates/market/profile_detail.html`.
- Fluxo de edição de agenda separado de `profile_edit`: hoje essa função envia todo perfil alterado para nova análise. Uma mudança de disponibilidade não deve esconder o perfil nem exigir nova moderação.
- Preservar o texto atual de disponibilidade como observação geral, claramente separado dos períodos por data. Não converter automaticamente frases antigas em dias livres.
- Atualizar a frase atual **O Tinir não confirma agendamentos** para **A reserva é confirmada pelo profissional. Combine horário, valor e detalhes pelo WhatsApp**, quando a funcionalidade for implementada.
- Revisar ajuda, privacidade, guia de teste dos tutores e documentação operacional.
- Preservar as oportunidades já existentes como recurso separado.
- Reutilizar o registro de eventos para ações relevantes de usuários autenticados, sem publicar dados pessoais ou detalhes privados nos logs públicos.
- Rotas de escrita exigem autenticação, propriedade do registro, POST e CSRF. Links e IDs não concedem autorização.
- Respostas públicas devem selecionar apenas data, período e estado, sem serializar o objeto completo de reserva.
- Aplicar limite de pedidos pendentes por conta e proteção contra repetição, com mensagem clara. Valor inicial sugerido: cinco pendências válidas por cliente.
- Administração técnica não deve fornecer uma edição genérica que contorne as regras de conflito.

## 8. Critérios de aceite

1. Um profissional consegue publicar só a manhã e deixar a tarde indisponível.
2. O cliente consulta a agenda pública sem cadastro; seu pedido é associado à conta após login.
3. É possível solicitar e confirmar manhã, tarde ou ambos.
4. Um pedido não muda sozinho para reserva confirmada.
5. Duas confirmações simultâneas nunca ocupam o mesmo período.
6. Dia inteiro nunca é confirmado parcialmente.
7. Reserva feita pelo WhatsApp pode ser registrada pelo profissional.
8. Consultas públicas e URLs manipuladas não revelam detalhes privados ou agendas desativadas.
9. Editar a agenda não coloca o perfil novamente em análise.
10. Cancelar, expirar ou clicar duas vezes produz um estado coerente para as partes.
11. Copiar uma semana não duplica compromissos nem sobrescreve dados existentes.
12. O fuso local, a janela de 30 dias e o limite para pedidos no próprio dia funcionam nos limites de data.
13. Ocultar a publicação mantém os compromissos privados e o acompanhamento das reservas existentes pelos envolvidos.
14. O usuário consegue concluir as tarefas em celular, com texto ampliado e sem depender das cores.
15. Falhas de conexão não exibem uma confirmação inexistente nem geram duplicação na tentativa seguinte.

Testar concorrência em PostgreSQL com conexões simultâneas e testes transacionais apropriados. SQLite local não valida os mesmos bloqueios de linha. Executar também os testes existentes para evitar regressões em perfis, contatos, oportunidades e permissões.

## 9. Plano de execução

Estimativa inicial de **14 dias de trabalho**, sujeita ao diagnóstico e à disponibilidade dos participantes. Não representa prazo contratado nem atividade já realizada.

| Etapa | Tarefa | Dias | Entregável / evidência planejada |
| --- | --- | ---: | --- |
| 1 | Conversar com profissionais e clientes locais sobre organização, períodos e confirmação; registrar o benefício social esperado | 1 | Requisitos revisados e registro autorizado do diagnóstico |
| 2 | Montar protótipo simples e validar textos, botões e distinção entre pedido/reserva | 1 | Protótipo e anotações do teste |
| 3 | Implementar estrutura de dados, migração e regras de conflito | 2 | Código versionado e testes de integridade |
| 4 | Implementar agenda privada, publicação e registros manuais | 2 | Fluxos demonstráveis do profissional |
| 5 | Implementar consulta, solicitação, acompanhamento e links de WhatsApp | 2 | Fluxos demonstráveis do cliente |
| 6 | Testar permissões, concorrência, cancelamentos, celular e acessibilidade | 2 | Registro técnico de testes |
| 7 | Aplicar um piloto com pessoas da comunidade local e coletar retorno | 2 | Feedback real e registros autorizados |
| 8 | Corrigir dificuldades observadas no piloto | 1 | Ajustes vinculados aos problemas encontrados |
| 9 | Atualizar documentação, demonstração e preparar a implantação | 1 | Guia dos tutores, instruções e materiais atualizados |

Benefício esperado: facilitar a organização do trabalho e a consulta a profissionais locais, com atenção à inclusão digital. Relacionar a evolução ao objetivo social e aos ODS já definidos no projeto, verificando a coerência no diagnóstico.

Amostra proposta para o teste de usabilidade: três profissionais e três clientes, sem afirmar recrutamento ou participação já realizados. Tarefas: informar meio período, registrar serviço manual, pedir dia inteiro, distinguir pedido de confirmação e cancelar. Meta inicial: pelo menos cinco das seis pessoas concluírem suas tarefas após uma explicação curta, sem condução passo a passo. Se a compreensão de confirmação falhar, revisar o fluxo antes de ampliar o uso.

Fotos, depoimentos, nomes e registros de acesso permanecem para coleta real posterior, com compartilhamento adequado aos avaliadores. Exemplos e testes fictícios não comprovam aplicação na comunidade.

## 10. Implantação futura

Adicionar uma migração de banco com campos opcionais/padrões compatíveis com os perfis existentes. Fazer backup, validar em ambiente de teste e preparar retorno à versão anterior sem apagar dados da agenda. A publicação deve continuar desativada para todos até adesão individual.

A evolução utiliza os contêineres previstos para o Tinir e o proxy/certificado do aaPanel já descritos no repositório. A elaboração original deste plano não executou implantação. A implementação posterior e sua migração estão descritas em `AGENDA.md`; a execução na VPS é uma etapa separada.

## Referências técnicas consultadas

- [Código base do Tinir](https://github.com/Uarlen-Almeida/tinir-atividade-extensionista-ii/tree/546467998ed67a2be37fdaccb02125332804646a).
- [Django 5.2 — transações](https://docs.djangoproject.com/en/5.2/topics/db/transactions/).
- [Django 5.2 — select_for_update e testes transacionais](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#select-for-update).

Os fluxos, limites e estimativas deste documento são propostas de produto. Devem ser validados no piloto.
