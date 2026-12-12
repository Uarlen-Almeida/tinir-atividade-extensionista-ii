# Verificação do Tinir para a apresentação

## Revisão de 12/12/2026

Código avaliado: [`422cd0b`](https://github.com/Uarlen-Almeida/tinir-atividade-extensionista-ii/commit/422cd0b0a533c43a0a8aacc347f40b66bf64ffc9). A revisão seguinte dos materiais de apresentação não altera as regras da aplicação.

| Escopo | Resultado observado |
| --- | --- |
| Repositório | GitHub público, branch `main`. A árvore do código conferiu com a cópia local. Não havia banco, dump, arquivo `.env` real ou log entre os arquivos rastreados na revisão. Os dados dos testes são fictícios. |
| PostgreSQL temporário | **83 testes passaram**, sem casos ignorados, incluindo concorrência da agenda, filtros, publicação de oportunidades, autorização e chat. |
| Migrações | Atualização com perfis de teste desde `market.0001`: preservou as escolhas de visibilidade, manteve a agenda privada por padrão e não validou contas automaticamente. `makemigrations --check --dry-run` não detectou diferenças de modelo. |
| Instalação limpa com SQLite | Migração e catálogo inicial: quatro serviços, sete bairros e nenhuma conta. Início, busca, oportunidades, ajuda, cuidados, privacidade, entrada e cadastro responderam HTTP 200 localmente. `manage.py check` e `pip check` sem problemas. |
| Site sem login | A busca por Faxina residencial no Setor 09 abriu o perfil de teste. A agenda pública encontrou os dois períodos ao filtrar uma data futura por **Dia inteiro**. Oportunidades solicitou entrada como profissional. Cuidados e Privacidade abriram. |

**Limites.** A conferência no domínio foi pública e sem envio de formulários de cadastro, reserva ou conversa. Os testes dos fluxos autenticados rodaram em ambiente isolado. Não houve inspeção da infraestrutura ou do banco de produção. Disponibilidade e perfis podem mudar.

**Antes do encontro:** ensaiar as duas sessões, conferir uma data que ainda seja futura e comunicar o canal de suporte. Verificar previamente a forma de comprovação da aplicação e as autorizações. A consulta anônima não gera um evento identificado no nome do convidado.

[Guia de avaliação](GUIA_TUTORES.md) · [Roteiro do encontro](apresentacao/Roteiro_Meet_Tinir.pdf)

## Registro histórico de 28/11/2026

- Código base recuperado da versão do Tinir com nova identidade e banner, commit `157f59c19f931784ff061d1917c0444966f97955`.
- Aplicação Django preservada e organizada na raiz para instalação convencional e Docker.
- Python 3.12, Django 5.2.19; dependências utilizadas registradas em `requirements.lock`.
- `manage.py check`: sem problemas.
- `manage.py makemigrations --check --dry-run`: nenhuma alteração pendente.
- `manage.py test`: **8 testes aprovados** com banco temporário.
- `collectstatic`: concluído em configuração de produção, sem banco de produção conectado.
- `pip check`: nenhuma dependência incompatível.
- Compose: YAML analisado; bind de loopback, volume persistente e ausência de porta pública do banco conferidos.
- Docker indisponível no ambiente de preparação: build e execução dos contêineres devem ser validados na VPS antes de concluir o deploy.
- VPS, DNS, certificado e disponibilidade de tinir.com.br não foram alterados nem testados nesta entrega.

A verificação técnica não comprova aplicação na comunidade. Fotos e retorno dos participantes permanecem para coleta posterior.
