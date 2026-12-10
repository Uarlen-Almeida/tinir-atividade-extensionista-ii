from datetime import timedelta

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from messaging.models import Block

from .models import Neighborhood, Opportunity, ProfessionalProfile, Service, User


class OpportunityListTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.customer = User.objects.create_user(phone="69999997104", full_name="Cliente reservado", role=User.Role.CLIENT)
        cls.pro = User.objects.create_user(phone="69999997105", full_name="Profissional fictício", role=User.Role.PROFESSIONAL)
        cls.profile = ProfessionalProfile.objects.create(
            user=cls.pro, display_name="Perfil fictício", status=ProfessionalProfile.Status.APPROVED, publish_profile=True,
        )
        cls.service = Service.objects.create(name="Limpeza detalhada")
        cls.area = Neighborhood.objects.create(name="Bairro da oportunidade")

    def create_opportunity(self, **overrides):
        return Opportunity.objects.create(**{
            "client": self.customer, "service": self.service, "neighborhood": self.area,
            "service_date": timezone.localdate(), "service_period": Opportunity.ServicePeriod.MORNING,
            "description": "Descrição reservada", "status": Opportunity.Status.APPROVED, **overrides,
        })

    def test_menu_and_access_use_existing_profile_rules(self):
        self.create_opportunity()
        url = reverse("opportunities")
        response = self.client.get(url)
        self.assertContains(response, f'href="{url}" aria-current="page">Encontrar oportunidade')
        self.assertContains(response, f'{reverse("login")}?next={url}')
        self.assertNotContains(response, self.service.name)
        self.client.force_login(self.customer)
        response = self.client.get(url)
        self.assertContains(response, reverse("opportunity_create"))
        self.assertNotContains(response, self.service.name)
        self.client.force_login(self.pro)
        self.profile.publish_profile = False
        self.profile.save(update_fields=["publish_profile"])
        response = self.client.get(url)
        self.assertContains(response, "Seu perfil precisa estar aprovado e publicado")
        self.assertNotContains(response, self.service.name)
        self.profile.publish_profile = True
        self.profile.status = ProfessionalProfile.Status.PENDING
        self.profile.save(update_fields=["publish_profile", "status"])
        self.assertNotContains(self.client.get(url), self.service.name)

    @override_settings(TINIR_CHAT_ENABLED=True)
    def test_listing_shows_moderated_current_requests_and_respects_contact_permissions(self):
        latest = self.create_opportunity(allow_contact=True)
        legacy = self.create_opportunity(service_date=None, service_period="", period="Próxima semana")
        excluded = [
            self.create_opportunity(status=Opportunity.Status.PENDING),
            self.create_opportunity(status=Opportunity.Status.CLOSED),
            self.create_opportunity(service_date=timezone.localdate() - timedelta(days=1)),
            self.create_opportunity(client=User.objects.create_user(
                phone="69999997106", full_name="Cliente inativo", role=User.Role.CLIENT, is_active=False,
            )),
        ]
        self.client.force_login(self.pro)
        response = self.client.get(reverse("opportunities"))
        self.assertCountEqual(response.context["opportunity_page"], [latest, legacy])
        self.assertContains(response, f"{latest.service_date:%d/%m/%Y}")
        self.assertContains(response, "Manhã")
        self.assertContains(response, "Próxima semana")
        self.assertContains(response, reverse("chat_start", args=["oportunidade", latest.pk]))
        self.assertContains(response, reverse("opportunity_contact", args=[latest.pk]))
        for item in [legacy, *excluded]:
            self.assertNotContains(response, reverse("opportunity_contact", args=[item.pk]))
        self.assertNotContains(response, self.customer.full_name)
        self.assertNotContains(response, self.customer.phone)
        self.assertNotContains(response, "Descrição reservada")

    def test_filters_and_pagination_keep_the_selected_bairro(self):
        other_area = Neighborhood.objects.create(name="Outro bairro vistoso")
        other_service = Service.objects.create(name="Outro serviço")
        self.create_opportunity(neighborhood=other_area)
        self.create_opportunity(service=other_service)
        for _ in range(13):
            self.create_opportunity()
        self.client.force_login(self.pro)
        params = {"service": self.service.pk, "neighborhood": self.area.pk}
        response = self.client.get(reverse("opportunities"), params)
        self.assertEqual(response.context["opportunity_page"].paginator.count, 13)
        self.assertContains(response, "Página 1 de 2")
        self.assertContains(response, f'?service={self.service.pk}&amp;neighborhood={self.area.pk}&amp;page=2')
        self.assertNotContains(response, "Outro bairro vistoso</span>")
        response = self.client.get(reverse("opportunities"), {**params, "page": 2})
        self.assertEqual(len(response.context["opportunity_page"]), 1)

    def test_block_in_either_direction_hides_the_request_in_both_lists(self):
        item = self.create_opportunity(allow_contact=True)
        contact = reverse("opportunity_contact", args=[item.pk])
        self.client.force_login(self.pro)
        urls = [reverse("opportunities"), reverse("dashboard")]
        for url in urls:
            self.assertContains(self.client.get(url), contact)
        for blocker, blocked in [(self.pro, self.customer), (self.customer, self.pro)]:
            with self.subTest(blocker=blocker):
                block = Block.objects.create(blocker=blocker, blocked=blocked)
                for url in urls:
                    self.assertNotContains(self.client.get(url), contact)
                block.delete()
