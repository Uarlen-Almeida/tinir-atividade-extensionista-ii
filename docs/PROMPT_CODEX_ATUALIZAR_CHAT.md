# Prompt para o Codex — atualização do chat do Tinir

Copie o texto abaixo para o Codex que tem acesso à VPS. O código deve ser obtido do repositório público; não envie senhas pelo prompt. Este arquivo descreve uma atualização de aplicação existente, não uma reinstalação.

---

Atualize o projeto Tinir com o chat privado do piloto, seguindo a sequência abaixo e preservando os demais sistemas da VPS.

## Contexto e objetivo

- Repositório: https://github.com/Uarlen-Almeida/tinir-atividade-extensionista-ii, branch main. Confirme o SHA e a presença de `docs/CHAT.md`, `messaging/` e das migrações antes de começar.
- Domínio: https://tinir.com.br. VPS: 46.202.150.126, Ubuntu 24.04, aaPanel e Apache com certificados já configurados.
- Tinir usa Django, PostgreSQL, Docker Compose e publicação da aplicação somente em 127.0.0.1. Confira a instalação efetiva; o diretório usado anteriormente foi `/opt/tinir`.
- Há outros sites/sistemas em produção. Durante uma atualização anterior todos os sites, SSH e painel ficaram indisponíveis. A causa não foi confirmada. O usuário recuperou o painel com `bt restart`; isso não autoriza repetir reinicializações globais.
- Entrega: aplicação atualizada, chat preparado e testado com contas autorizadas, relatório factual e procedimento de recuperação. Não envie mensagens reais a terceiros.

Leia `docs/CHAT.md`, `docs/VERIFICACAO_CHAT.md`, `compose.yaml`, `Dockerfile` e as instruções da instalação existente. Inspecione diferenças locais; não sobrescreva personalizações.

## 1. Diagnóstico e registro antes de mudar

Identifique projeto Compose efetivo, arquivos de override, contêiner app e banco, imagem/digest, rede, porta local, volume do PostgreSQL, diretório de código, `.env`, vhost do Tinir e configuração de TLS. Não imprima segredos, senhas, dumps nem conteúdo das conversas.

Confira memória, carga, disco/inodes e processos de build/migração. Compare HTTP/HTTPS do Tinir e dos demais vhosts já existentes, sem expor informações de sistemas. Confira `bt status` e estado do Apache sem reiniciar serviços. Registre a linha de base. Se houver indisponibilidade ou recursos insuficientes, interrompa a implantação, informe o achado e preserve os serviços que estão ativos.

Não instale/atualize pacotes do sistema, kernel, Docker, aaPanel, Apache, PHP, MySQL ou certificados para esta mudança. Não altere DNS, firewall, SSH, redes compartilhadas ou outros vhosts. Não use `docker system prune`, `docker compose down`, `down -v`, reinicialização da VPS ou comandos abrangentes de parada/remoção.

## 2. Backup e preparação isolada

Crie backup restrito do banco Tinir, ambiente/Compose efetivo, referências de imagem e configuração do vhost. Diretório 0700 e arquivos sensíveis 0600. Verifique o dump e ensaie restauração em banco descartável isolado, com recursos limitados. Não restaure sobre produção para testar.

Registre o commit anterior e um modo concreto de reaplicar a configuração anterior. Preserve os volumes e a imagem anterior. Não publique backups no GitHub ou na raiz do domínio.

Obtenha o novo commit em checkout separado. Revise o diff e prepare a imagem antes de trocar o app. Não execute builds simultâneos ou a suíte de testes contra o banco de produção. Não use credenciais de produção nos testes. O `compose.test.yaml` é descartável; adapte apenas seu nome/rede se necessário para evitar colisões, sem tocar no Compose de produção. Execute uma vez a suíte completa com PostgreSQL e preserve a saída.

A aplicação continua sem Redis/Celery/WebSocket e sem serviços novos. Use a porta de loopback e o proxy Apache que já funcionam. Reaproveite os certificados do aaPanel; não copie a chave privada para o contêiner e não abra porta pública adicional.

## 3. Migrações e troca somente do app

Prepare `TINIR_CHAT_ENABLED=0` e `TINIR_CHAT_RETENTION_DAYS=90` no ambiente efetivo. A aplicação não lê `.env` automaticamente; confirme que o Compose passa as variáveis. Preserve as demais variáveis/segredos.

As migrações são aditivas:

- `market.0003_alter_user_options_and_more`: validação manual dos participantes e publicação de perfil independente do telefone. Preserva perfis antes ocultos por ausência de autorização de contato.
- `messaging.0001_initial` e `messaging.0002_conversation_client_shared_number_and_more`: conversas, mensagens, bloqueios, denúncias, auditoria e consentimentos de contato.

Confira `migrate --plan` e aplique com a nova imagem, somente no banco Tinir. A imagem coleta os arquivos estáticos no build. Substitua somente o serviço app com `up -d --no-deps app` e a configuração efetiva previamente conferida; não recrie o banco. Mantenha a interrupção do app curta e controlada; informe seu início/fim. Se precisar pausar escritas na janela, faça isso apenas no Tinir, sem parar o Apache.

Verifique saúde do contêiner, `/entrar/`, busca, perfil, agenda, administração, CSRF via HTTPS e arquivos estáticos. Compare a linha de base dos demais sites e os certificados do Tinir. Não modifique o vhost se o proxy atual já atende à aplicação.

## 4. Operação do piloto antes de habilitar

Não valide automaticamente pessoas por terem conta, perfil aprovado ou telefone preenchido. A organização deve confirmar contato e participação de cada cliente/profissional. Em `/admin/`, use **Usuários → Validar participante**, com permissão `market.validate_participant`, procedimento confirmado, justificativa curta e responsável. Se essa confirmação humana ainda não ocorreu, conclua a implantação com chat pausado e informe essa pendência específica. Não peça novamente permissão para etapas técnicas já autorizadas.

Para contas de teste existentes controladas pelo responsável, confirme que há autorização e que não são participantes reais antes de registrar validação de teste. Não redefina senhas existentes nem crie telefones aleatórios expostos ao público. A aprovação/publicação do perfil e as permissões de WhatsApp são independentes; mantenha as escolhas anteriores, salvo orientação explícita do titular.

Configure uma rotina diária exclusiva do Tinir para `python manage.py purge_chat --execute --limit 100` dentro do contêiner app, usando os caminhos e o projeto Compose efetivamente identificados. Primeiro execute `purge_chat` sem `--execute` para conferir a prévia. A rotina deve registrar apenas contagens/erros, usar exclusão mútua para não acumular execuções e não manipular outros serviços. Não altere nem apague tarefas existentes. Confirme a execução e documente onde consultar o resultado; se ultrapassar o lote, acompanhe o volume pendente.

Defina responsável e acesso à moderação com `messaging.review_report`, canal de suporte conhecido dos participantes e ciclo de descarte de backups. Não conceda superusuário amplo apenas para revisar denúncias. Preserve permissões existentes; registre qualquer concessão específica necessária. A análise só exibe a mensagem denunciada, e o acesso é auditado. Não usar históricos reais nas evidências públicas.

Após essas condições estarem cumpridas, configure `TINIR_CHAT_ENABLED=1` e recrie somente o app para aplicar a variável. A retenção é 90 dias após atividade/data do serviço; denúncias pendentes suspendem descarte. Não prometa criptografia de ponta a ponta, verificação de antecedentes ou identidade civil.

## 5. Aceite funcional

Com duas contas autorizadas em sessões separadas, siga o roteiro de `docs/CHAT.md`:

- Perfil e agenda públicos com WhatsApp oculto.
- Convite, aceite/recusa; envio e persistência, remetente à direita e recebimento à esquerda.
- Contato ausente nas páginas/API antes da autorização; compartilhar e retirar sem alterar outras permissões.
- Envio rejeitado para conta não validada, pessoa bloqueada e conta alheia tentando abrir uma conversa.
- Bloquear nos dois sentidos, denunciar uma mensagem fictícia e conferir moderação/auditoria restritas.
- Agenda por manhã/tarde/dia inteiro; acontecimentos na conversa; reserva só confirmada pela ação da agenda, cancelamento mantém a regra de revisão dos períodos.
- Celular real: lista, conversa, teclado, envio, rolagem, voltar e fonte ampliada. Testar falha de conexão e texto preservado sem duplicação ao repetir o envio.
- Pausar o chat deve impedir novas mensagens sem apagar histórico/denúncias/reservas.

Não declare testes feitos sem executá-los. Anote separadamente testes automatizados, browser/aparelho real e limitações.

## 6. Recuperação

Se o problema for restrito ao chat, a primeira recuperação é manter esta imagem e colocar `TINIR_CHAT_ENABLED=0`, recriando somente o app. Isso preserva dados e a nova regra de privacidade. Se o app não iniciar, use o backup de configuração e imagem verificada, após checar compatibilidade com o schema novo.

Não reverta migrações de chat/agenda nem restaure o dump automaticamente: isso pode apagar conversas, reservas e alterações posteriores. A imagem antiga não conhece `publish_profile`, `verification_method` e os novos modelos. Antes de voltar a uma imagem antiga, revise os INSERTs antigos e defaults de banco (os defaults do ORM não bastam), e impeça a republicação de perfis que foram ocultados apenas por `publish_profile=False`. O esquema antigo considerava `publish_phone=True` suficiente para publicação após aprovação. Qualquer adaptação deve ser mínima, revisada e restrita ao Tinir; preservar dados de chat é obrigatório. Se não puder comprovar compatibilidade, mantenha o app pausado e apresente um procedimento concreto em vez de executar restauração destrutiva.

Não reinicie globalmente serviços nem os outros sites para corrigir o Tinir. Em qualquer degradação, interrompa novas mudanças e preserve diagnóstico.

## 7. Entrega

Informe SHA efetivamente implantado, imagem, migrações, estado da flag, testes executados, comparação dos outros sites, caminho restrito do backup e comando/procedimento de recuperação compatível. Inclua onde validar participantes, analisar denúncias e consultar o descarte diário. Não inclua segredos no relatório nem no repositório.

Se o chat ficar pausado por falta de confirmação dos participantes, deixe o código implantado e todos os passos técnicos concluídos; explique exatamente a ação humana pendente e como ativar depois. Nunca trate conta fictícia ou teste automatizado como evidência de aplicação real na comunidade.
