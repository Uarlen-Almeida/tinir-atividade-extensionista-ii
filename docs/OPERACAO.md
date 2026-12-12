# Tinir — piloto de serviços de limpeza em Ariquemes

Base funcional em **Python, Django e PostgreSQL** para a Atividade Extensionista II. Código criado com apoio de IA e sujeito à revisão do responsável. A base implementa os fluxos principais de cadastro, moderação, busca, oportunidades e registro de ações identificadas. Consulte o [guia de avaliação](GUIA_TUTORES.md) para reproduzir os fluxos. Os registros da comunidade ficam em acesso restrito.

## Preparar ambiente local

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
cp .env.example .env
```

Defina as variáveis de `.env` no shell ou por um gerenciador de ambiente. O Django não lê esse arquivo automaticamente. Para um teste local simples:

```bash
export DJANGO_DEBUG=1
export DJANGO_SECRET_KEY='uma-chave-local-para-testes'
python manage.py migrate
python manage.py seed_catalog
python manage.py createsuperuser
python manage.py runserver
```

Abra `http://127.0.0.1:8000/`. O banco local é SQLite apenas quando `DJANGO_DEBUG=1` e não há `PGHOST`; produção exige PostgreSQL. O catálogo contém somente tipos de serviço e bairros sugeridos pelo estudo anterior. Nenhum usuário é criado pelo comando.

## Executar testes

```bash
python manage.py test
python manage.py check
```

Os testes cobrem as permissões e o fluxo de aprovação com dados fictícios isolados. Uma passagem automática não substitui teste de uso com pessoas reais, nem os registros requeridos para a atividade.

## Operação do piloto

1. Criar conta administrativa e verificar os serviços e bairros na área `/admin/`.
2. Participantes criam as próprias contas. Profissionais preenchem o perfil e autorizam ou não o botão de contato.
3. Administrador revisa perfis profissionais e valida a participação dos clientes. Oportunidades de clientes validados são publicadas automaticamente; a moderação administrativa continua disponível.
4. Acessos autenticados e ações selecionadas aparecem em `Eventos de uso` com nome do usuário e horário configurado para `America/Porto_Velho`.
5. Coletar feedback fora do site e preservar gravações e prints em acesso restrito ao avaliador, conforme autorização dos participantes.

## Publicação

Configurar `DJANGO_DEBUG=0`, chave secreta longa, `DJANGO_ALLOWED_HOSTS=tinir.com.br,www.tinir.com.br`, origens de CSRF com `https://`, e `PGHOST`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`, `PGPORT`. Usar servidor WSGI, certificado HTTPS e banco PostgreSQL. Se houver proxy confiável que define `X-Forwarded-Proto`, configurar `DJANGO_TRUST_PROXY_SSL=1`. Só habilitar HSTS depois de verificar HTTPS no domínio. Executar `migrate`, `collectstatic` e `check --deploy` antes de abrir a aplicação. Validar DNS, backup/restauração, login, filtros e dados públicos no domínio definitivo.

**Recuperação de acesso:** após confirmar a identidade da pessoa por canal já conhecido, o administrador seleciona uma conta na área de usuários e executa “Gerar link temporário para redefinir senha”. O link expira em uma hora e deixa de funcionar após a troca da senha. Não publique esse link nem o envie a número ainda não confirmado.

**Antes de incluir usuários reais:** comunicar o canal de suporte e os prazos de guarda, conferir a página de privacidade e combinar as autorizações para evidências; ensaiar backup e restauração; confirmar com a tutoria a aplicação totalmente online. O link do site e do código deve ser testado em sessão sem privilégios administrativos.

## Organização

- `market/models.py`: contas, perfis, oportunidades, eventos e moderação.
- `market/forms.py`: validações e formulários.
- `market/views.py`: jornadas e permissões.
- `market/admin.py`: revisão e eventos restritos.
- `templates/market/` e `static/market/`: páginas e estilo responsivo.
- `market/tests.py`: verificações dos fluxos de risco.

Não adicionar `.env`, banco local, credenciais, logs ou dados identificados de participantes ao repositório público.

