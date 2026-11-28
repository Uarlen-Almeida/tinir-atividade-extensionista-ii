from django.core.management.base import BaseCommand

from market.models import Neighborhood, Service


class Command(BaseCommand):
    help = "Cria apenas opções de serviços e bairros, sem perfis ou resultados fictícios."

    def handle(self, *args, **options):
        for name in ["Faxina residencial", "Faxina pesada", "Limpeza pós-obra", "Passadoria"]:
            Service.objects.get_or_create(name=name)
        for name in ["Centro", "Setor 02", "Setor 09", "Jardim Alvorada", "Jardim Europa", "Zona Sul", "Setor 10"]:
            Neighborhood.objects.get_or_create(name=name)
        self.stdout.write(self.style.SUCCESS("Catálogo criado ou atualizado; nenhum participante foi cadastrado."))

