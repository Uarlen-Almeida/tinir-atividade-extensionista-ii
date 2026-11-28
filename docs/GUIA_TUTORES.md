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

## Materiais de apresentação

Os arquivos HTML podem ser lidos pelo código no GitHub. Para visualizar os slides localmente, na raiz do repositório execute `python -m http.server 8080` e abra `http://127.0.0.1:8080/docs/apresentacao/`. Isso serve apenas os documentos; execute o Django em uma segunda janela para testar os fluxos. Não exponha esse servidor de arquivos à internet.

## Situação das evidências

| Item | Situação |
| --- | --- |
| Código-fonte para consulta | Disponível neste repositório |
| Vídeo pessoal de desenvolvimento, até cinco minutos | Pendente de gravação pelo estudante |
| Implantação em tinir.com.br | Django disponível em HTTPS. Inscrições fechadas até a revisão da política de privacidade. |
| Fotos, feedback e comprovação de uso pela comunidade | Coleta posterior, conforme informado pelo estudante |
| Relatório final e links das evidências | Concluir após a aplicação real |

Testes fictícios, imagem de IA e existência do código não substituem a comprovação da aplicação na comunidade. O repositório atende à consulta do material de desenvolvimento; os demais itens devem integrar a entrega acadêmica conforme o roteiro da disciplina.
