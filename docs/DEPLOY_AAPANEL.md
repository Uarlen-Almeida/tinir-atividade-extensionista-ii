# Deploy com Docker e certificado existente do aaPanel

## Arquitetura

`Internet → Apache/HTTPS do aaPanel → 127.0.0.1:8011 → contêiner app → contêiner db`

O aaPanel mantém o certificado, a renovação e as portas 80/443. Docker executa Django/Gunicorn e PostgreSQL em rede e volume próprios. A porta do PostgreSQL não é publicada. O código fica em `/opt/tinir/app`, fora de `/www/wwwroot/tinir.com.br`.

O print enviado mostra Apache 2.4 e o site configurado para PHP 8.2. Tinir usa Python: o domínio será encaminhado ao contêiner por proxy reverso. O PHP dos demais sites não precisa ser alterado.

## Antes de executar

Inventariar contêineres, portas, disco/memória, versão Docker/Compose, virtual hosts, certificado e rotina de renovação. Confirmar que a porta 8011 está livre; caso contrário, ajustar `TINIR_HTTP_PORT` e o proxy. Não instalar/reiniciar o Docker nem alterar rede/firewall global sem verificar o impacto sobre serviços existentes. Fazer backup restrito da configuração do domínio e registrar a resposta dos demais sites antes da mudança.

## 1. Código e segredos

Em uma sessão autorizada na VPS:

```bash
sudo mkdir -p /opt/tinir
sudo git clone https://github.com/Uarlen-Almeida/tinir-atividade-extensionista-ii.git /opt/tinir/app
cd /opt/tinir/app
sudo cp deploy/tinir.env.example .env
sudo chmod 600 .env
```

Preencher `DJANGO_SECRET_KEY` e `POSTGRES_PASSWORD` com valores diferentes, longos e aleatórios. Gere-os diretamente na VPS, gravando no `.env` sem imprimir nem enviar ao chat. O `.env` é ignorado pelo Git e pelo build. Preserve-o nas atualizações; trocar `POSTGRES_PASSWORD` no arquivo não altera a senha de um banco já inicializado.

Docker Compose carrega o `.env` automaticamente. Esta conveniência se aplica ao Compose, não ao comando Django executado diretamente no host. Rodar `docker compose config --quiet` para validar sem expor os valores interpolados.

## 2. Construir e preparar o banco

```bash
sudo docker compose config --quiet
sudo docker compose build app
sudo docker compose up -d db
sudo docker compose run --rm app python manage.py migrate --noinput
sudo docker compose run --rm app python manage.py seed_catalog
sudo docker compose run --rm app python manage.py check --deploy
sudo docker compose run --rm app python manage.py createsuperuser
sudo docker compose up -d app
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

## 5. Backup e atualização

Crie backup fora da raiz pública com permissões restritas:

```bash
sudo install -d -m 700 /opt/tinir/backups
sudo docker compose exec -T db pg_dump -U tinir -d tinir -Fc > /opt/tinir/backups/tinir-AAAA-MM-DD.dump
```

O redirecionamento acima é feito pelo shell atual: use sessão com permissão para escrever nesse diretório. Escolha um nome novo para cada backup. Valide o arquivo com `pg_restore --list` e ensaie a restauração em banco temporário isolado. Não publique o dump.

Antes de atualizar: registrar commit/imagem atuais, fazer backup, revisar migrações e obter o código aprovado. Recriar somente `app` após construir a imagem e executar migrações controladas. Nunca executar `docker compose down -v`, `docker system prune`, limpar volumes globais ou reiniciar contêineres de outros projetos.

Rollback: restaurar a configuração anterior do virtual host se necessário; recriar `app` com a imagem anterior somente se compatível com o esquema. Uma migração incompatível exige plano de restauração a partir do backup, sem sobrescrever dados novos silenciosamente.

## Referências técnicas

- [Django: deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/)
- [Apache 2.4: mod_proxy](https://httpd.apache.org/docs/2.4/mod/mod_proxy.html)
- [Docker Compose: production](https://docs.docker.com/compose/how-tos/production/)
- [Docker Compose: startup order](https://docs.docker.com/compose/how-tos/startup-order/)
