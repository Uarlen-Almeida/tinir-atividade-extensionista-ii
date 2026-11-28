# Guia para tutores — Tinir

## O que está disponível

- Código da aplicação web em Python/Django, com identidade Tinir e slogan.
- Migrações do banco, catálogo inicial de bairros/serviços e testes automatizados.
- Apresentação, PRD e roteiro de aplicação em `docs/apresentacao`.
- Instruções de execução local no README e de implantação em `DEPLOY_AAPANEL.md`.

## Roteiro de avaliação funcional

1. Execute os comandos de instalação local do README e crie sua própria conta administrativa.
2. Abra a página inicial e confira a busca, a ajuda e o cadastro.
3. Cadastre uma conta fictícia como diarista e preencha serviços, bairros e disponibilidade. Use telefone de teste; não entre em contato com números fictícios.
4. Verifique que o perfil aguarda aprovação e não aparece na busca pública.
5. Na administração, aprove o perfil. Confirme que ele aparece nos filtros correspondentes.
6. Cadastre uma conta fictícia como cliente e crie um pedido. Verifique o estado de análise.
7. Aprove o pedido pela administração e consulte-o na área da diarista.
8. Confira os registros em **Eventos de uso**: usuário, ação, data e horário. São acessíveis somente à administração.
9. Use **Meus dados** para solicitar ocultação de um perfil e confirme a retirada imediata da busca.
10. Execute `python manage.py test` para os cenários de permissão e consentimento.

## Roteiro da agenda online

1. Com uma conta de profissional e perfil aprovado, abra Minha área → Minha agenda.
2. Informe manhã e tarde disponíveis para amanhã e ative a publicação em Configurações.
3. Em janela anônima, consulte a disponibilidade; confirme que os dados de clientes não aparecem.
4. Entre com uma conta fictícia de cliente e solicite dia inteiro. O pedido deve ficar aguardando confirmação.
5. Volte ao profissional, confirme e verifique os dois períodos ocupados.
6. Cancele pela conta do cliente. O profissional deve revisar a disponibilidade antes de liberar os períodos.
7. Registre um serviço combinado diretamente e teste copiar a disponibilidade semanal sem duplicar reservas.
8. Rode a suíte com PostgreSQL para executar também os testes simultâneos. Veja `AGENDA.md` e `VERIFICACAO_AGENDA.md`.

Esses cenários usam dados fictícios em ambiente de avaliação. Não envie mensagens aos telefones de teste.

## Roteiro do chat privado

Habilite `TINIR_CHAT_ENABLED=1` somente no ambiente de avaliação preparado e confirme manualmente as duas contas fictícias pelo admin. A aprovação do perfil permanece separada. Siga o roteiro de [CHAT.md](CHAT.md): convite, aceite, mensagens dos dois lados, número oculto, compartilhamento opcional, bloqueio, denúncia e acontecimentos da agenda. O teste automatizado completo usa PostgreSQL; veja [VERIFICACAO_CHAT.md](VERIFICACAO_CHAT.md).

Não há credenciais públicas. Use dados fictícios no teste local; na VPS, use apenas contas autorizadas e números controlados pelo responsável. Prints de conversas reais não devem ser publicados como demonstração.

## Materiais de apresentação

Os arquivos HTML podem ser lidos pelo código no GitHub. Para visualizar os slides localmente, na raiz do repositório execute `python -m http.server 8080` e abra `http://127.0.0.1:8080/docs/apresentacao/`. Isso serve apenas os documentos; execute o Django em uma segunda janela para testar os fluxos. Não exponha esse servidor de arquivos à internet.

## Situação das evidências

| Item | Situação |
| --- | --- |
| Código-fonte para consulta | Disponível neste repositório |
| Vídeo pessoal de desenvolvimento, até cinco minutos | Pendente de gravação pelo estudante |
| Implantação em tinir.com.br | Pendente de execução e verificação no servidor |
| Fotos, feedback e comprovação de uso pela comunidade | Coleta posterior, conforme informado pelo estudante |
| Relatório final e links das evidências | Concluir após a aplicação real |

Testes fictícios, imagem de IA e existência do código não substituem a comprovação da aplicação na comunidade. O repositório atende à consulta do material de desenvolvimento; os demais itens devem integrar a entrega acadêmica conforme o roteiro da disciplina.
