from datetime import timedelta
from importlib import import_module
from types import SimpleNamespace

from django.apps import apps
from django.contrib.auth.models import Permission
from django.db import connection
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from messaging.models import Block
from messaging.services import verify_participant

from .models import ModerationLog, Neighborhood, Opportunity, ProfessionalProfile, Service, User


class OpportunityListTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.customer = User.objects.create_user(
            phone="69999997104", full_name="Cliente reservado", role=User.Role.CLIENT,
            contact_verified_at=timezone.now(), pilot_verified_at=timezone.now(),
        )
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

    def test_moderation_requires_change_permission_even_for_direct_posts(self):
        staff = User.objects.create_user("69999997108", role=User.Role.ADMIN, full_name="Equipe", is_staff=True)
        perms = Permission.objects.filter(content_type__app_label="market")
        staff.user_permissions.add(perms.get(codename="view_opportunity"))
        self.client.force_login(staff)
        url = reverse("admin:market_opportunity_changelist")
        item = self.create_opportunity(status=Opportunity.Status.PENDING)
        logs = ModerationLog.objects.filter(resource_type="opportunity", resource_id=item.pk)
        page = self.client.get(url)
        for action in ("approve", "close"):
            self.assertNotContains(page, f'value="{action}"')
            self.client.post(url, {"action": action, "index": 0, "_selected_action": item.pk})
            item.refresh_from_db()
            self.assertEqual(item.status, Opportunity.Status.PENDING)
        self.assertFalse(logs.exists())

        staff.user_permissions.add(perms.get(codename="change_opportunity"))
        for action, status in (("approve", Opportunity.Status.APPROVED), ("close", Opportunity.Status.CLOSED)):
            self.client.post(url, {"action": action, "index": 0, "_selected_action": item.pk})
            item.refresh_from_db()
            self.assertEqual(item.status, status)
            self.assertTrue(logs.filter(admin=staff, action=action).exists())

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

    def test_date_and_period_filter_opportunities_independently_and_together(self):
        tomorrow = timezone.localdate() + timedelta(days=1)
        morning = self.create_opportunity(service_date=tomorrow)
        afternoon = self.create_opportunity(service_date=tomorrow, service_period="afternoon")
        today_request = self.create_opportunity(service_date=timezone.localdate())
        self.create_opportunity(service_date=None, service_period="", period="A combinar")
        self.client.force_login(self.pro)
        url = reverse("opportunities")
        for params, expected in [
            ({"date": tomorrow.isoformat()}, [morning, afternoon]),
            ({"period": "morning"}, [morning, today_request]),
            ({"date": tomorrow.isoformat(), "period": "afternoon"}, [afternoon]),
            ({"period": "invalid"}, []),
        ]:
            with self.subTest(params=params):
                response = self.client.get(url, params)
                self.assertCountEqual(response.context["opportunity_page"], expected)
        self.assertContains(self.client.get(url), "A combinar")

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

    @override_settings(TINIR_CHAT_ENABLED=False)
    def test_unvalidated_client_cannot_publish_even_when_chat_is_off(self):
        self.customer.pilot_verified_at = None
        self.customer.save(update_fields=["pilot_verified_at"])
        item = self.create_opportunity()
        self.client.force_login(self.customer)
        payload = {
            "service": self.service.pk, "neighborhood": self.area.pk, "description": "Limpeza",
            "service_date": timezone.localdate().isoformat(), "service_period": "both",
        }
        for url in (reverse("opportunity_create"), reverse("opportunity_edit", args=[item.pk])):
            self.assertRedirects(self.client.post(url, payload), reverse("pilot_verification"))
        self.assertEqual(Opportunity.objects.count(), 1)

    @override_settings(TINIR_CHAT_ENABLED=True)
    def test_validation_publishes_waiting_requests_and_revocation_hides_contact(self):
        admin = User.objects.create_superuser(phone="69999997107", full_name="Administrador fictício")
        verify_participant(admin, self.customer.pk, "", "Revogação de teste", revoke=True)
        waiting = self.create_opportunity(status=Opportunity.Status.PENDING, allow_contact=True)
        self.client.force_login(self.pro)
        urls = [
            reverse("opportunity_contact", args=[waiting.pk]),
            reverse("chat_start", args=["oportunidade", waiting.pk]),
        ]
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 404)
        verify_participant(admin, self.customer.pk, "known_contact", "Confirmação de teste")
        waiting.refresh_from_db()
        self.assertEqual(waiting.status, Opportunity.Status.APPROVED)
        self.assertIsNotNone(waiting.published_at)
        self.assertContains(self.client.get(reverse("opportunities")), urls[0])
        self.assertEqual(self.client.get(urls[0]).status_code, 302)
        self.assertEqual(self.client.get(urls[1]).status_code, 200)
        verify_participant(admin, self.customer.pk, "", "Revogação de teste", revoke=True)
        self.assertNotContains(self.client.get(reverse("opportunities")), self.service.name + "</h3>")
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_deployment_only_publishes_eligible_existing_requests(self):
        waiting = self.create_opportunity(status=Opportunity.Status.PENDING)
        unverified = User.objects.create_user(
            phone="69999997108", full_name="Cliente não confirmado", role=User.Role.CLIENT,
            contact_verified_at=timezone.now(),
        )
        other = [
            self.create_opportunity(status=Opportunity.Status.PENDING, client=unverified),
            self.create_opportunity(status=Opportunity.Status.PENDING, service_date=timezone.localdate() - timedelta(days=1)),
            self.create_opportunity(status=Opportunity.Status.PENDING, service_date=None, service_period="", period="A combinar"),
            self.create_opportunity(status=Opportunity.Status.REJECTED),
            self.create_opportunity(status=Opportunity.Status.CLOSED),
        ]
        migration = import_module("market.migrations.0006_publish_validated_opportunities")
        migration.publish_ready_requests(apps, SimpleNamespace(connection=connection))
        waiting.refresh_from_db()
        self.assertEqual(waiting.status, Opportunity.Status.APPROVED)
        self.assertIsNotNone(waiting.published_at)
        for item in other:
            expected = item.status
            item.refresh_from_db()
            self.assertEqual(item.status, expected)
        self.client.force_login(self.customer)
        rejected = other[-2]
        self.assertEqual(self.client.post(reverse("opportunity_edit", args=[rejected.pk])).status_code, 403)
