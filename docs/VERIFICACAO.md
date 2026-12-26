# Verificação do Tinir para a apresentação

## Ensaio de 26/12/2026

**Para demonstrar uma reserva, use o [ensaio local](../README.md#ensaio-da-live).** Ele cria contas e horários fictícios. Confira a faixa **Ensaio local** nas duas janelas antes de enviar uma mensagem ou solicitação.

Na consulta pública, [Faxina residencial no Setor 09](https://tinir.com.br/diaristas/?service=1&neighborhood=3) encontrou o perfil Profissional Teste. A [agenda](https://tinir.com.br/diaristas/1/agenda/) indicava revisão em 10/12 e nenhum horário livre nos filtros de manhã, tarde ou dia inteiro na janela de 30 dias. Confira novamente no dia. Se não houver resultados, peça aos participantes que expliquem o que entenderam e usem **Limpar filtros**.

| Verificação local | Resultado |
| --- | --- |
| PostgreSQL 16.16 | 99 de 99 testes passaram com `TINIR_CHAT_ENABLED=0` e novamente com `1`, incluindo oito testes de concorrência. A instalação limpa e duas execuções de `seed_catalog` resultaram em quatro serviços, sete bairros e zero usuários. |
| SQLite | 91 testes passaram e oito exclusivos de PostgreSQL foram ignorados em cada configuração do chat. |
| Chromium | Visitante (360 × 800), cliente (1366 × 768) e diarista (390 × 844) em sessões separadas. Busca, filtros, login com máscara, oportunidade, convite, aceite, resposta, reserva, confirmação e cancelamento funcionaram. As 38 verificações não apontaram erro de página, resposta HTTP de erro ou rolagem horizontal. O ensaio descartou o banco temporário ao encerrar. |
| Agenda | Uma manhã livre não apareceu como dia inteiro. A oportunidade não bloqueou agenda. O pedido pendente manteve a vaga na busca, a confirmação ocupou os dois períodos e o cancelamento os deixou bloqueados para revisão. |
| Regressões | Perfil e agenda ocultam ações incompatíveis com a conta. A troca de telefone retira as autorizações anteriores. O compartilhamento no chat exige aceite. Uma nova reserva não recupera mensagens vencidas sem denúncia pendente. Publicar e encerrar oportunidades pela administração exige permissão de alteração. |
| Instalação | Sem conflitos de dependências ou migrações pendentes. Coleta de 141 arquivos estáticos. Com HTTPS simulado, cinco páginas e o JavaScript versionado do chat responderam HTTP 200. |
| Apresentação | Seis slides HTML, navegação por teclado e 48 combinações de tela e slide em oito resoluções, de 320 × 680 a 1366 × 768. |

**Limites.** As 14 consultas ao domínio foram de leitura, sem login. A revisão não alterou a VPS nem validou a infraestrutura ou a gravação do Meet. O teste local de implantação com o valor de exemplo `DJANGO_HSTS_SECONDS=0` apontou W004. As mudanças de consentimento valem para novas alterações de cadastro; não houve revisão de dados preexistentes. Os testes com contas fictícias não comprovam aplicação na comunidade.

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
