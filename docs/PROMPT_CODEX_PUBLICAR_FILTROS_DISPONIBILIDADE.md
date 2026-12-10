# Prompt para o Codex — filtros de data e período no Tinir

Atualize o Tinir na VPS com os filtros de disponibilidade da branch `main` de https://github.com/Uarlen-Almeida/tinir-atividade-extensionista-ii. Os filtros são opcionais e aparecem em **Encontrar diarista**, **Encontrar oportunidade** e na agenda pública do profissional.

1. Confira o SHA atual da VPS, o SHA alvo e as diferenças do checkout. Preserve configurações, alterações locais, a imagem anterior e os demais sites. Confira a saúde e os nomes efetivos do Compose; a última configuração conhecida era `/opt/tinir/app`, projeto `tinir_extensionista` e serviço `app`.
2. Esta alteração não cria migrações. Se ainda faltar a migração anterior de publicação automática de oportunidades, siga [o prompt daquela atualização](PROMPT_CODEX_PUBLICAR_OPORTUNIDADES_AUTOMATICAMENTE.md) para backup e migração. Com o banco atualizado e os caminhos conferidos, em `/opt/tinir/app`:

   ```bash
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml build app
   docker compose --env-file .env -p tinir_extensionista -f compose.yaml up -d --no-deps --no-build --pull never --wait app
   ```

3. Confira as três telas por HTTPS. Na busca de diaristas, filtros de data ou período consultam agendas públicas e excluem períodos ocupados; **Dia inteiro** exige manhã e tarde livres na mesma data. A agenda pública abre com os filtros aplicados pelo botão **Ver disponibilidade**. Na busca de oportunidades, o período é comparado com o que o cliente solicitou. Sem filtro, a agenda mantém a navegação semanal e oportunidades antigas sem data continuam aparecendo quando elegíveis. Não altere disponibilidades, pedidos ou reservas reais para testar; se necessário, execute `python manage.py test market.test_agenda market.test_opportunity_list --noinput` em banco descartável.
4. Informe SHA, ações realizadas e saúde do Tinir e dos demais sites. Se necessário, recoloque só a imagem anterior do app. Preserve o banco, os volumes, certificados, Apache e aaPanel; não derrube o Compose inteiro nem reinicie a VPS.
