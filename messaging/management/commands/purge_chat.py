from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from messaging.models import Audit, Conversation


class Command(BaseCommand):
    help = "Remove conversas expiradas, preservando denúncias pendentes. Sem --execute, apenas conta."

    def add_arguments(self, parser):
        parser.add_argument("--execute", action="store_true")
        parser.add_argument("--limit", type=int, default=100)

    def handle(self, *args, **options):
        limit = options["limit"]
        if not 1 <= limit <= 500:
            raise CommandError("--limit deve estar entre 1 e 500")
        qs = Conversation.objects.filter(retain_until__lte=timezone.now()).exclude(reports__resolved_at__isnull=True, reports__pk__isnull=False)
        if not options["execute"]:
            self.stdout.write(f"Prévia: {qs.count()} conversas expiradas elegíveis. Nenhum conteúdo foi removido.")
            return
        removed = 0
        for pk in list(qs.order_by("retain_until").values_list("pk", flat=True)[:limit]):
            with transaction.atomic():
                c = Conversation.objects.select_for_update().filter(pk=pk).first()
                if not c or c.retain_until > timezone.now() or c.reports.filter(resolved_at__isnull=True).exists():
                    continue
                c.delete()
                Audit.objects.create(actor=None, action="expired_conversation_removed", conversation_id=pk)
                removed += 1
        self.stdout.write(f"{removed} conversas expiradas removidas. Contas e agendamentos preservados.")
