# Prompt para o Codex — deploy do Tinir na VPS

Copie o texto abaixo para o Codex que tenha acesso autorizado à VPS e ao repositório.

---

Implemente o deploy do projeto Tinir no domínio `tinir.com.br`, usando Docker Compose e preservando os outros sites em produção nesta VPS.

## Projeto

- Repositório público: `https://github.com/Uarlen-Almeida/tinir-atividade-extensionista-ii`. Clone este repositório e registre o commit utilizado no deploy. Nunca use o repositório já existente chamado `tinir`.
- Stack: Python 3.12, Django 5.2, Gunicorn, WhiteNoise e PostgreSQL 16.
- Leia `README.md`, `docs/DEPLOY_AAPANEL.md`, `Dockerfile`, `compose.yaml`, `requirements.lock` e os exemplos em `deploy/` antes de agir.
- O site foi preparado com nova marca, slogan “Deixe tudo tinindo de bom!!!” e banner ilustrativo gerado por IA. Preserve o visual e os fluxos existentes.
- A versão deste repositório deve executar Django no servidor e manter os registros de todos os usuários no mesmo PostgreSQL. Não publicar a antiga demonstração Pyodide com dados por navegador.

## Contexto da VPS e limites

- O aaPanel já possui o site `tinir.com.br`, raiz mostrada `/www/wwwroot/tinir.com.br`, Apache 2.4 e certificado HTTPS configurado. Verifique os caminhos e a situação atual: o print não substitui uma inspeção.
- O print de DNS mostrava o IP `46.202.150.126`; confirme o IP efetivo da VPS e os registros atuais antes de concluir que apontam corretamente.
- Há outros sites em produção. Restrinja alterações ao Tinir. Não altere virtual hosts, bancos, arquivos, versões PHP, regras globais ou contêineres desses outros sistemas.
- Reutilize o Apache e o certificado gerenciados pelo aaPanel. Não instale Nginx/Traefik/Caddy/Certbot adicionais, não ocupe 80/443 por Docker, não copie chaves privadas para imagem/volume e não altere a renovação existente.
- Não rode `docker system prune`, `docker compose down -v`, limpezas globais ou reinicializações gerais.
- Não exponha senhas, tokens, `.env`, dumps ou informações de participantes no chat, nos logs ou no GitHub. Gere segredos apenas na VPS e grave-os em arquivo restrito, sem imprimir.

## Trabalho a realizar

1. Inventarie sistema, recursos disponíveis, Docker/Compose, contêineres, redes, portas e Apache usado pelo aaPanel. Verifique a configuração do Tinir, certificados e fluxo de renovação. Registre o estado HTTP dos outros sites para comparação final. Se instalar ou atualizar Docker exigir risco de interrupção, apresente o procedimento concreto e peça confirmação antes dessa etapa.
2. Faça backup restrito dos arquivos do virtual host do Tinir e registre como restaurá-los. Preserve os arquivos existentes na raiz do site, especialmente `.well-known`. Não os apague para abrir espaço para a aplicação.
3. Use diretório dedicado `/opt/tinir/app`, fora da raiz servida pelo Apache. Verifique qualquer diretório existente antes de clonar ou atualizar. Preserve alterações locais legítimas.
4. Use o Compose do repositório: projeto `tinir_extensionista`, serviços `app` e `db`, rede própria e volume persistente do PostgreSQL. Verifique conflitos de nomes, redes e sub-redes com as cargas existentes; ajuste apenas este projeto se necessário. Não use `network_mode: host`.
5. Confirme porta livre em loopback, preferencialmente `127.0.0.1:8011`; se ocupada, escolha outra porta livre e ajuste o `.env` e o proxy de forma coerente. Não encerre o processo existente. O banco não deve publicar porta no host.
6. Crie `.env` a partir de `deploy/tinir.env.example`, com permissões restritas, chave Django e senha PostgreSQL fortes e distintas. Não regenere segredos em instalações já existentes. Mantenha `DJANGO_DEBUG=0`, hosts permitidos e origens CSRF HTTPS. `DJANGO_TRUST_PROXY_SSL=1` pressupõe que o proxy sobrescreva corretamente `X-Forwarded-Proto`.
7. Execute `docker compose config --quiet`, construa `app`, suba `db`, aguarde o healthcheck, aplique migrações, carregue `seed_catalog` e rode os testes existentes em ambiente/banco temporário isolado. Não criar usuários fictícios no banco real. Não aplicar migrações em banco já usado sem backup e revisão de impacto.
8. Execute `check --deploy`, explique avisos relevantes e corrija o que couber. HSTS começa desabilitado até validar HTTPS/renovação. Não silencie verificações para obter saída limpa.
9. Crie a conta administrativa sem credenciais públicas ou padrão. Se precisar da intervenção do responsável, entregue a etapa interativa apropriada; não invente senha nem peça que seja colada no chat. Não é necessário ter usuários cadastrados para validar que o serviço inicializa.
10. Suba `app`, confira saúde e resposta no backend local com `Host: tinir.com.br` e `X-Forwarded-Proto: https`.
11. Aplique o proxy reverso apenas no VirtualHost HTTPS existente do Tinir, com base em `deploy/apache-ssl-proxy.conf.example`. Preserve certificados e o desafio ACME. Confirme módulos `proxy`, `proxy_http`, `headers`; identifique possíveis regras PHP/rewrites conflitantes e altere somente as deste domínio. Não duplique regras já existentes. Garanta redirecionamento HTTP para HTTPS, sem prejudicar a renovação do aaPanel.
12. Valide sintaxe com o binário Apache efetivamente usado pelo aaPanel. Faça somente recarga graciosa após sucesso. Se falhar, restaure o arquivo alterado; não recarregue uma configuração inválida.
13. Verifique externamente `https://tinir.com.br`: certificado, redirecionamentos, página inicial, banner, CSS, favicon e formulários. Valide `www` apenas se DNS/certificado já o suportarem. Confirme que o backend não está exposto fora de loopback e que os outros sites mantêm o funcionamento anterior.
14. Verifique persistência do PostgreSQL ao recriar apenas `app`. Registre rotina de backup e teste de restauração isolada. Deixe instruções de atualização e rollback que preservem o volume. Não configure tarefas recorrentes ou serviços adicionais sem necessidade explícita.
15. Atualize a documentação com comandos, caminhos, porta e commit realmente usados, sem segredos. Se alterar código ou arquivos do repositório, execute os testes pertinentes e envie as mudanças ao repositório correto. Não publique relatórios, fotos ou dados pessoais no GitHub público.

## Antes de abrir inscrições reais

A política de privacidade ainda precisa do canal de suporte e prazo de guarda definidos pelo responsável. Identifique essa pendência sem inventar dados ou declarar aplicação na comunidade. Não trate testes fictícios nem a imagem de IA como evidência acadêmica real.

## Entrega

Informe URL e estado real do deploy, commit implantado, contêineres e saúde, porta local, configuração Apache alterada e backup, situação do certificado e renovação, testes realizados, verificação dos outros sites e eventuais pendências. Inclua comandos curtos para status, logs, backup, atualização e rollback. Não diga que o deploy concluiu se o domínio ou os contêineres não foram verificados.

Prossiga com inspeções e ações autorizadas e reversíveis. Só pause por falta de acesso/informação indispensável ou por uma alteração que possa afetar os outros sites; nesse caso, explique o efeito concreto e deixe a preparação concluída.
