# Cuidados e segurança no Tinir

## Escopo

Página pública `/cuidados/` com linguagem direta para clientes e profissionais. A página funciona sem login, JavaScript ou chat habilitado. Nenhum aceite obrigatório, cadastro, coleta de dados, serviço, dependência ou migração foi acrescentado.

Conteúdo:

- Evitar pagamentos antecipados; combinar tarefas, valor e pagamento após a conclusão; conferir destinatário e crédito no banco; não pagar taxas para liberar clientes.
- Preservar rotina da família, horários, documentos, imagens, chaves, códigos e endereço residencial. Informar o endereço do serviço apenas em conversa privada após conferir a pessoa e combinar a visita.
- Adulto responsável presente na primeira visita e nas primeiras experiências até conhecer o profissional. Confirmar substituições e acompanhantes antes de receber.
- Profissional confirma endereço e responsável, compartilha o atendimento apenas com pessoa de confiança, planeja a volta e recusa condições inseguras. Respeito, proteção e privacidade valem para ambos.
- Interromper contato suspeito, guardar evidências, denunciar uma mensagem e bloquear no chat, rever reservas separadamente e buscar ajuda em situações de risco.
- Limites claros: confirmação no piloto não é checagem de antecedentes; Tinir não recebe pagamentos; suporte não é emergência e não promete resposta imediata.

## Pontos de acesso

Menu **Cuidados**, rodapé **Cuidados e segurança**, seção na página inicial e link na ajuda. Lembretes no perfil profissional, no detalhe do agendamento e antes do pedido de conversa. Links na lista de conversas e junto do campo de envio, inclusive no celular. Links são comuns, sem modal obrigatório nem abertura automática de outra aba.

O estado de `TINIR_CHAT_ENABLED` permanece sob controle da operação. A página e os lembretes não ativam o chat nem alteram validações, permissões, reservas ou pagamentos.

## Referências consultadas em 30/11/2026

O conteúdo foi redigido para o contexto do Tinir; não é reprodução integral das fontes nem certificação de segurança.

- CERT.br/NIC.br — [Fascículos da Cartilha de Segurança para Internet](https://cartilha.cert.br/fasciculos/), especialmente [Golpes: Não se Deixe Enganar](https://cartilha.cert.br/fasciculos/golpes/fasciculo-golpes.pdf) e [Privacidade](https://www.nic.br/media/docs/publicacoes/13/fasciculo-privacidade.pdf).
- NIC.br — [Orientações sobre como agir após golpes](https://www.nic.br/noticia/releases/caiu-em-um-golpe-novo-fasciculo-do-cert-br-da-orientacoes-sobre-como-agir/).
- Banco Central — [Cuidados contra golpes](https://www.bcb.gov.br/golpes). A página foi localizada pela busca; o conteúdo completo depende de JavaScript. Não se faz promessa de estorno ou recuperação de valores.
- PMRO — [Telefone 190 para necessidade imediata](https://www.pm.ro.gov.br/pmro-reforca-telefone-de-contato-para-atendimento/).

## Verificação para publicação

### Executado no ambiente local em 30/11/2026

- `manage.py check`: sem problemas; templates de `market` e `messaging` compilados.
- `/cuidados/`: HTTP 200 sem login, tanto com o chat ligado quanto desligado.
- Smoke checks com fixtures fictícias: início, ajuda, perfil, conversa e detalhe de agendamento para cliente e profissional; links de cuidados presentes nos dois estados da flag.
- `collectstatic` com o armazenamento de produção WhiteNoise: concluído, incluindo `safety.css`.
- Chromium: página em desktop; navegação por âncoras e links pelo perfil/chat; quadros de 320 e 390 px sem transbordamento horizontal. São larguras simuladas no navegador, não aparelhos físicos.
- Nenhum teste ou alteração foi executado na VPS nesta etapa. Publicação, conferência em aparelho físico e feedback da comunidade permanecem etapas distintas.

### Roteiro na VPS

- Abrir `/cuidados/` sem login, preservando o estado atual do chat. A verificação dos dois estados da flag já foi feita localmente.
- Conferir links internos e âncoras, menu, rodapé, início, perfil e agendamento.
- Conferir texto e navegação em 320 px, 390 px e desktop; foco visível e leitura com fonte ampliada.
- Verificar links do chat sem alterar a autenticação ou enviar mensagens a participantes reais.
- Seguir [o prompt de atualização](PROMPT_CODEX_ATUALIZAR_CUIDADOS.md). Registrar somente verificações realmente executadas. Verificação técnica não substitui feedback de participantes da atividade.
