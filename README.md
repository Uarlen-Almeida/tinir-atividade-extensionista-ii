# Tinir — Atividade Extensionista II

**Deixe tudo tinindo de bom!!!**

Sistema para aproximar diaristas e clientes em Ariquemes–RO, com busca por bairro e serviço, contato direto pelo WhatsApp e moderação de perfis e pedidos.

**Autor:** Uarlen Almeida Lopes · Análise e Desenvolvimento de Sistemas · Atividade Extensionista II.

O código foi desenvolvido com apoio de IA. Este repositório reúne a aplicação Django, a identidade visual, os testes e os materiais de apresentação para consulta dos tutores. A implantação no domínio **tinir.com.br** é uma etapa posterior. A coleta de fotos, feedback e demais evidências de aplicação na comunidade está pendente.

## Para os tutores

- [Guia de avaliação e roteiro de teste](docs/GUIA_TUTORES.md)
- [Apresentação, PRD e roteiro de aplicação](docs/apresentacao/)
- [Instalação com Docker e aaPanel/Apache](docs/DEPLOY_AAPANEL.md)
- [Prompt pronto para o Codex realizar o deploy](docs/PROMPT_CODEX_DEPLOY.md)
- [Detalhes funcionais e operação do piloto](docs/OPERACAO.md)
- [Plano da agenda online — evolução proposta](docs/PLANO_AGENDA.md)

Acesso público de leitura: é possível consultar os arquivos e baixar o projeto sem convite. Alterações no repositório continuam sob controle do proprietário. Não há credenciais administrativas públicas.

## Tecnologia

| Camada | Tecnologia |
| --- | --- |
| Aplicação | Python 3.12 e Django 5.2 |
| Páginas | Templates Django, HTML e CSS responsivo |
| Banco local | SQLite, apenas com `DJANGO_DEBUG=1` |
| Banco no servidor | PostgreSQL |
| Execução de produção | Docker Compose + Gunicorn + Apache como proxy reverso |
| Arquivos estáticos | WhiteNoise |

A versão demonstrada anteriormente no ChatGPT executa Python no navegador e armazena dados localmente. **Este repositório entrega a aplicação Django para execução no servidor**, com banco compartilhado e autenticação normal. Os controles de troca automática entre contas fictícias da demonstração não fazem parte da aplicação de produção.

## Executar localmente

Pré-requisitos: Git e Python 3.12. No Linux/macOS:

```bash
git clone https://github.com/Uarlen-Almeida/tinir-atividade-extensionista-ii.git
cd tinir-atividade-extensionista-ii
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
export DJANGO_DEBUG=1
export DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
python manage.py migrate
python manage.py seed_catalog
python manage.py createsuperuser
python manage.py runserver
```

Abra **http://127.0.0.1:8000/**. A administração fica em **http://127.0.0.1:8000/admin/**. Use o celular e a senha escolhidos ao criar o superusuário. `seed_catalog` cria somente serviços e bairros, sem contas ou dados de participantes.

No Windows/PowerShell, use `python -m venv .venv`, ative com `.venv\Scripts\Activate.ps1` e configure `$env:DJANGO_DEBUG="1"` e `$env:DJANGO_ALLOWED_HOSTS="127.0.0.1,localhost"` antes dos comandos `manage.py`.

`.env.example` é um modelo de configuração. A aplicação não lê `.env` automaticamente; as variáveis precisam estar no ambiente. O modo local usa uma chave de desenvolvimento, inválida para uso público. A produção exige chave própria, `DEBUG=0` e PostgreSQL.

## Testes

No ambiente virtual e com `DJANGO_DEBUG=1`:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

Os testes verificam aprovação de perfis, permissões de contato, edição de oportunidades, restrição de administradores, registro de login e ocultação de perfis. Usam dados fictícios em banco de teste isolado.

## Organização

| Caminho | Conteúdo |
| --- | --- |
| `config/` | Configurações, URLs e interface WSGI/ASGI |
| `market/` | Modelos, formulários, telas, administração e testes |
| `market/migrations/` | Estrutura versionada do banco |
| `templates/market/` | Páginas do sistema |
| `static/market/` | CSS, marca, favicon e banner |
| `docs/` | Materiais acadêmicos e instruções |
| `deploy/` | Modelos de serviço, proxy e ambiente de produção |

## Identidade e evidências

Marca fornecida pelo autor em `nova_identidade.zip`. O banner da diarista é uma imagem ilustrativa gerada por IA, identificada na página. Não representa participante, depoimento ou comprovação da atividade. As evidências reais devem ser reunidas posteriormente, com acesso apropriado aos avaliadores.

Não versionar `.env`, senhas, banco de dados, logs, nomes/telefones de participantes ou links de redefinição de senha. O repositório não inclui esses registros. A página de privacidade contém pendências do piloto que devem ser concluídas antes da abertura ao público.

## Deploy na VPS

Use `Dockerfile` e `compose.yaml`, com aplicação e PostgreSQL em contêineres separados. O Apache do aaPanel mantém o HTTPS e o certificado existente. Siga o guia de deploy e o prompt do Codex; não copie o código Python para a raiz pública do domínio. O deploy não foi executado nesta etapa.
