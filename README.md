# Tinir — Atividade Extensionista II

**Deixe tudo tinindo de bom!!!**

[**Abrir o Tinir**](https://tinir.com.br/) · [Guia do tutor](docs/GUIA_TUTORES.md) · [Apresentação em PDF](docs/apresentacao/Tinir_Meet.pdf) · [Roteiro do encontro](docs/apresentacao/Roteiro_Meet_Tinir.pdf)

O Tinir aproxima diaristas e clientes de **Ariquemes, Rondônia**. Quem procura uma faxina pode buscar por bairro, serviço e horário. Quem presta serviços pode organizar a agenda e procurar oportunidades, inclusive sem divulgar o WhatsApp. O piloto é gratuito e não intermedeia pagamentos.

**Autor:** Uarlen Almeida Lopes · CST em Análise e Desenvolvimento de Sistemas · UNINTER. Desenvolvimento com apoio de IA.

## Para quem vai avaliar

O projeto investiga se uma busca simples pelo celular ajuda profissionais a divulgar seu trabalho e moradores a encontrar atendimento. A proposta se relaciona ao **ODS 8 — Trabalho decente e crescimento econômico**. A atividade com a comunidade deve avaliar o uso da ferramenta. Número de cadastros e cliques não comprova contratação ou renda.

1. **Sem cadastro:** abra [Encontrar diarista](https://tinir.com.br/diaristas/), escolha **Faxina residencial** e **Setor 09** e toque em **Buscar**. Comece sem data para ver perfis mesmo quando não há horários livres. Abra um perfil de teste, se disponível, e consulte a agenda.
2. **Como profissional:** [Encontrar oportunidade](https://tinir.com.br/oportunidades/) explica o acesso. Os pedidos aparecem para profissionais que entram com perfil aprovado e publicado. Um cliente com participação validada pode publicar sem nova aprovação do pedido.
3. **Para testar os dois lados:** siga o [guia de avaliação](docs/GUIA_TUTORES.md). Ele inclui validação, pedido de reserva, confirmação, conversa e testes locais. O repositório é público e não exige convite. Não há senha pública de acesso ao piloto.

### Materiais do projeto

- [Verificação técnica e limites do ensaio](docs/VERIFICACAO.md)
- [Arquivos para apresentar e planejamento original](docs/apresentacao/) — abra os PDFs no GitHub ou baixe o projeto inteiro e abra `docs/apresentacao/index.html` no navegador.
- [Como a agenda funciona](docs/AGENDA.md), [chat e moderação](docs/CHAT.md) e [cuidados para as duas partes](docs/CUIDADOS.md)

O vídeo individual e as evidências da aplicação com a comunidade são entregues ao avaliador pelo relatório, com controle de acesso. O material público descreve o projeto e as tarefas propostas.

## Tecnologia

| Camada | Tecnologia |
| --- | --- |
| Aplicação | Python 3.12 e Django 5.2 |
| Páginas | Templates Django, HTML e CSS responsivo |
| Banco local | SQLite, apenas com `DJANGO_DEBUG=1` |
| Banco no servidor | PostgreSQL |
| Execução de produção | Docker Compose + Gunicorn + Apache como proxy reverso |
| Arquivos estáticos | WhiteNoise |

## Agenda online

Disponibilidade opcional por manhã/tarde, pedidos confirmados pelo profissional, dia inteiro, contato pelo Tinir ou WhatsApp, cancelamentos e cópia de disponibilidade semanal. A agenda começa privada e não preenchida. A consulta é pública quando habilitada; solicitações exigem conta. Ao buscar por data ou período, apenas agendas públicas com disponibilidade entram no resultado. Dia inteiro exige manhã e tarde livres na mesma data. Veja [como usar](docs/AGENDA.md).

## Chat privado

Conversas de texto entre participantes confirmados pela organização, convites com aceite, histórico da agenda, telefone opcional, bloqueio e denúncia. Responsivo, com mensagens próprias à direita e recebidas à esquerda. Não exige serviços adicionais.

Por padrão, `TINIR_CHAT_ENABLED=0`. Para avaliação local, configure `TINIR_CHAT_ENABLED=1` no ambiente, reinicie a aplicação e valide manualmente as duas contas fictícias no admin. Em produção, siga o prompt específico, que inclui retenção diária e verificação do responsável. Não publique credenciais de teste. Veja [CHAT.md](docs/CHAT.md).

## Cuidados e segurança

Página pública em `/cuidados/`, acessível sem cadastro e mesmo com o chat pausado. Traz orientações para clientes e profissionais sobre pagamentos, privacidade, primeira visita, condições de trabalho e denúncia. Há acesso pelo menu, rodapé, início, ajuda, perfil, agendamento e chat. Não coleta dados nem exige aceite obrigatório. Veja [escopo e referências](docs/CUIDADOS.md).

## Administração

Em `/admin/`, a **Visão geral** traz atalhos para as listas e o histórico de quem entrou. Por exemplo, selecione **Perfis em análise** para revisar um cadastro ou use **Cadastros → Bairros** para editar os bairros. O botão **+** abre a inclusão quando permitida. Cada conta vê apenas as opções autorizadas. No celular, toque no botão do canto superior esquerdo para abrir o menu.

Prévias com dados fictícios: [painel no computador](docs/admin/painel.png) · [menu no celular](docs/admin/menu-celular.png).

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

Abra **http://127.0.0.1:8000/**. A administração fica em **http://127.0.0.1:8000/admin/**. Na administração, informe o celular no formato armazenado (prefixo +55, DDD e número, sem espaços) e a senha que definiu. `seed_catalog` cria somente serviços e bairros, sem contas ou dados de participantes.

No Windows/PowerShell, use `python -m venv .venv`, ative com `.venv\Scripts\Activate.ps1` e configure `$env:DJANGO_DEBUG="1"` e `$env:DJANGO_ALLOWED_HOSTS="127.0.0.1,localhost"` antes dos comandos `manage.py`.

`.env.example` é um modelo de configuração. A aplicação não lê `.env` automaticamente; as variáveis precisam estar no ambiente. O modo local usa uma chave de desenvolvimento, inválida para uso público. A produção exige chave própria, `DEBUG=0` e PostgreSQL.

## Ensaio da live

Para simular uma reserva sem alterar a agenda pública, use um computador com Python 3.12, o repositório atualizado e as dependências de `requirements.lock` instaladas no ambiente virtual. Na raiz do projeto, execute:

```bash
python ensaio_live.py
```

1. O terminal mostra os dois celulares fictícios e senhas aleatórias. Abra [o ensaio](http://127.0.0.1:8001/) em uma janela normal e em outra privativa. Confira a faixa **Ensaio local** nas duas. Entre como cliente e como diarista, uma conta por janela. Compartilhe apenas a aba da apresentação depois do login.
2. Para testar o chat, publique uma oportunidade como cliente. Na janela da diarista, abra **Encontrar oportunidade** e inicie a conversa. Volte ao cliente, aceite o convite, responda e encerre a oportunidade. Use somente dados fictícios e não compartilhe telefones.
3. Como cliente, procure **Faxina residencial** no **Setor 09**. Amanhã só há vaga de manhã. Depois de amanhã, solicite **Dia inteiro**. Enquanto aguarda, a vaga segue visível.
4. Como diarista, abra **Minha agenda → Pedidos** e confirme. Volte à janela do cliente, confira a reserva e cancele. A diarista precisa revisar os períodos para liberá-los.

Use **Ctrl+C** para encerrar. A cada execução, o ensaio usa um novo SQLite temporário e novas senhas. Ele roda apenas em `127.0.0.1:8001`, com chat ligado e cadastros fechados, e não faz parte da imagem Docker. A demonstração não substitui a participação real da comunidade.

## Testes

No ambiente virtual e com `DJANGO_DEBUG=1`:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
TINIR_CHAT_ENABLED=0 python manage.py test
TINIR_CHAT_ENABLED=1 python manage.py test
```

Os testes verificam validação, permissões, publicação e filtros de oportunidades, bairros, registros de uso, consentimento e conversas. Usam dados fictícios em banco de teste isolado. A suíte também cobre agenda e conflitos: os testes de concorrência exigem PostgreSQL. O arquivo `compose.test.yaml` oferece um ambiente descartável separado da produção; consulte `docs/AGENDA.md`.

## Organização

| Caminho | Conteúdo |
| --- | --- |
| `config/` | Configurações, URLs e interface WSGI/ASGI |
| `market/` | Modelos, formulários, telas, administração e testes |
| `messaging/` | Chat, validação, moderação, retenção e testes |
| `templates/messaging/` e `static/messaging/` | Interface responsiva das conversas |
| `config/admin.py`, `templates/admin/` e `static/tinir_admin/` | Painel e menu lateral da administração |
| `market/migrations/` | Estrutura versionada do banco |
| `templates/market/` | Páginas do sistema |
| `static/market/` | CSS, marca, favicon e banner |
| `docs/` | Materiais acadêmicos e instruções |
| `deploy/` | Modelos de serviço, proxy e ambiente de produção |

## Identidade e evidências

Marca fornecida pelo autor em `nova_identidade.zip`. O banner da diarista é uma imagem ilustrativa gerada por IA, identificada na página. Não representa participante, depoimento ou comprovação da atividade. As evidências reais devem ser reunidas posteriormente, com acesso apropriado aos avaliadores.

Não versionar `.env`, senhas, banco de dados, logs, nomes/telefones de participantes ou links de redefinição de senha. O repositório não inclui esses registros. A página de privacidade contém pendências do piloto que devem ser concluídas antes da abertura ao público.

## Deploy na VPS

Use `Dockerfile` e `compose.yaml`, com aplicação e PostgreSQL em contêineres separados. O Apache do aaPanel mantém o HTTPS e o certificado existente. Siga o guia de deploy e o prompt do Codex; não copie o código Python para a raiz pública do domínio. Os registros abaixo documentam etapas do desenvolvimento. Para avaliar o projeto, use o guia do tutor acima.

<details>
<summary>Documentação técnica e histórico das atualizações</summary>

- [Instalação com Docker e aaPanel/Apache](docs/DEPLOY_AAPANEL.md)
- [Prompt pronto para o Codex realizar o deploy](docs/PROMPT_CODEX_DEPLOY.md)
- [Detalhes funcionais e operação do piloto](docs/OPERACAO.md)
- [Agenda online: uso e operação](docs/AGENDA.md)
- [Prompt para o Codex atualizar a VPS com a agenda](docs/PROMPT_CODEX_ATUALIZAR_AGENDA.md)
- [Verificação técnica da agenda](docs/VERIFICACAO_AGENDA.md)
- [Plano original da agenda](docs/PLANO_AGENDA.md)
- [Chat privado: uso, validação e operação](docs/CHAT.md)
- [Prompt para atualizar o chat na VPS](docs/PROMPT_CODEX_ATUALIZAR_CHAT.md)
- [Verificação técnica do chat](docs/VERIFICACAO_CHAT.md)
- [Cuidados para clientes e profissionais](docs/CUIDADOS.md)
- [Prompt para publicar a seção de cuidados na VPS](docs/PROMPT_CODEX_ATUALIZAR_CUIDADOS.md)
- [Correção e orientação sobre validação e aprovação de perfis](docs/CORRECAO_VALIDACAO.md)
- [Prompt para corrigir a validação e o acesso a perfis na VPS](docs/PROMPT_CODEX_CORRIGIR_VALIDACAO.md)
- [Prompt para publicar a administração de bairros na VPS](docs/PROMPT_CODEX_ATUALIZAR_BAIRROS.md)
- [Prompt para atualizar a data e o período das oportunidades na VPS](docs/PROMPT_CODEX_ATUALIZAR_OPORTUNIDADES.md)
- [Prompt para publicar a busca de oportunidades na VPS](docs/PROMPT_CODEX_PUBLICAR_LISTA_OPORTUNIDADES.md)
- [Prompt para publicar automaticamente oportunidades de clientes validados](docs/PROMPT_CODEX_PUBLICAR_OPORTUNIDADES_AUTOMATICAMENTE.md)
- [Prompt para corrigir botões no próprio perfil e agenda](docs/PROMPT_CODEX_CORRIGIR_BOTOES_PERFIL_AGENDA.md)
- [Prompt para publicar filtros de data e período](docs/PROMPT_CODEX_PUBLICAR_FILTROS_DISPONIBILIDADE.md)
- [Prompt para publicar o menu lateral da administração](docs/PROMPT_CODEX_ATUALIZAR_MENU_ADMIN.md)

</details>
