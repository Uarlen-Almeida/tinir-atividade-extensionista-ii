# Deploy com Docker e certificado existente do aaPanel

## Arquitetura

`Internet → Apache/HTTPS do aaPanel → 127.0.0.1:8011 → contêiner app → contêiner db`

O aaPanel mantém o certificado, a renovação e as portas 80/443. Docker executa Django/Gunicorn e PostgreSQL em rede e volume próprios. A porta do PostgreSQL não é publicada. O código fica em `/opt/tinir/app`, fora de `/www/wwwroot/tinir.com.br`.

A instalação de 28 de novembro de 2026 usa o commit `de7e6aa45112695023692415253b7d60f7062854`, identificado também na etiqueta da imagem `tinir_extensionista-app`. O projeto Compose é `tinir_extensionista`, a rede é `tinir_extensionista_tinir` e o volume é `tinir_extensionista_postgres_data`. O Apache 2.4.62 do aaPanel encaminha HTTPS ao Gunicorn em `127.0.0.1:8011`. O domínio principal e o www usam o certificado mantido pelo painel.

O responsável deve definir o canal de suporte e o prazo de guarda, revisar a página de privacidade e criar sua conta administrativa em terminal privado. A instalação usa `TINIR_REGISTRATION_OPEN=0`. Após aprovar e publicar a política, altere apenas essa variável para `1` em `.env` e execute `docker compose up -d --no-deps --wait app`.

## Antes de executar

Inventariar contêineres, portas, disco/memória, versão Docker/Compose, virtual hosts, certificado e rotina de renovação. Confirmar que a porta 8011 está livre; caso contrário, ajustar `TINIR_HTTP_PORT` e o proxy. Não instalar/reiniciar o Docker nem alterar rede/firewall global sem verificar o impacto sobre serviços existentes. Fazer backup restrito da configuração do domínio e registrar a resposta dos demais sites antes da mudança.

## 1. Código e segredos

Para uma instalação nova, com o destino previamente inspecionado, use uma sessão de root. O comando de cópia preserva qualquer arquivo de ambiente existente.

```bash
sudo mkdir -p /opt/tinir
sudo git clone https://github.com/Uarlen-Almeida/tinir-atividade-extensionista-ii.git /opt/tinir/app
cd /opt/tinir/app
test -e .env || (umask 077 && cp deploy/tinir.env.example .env)
```

Preencher `DJANGO_SECRET_KEY` e `POSTGRES_PASSWORD` com valores diferentes, longos e aleatórios. Gere-os diretamente na VPS, gravando no `.env` sem imprimir nem enviar ao chat. O `.env` é ignorado pelo Git e pelo build. Preserve-o nas atualizações; trocar `POSTGRES_PASSWORD` no arquivo não altera a senha de um banco já inicializado.

Docker Compose carrega o `.env` automaticamente. Esta conveniência se aplica ao Compose, não ao comando Django executado diretamente no host. Rodar `docker compose config --quiet` para validar sem expor os valores interpolados.

## 2. Construir e preparar o banco

```bash
sudo docker compose config --quiet
sudo docker compose build app
sudo docker compose up -d --wait db
# Em volume novo, confirmar que o schema está vazio e revisar o plano.
sudo docker compose run --rm --no-deps app python manage.py migrate --plan
sudo docker compose run --rm app python manage.py migrate --noinput
sudo docker compose run --rm app python manage.py seed_catalog
sudo docker compose run --rm app python manage.py check --deploy
sudo ./deploy/verificar-banco.sh
sudo docker compose up -d --wait app
sudo docker compose exec app python manage.py createsuperuser
sudo docker compose ps
```

`collectstatic` já é executado na construção da imagem. A conta administrativa é criada interativamente, com credenciais privadas do responsável. Não há conta administrativa predefinida. Os avisos de HSTS com valor zero são esperados até concluir a validação HTTPS; registrar e avaliar os avisos, sem silenciá-los indiscriminadamente.

Confirme o backend local usando o domínio permitido e o protocolo definido pelo proxy:

```bash
curl -I -H 'Host: tinir.com.br' -H 'X-Forwarded-Proto: https' http://127.0.0.1:8011/
```

## 3. Apache/aaPanel

Localizar o arquivo real do virtual host do Tinir e o binário Apache usado pelo aaPanel. Não assumir que é o Apache do sistema. Confirmar módulos `proxy`, `proxy_http` e `headers`.

Aplicar `deploy/apache-ssl-proxy.conf.example` somente dentro do VirtualHost HTTPS já existente de `tinir.com.br`, preservando `SSLCertificateFile`, `SSLCertificateKeyFile`, caminhos e rotina de renovação. Esse bloco não deve ser copiado para o VirtualHost HTTP com `X-Forwarded-Proto=https`: HTTP deve redirecionar para HTTPS, mantendo a exceção ACME exigida pela configuração atual.

A exceção `/.well-known/` mantém o atendimento de desafios pelo aaPanel. Verificar a configuração real de ACME antes de editar. Não montar certificados/chaves privadas no contêiner nem instalar outro proxy nas portas 80/443. Tratar diretivas PHP/rewrites conflitantes somente no virtual host do Tinir, após backup. Não aplicar o snippet em `.htaccess`.

Se o painel já tiver proxy reverso para esse domínio, ajustar a regra existente em vez de criar duplicatas. Fazer teste de sintaxe com o Apache efetivamente usado pelo aaPanel e só então recarregar de forma graciosa. Uma falha de sintaxe cancela a recarga.

## 4. Validação

- HTTPS, hostname, cadeia do certificado e redirecionamento HTTP.
- Página inicial, banner, CSS, favicon, cadastro/login e administração.
- Serviços e bairros disponíveis; cadastros/operações de teste aprovados e ocultados conforme permissões.
- Persistência após recriar somente o contêiner `app`.
- PostgreSQL sem porta publicada e aplicação publicada apenas em loopback.
- Demais sites respondendo como antes.
- Backups e renovação do certificado preservados.

Validar `www.tinir.com.br` somente se DNS e certificado realmente o cobrirem. Não alegar publicação ou sucesso com base apenas na existência do arquivo Compose.

## 5. Operação da instalação

Execute os blocos em um shell de root, em `/opt/tinir/app`. Dados privados e registros de operação ficam fora da raiz pública. Os logs de acesso do Tinir omitem URL, cookies e endereço do cliente. O Apache usa o arquivo `/www/server/panel/vhost/apache/tinir.com.br.conf`. A extensão `extension/tinir.com.br/site_total.conf` do mesmo diretório tinha captura de cookies e URLs. O domínio passou a usar o log operacional do virtual host. Ao editar o site pelo painel, confira se esses dois arquivos preservam a configuração esperada.

```bash
cd /opt/tinir/app
docker compose ps
docker compose logs --tail=40 app
curl -fsSI -H 'Host: tinir.com.br' -H 'X-Forwarded-Proto: https' http://127.0.0.1:8011/
```

### Backup do PostgreSQL e ensaio de restauração

```bash
dump=$(./deploy/backup.sh) && ./deploy/verificar-banco.sh "$dump"
```

O dump em formato custom fica em um novo subdiretório privado de `/opt/tinir/backups`. O ensaio usa a mesma imagem PostgreSQL do banco em execução, armazenamento temporário em memória e rede isolada. Ele restaura em transação única e consulta as contagens de migrações, catálogo e usuários. Compare-as com as esperadas para o snapshot. Execute o backup antes de uma atualização ou de uma migração. Para recuperação após perda da VPS, o responsável também precisa guardar cópias privadas do dump e dos segredos fora deste host.

### Atualização

Defina `ALVO` no shell com o SHA completo da versão aprovada. Leia o diff, incluindo as migrações, o Compose e eventuais mudanças de esquema. Programe uma janela se as operações exigirem bloqueios ou forem incompatíveis com a aplicação em execução. Execute em etapas, interrompendo ao primeiro erro.

```bash
set -e
cd /opt/tinir/app
test -z "$(git status --porcelain)"
anterior=$(git rev-parse HEAD)
docker tag "$(docker inspect -f '{{.Image}}' "$(docker compose ps -q app)")" "tinir_extensionista-app:$anterior"
dump=$(./deploy/backup.sh)
./deploy/verificar-banco.sh "$dump"
git fetch origin
git diff --stat "$anterior" "$ALVO"
git diff "$anterior" "$ALVO" -- market/migrations compose.yaml
```

Com `ALVO` definido no shell como o SHA completo e o diff revisado, prepare a imagem e inspecione o plano para o banco existente.

```bash
git switch --detach "$ALVO"
docker compose config --quiet
docker compose build app
./deploy/verificar-banco.sh
docker compose run --rm --no-deps app python manage.py check --deploy
docker compose run --rm --no-deps app python manage.py migrate --plan
```

Para uma versão compatível, prossiga após a revisão do plano e a validação do backup.

```bash
docker compose run --rm --no-deps app python manage.py migrate --noinput
docker compose run --rm --no-deps app python manage.py seed_catalog
docker compose up -d --no-deps --no-build --wait app
docker tag "$(docker inspect -f '{{.Image}}' "$(docker compose ps -q app)")" "tinir_extensionista-app:$ALVO"
curl -fsSI https://tinir.com.br/
```

Registre `anterior`, `ALVO` e o caminho do dump no histórico privado. Preserve o `.env` e o volume em todas as etapas.

### Rollback

Para retornar à imagem anterior após uma atualização, confira se o esquema atual é compatível com aquela versão e indique o SHA salvo em `anterior`.

```bash
git switch --detach "$anterior"
docker tag "tinir_extensionista-app:$anterior" tinir_extensionista-app:latest
docker compose up -d --no-deps --no-build --force-recreate --wait app
curl -fsSI https://tinir.com.br/
```

Uma migração incompatível requer interromper escritas, preservar um novo dump e restaurar a cópia anterior isoladamente. Reconcilie os dados posteriores com o responsável antes de trocar a aplicação para o banco recuperado.

Para desfazer a primeira publicação, o comando abaixo restaura os dois arquivos Apache do Tinir e a página anterior. O utilitário verifica se alguém alterou os arquivos após o deploy, testa a sintaxe e faz recarga graciosa. O volume do PostgreSQL permanece disponível.

```bash
cat /opt/tinir/operacao/backup-apache-inicial
python3 /opt/tinir/operacao/apache.py restaurar
```

O binário utilizado pelo painel é `/www/server/apache/bin/httpd`, por meio de `/www/server/apache/bin/apachectl`. A raiz `/www/wwwroot/tinir.com.br` continua servindo o desafio ACME em HTTP e HTTPS.

## Referências técnicas

- [Django: deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/)
- [Apache 2.4: mod_proxy](https://httpd.apache.org/docs/2.4/mod/mod_proxy.html)
- [Docker Compose: production](https://docs.docker.com/compose/how-tos/production/)
- [Docker Compose: startup order](https://docs.docker.com/compose/how-tos/startup-order/)
