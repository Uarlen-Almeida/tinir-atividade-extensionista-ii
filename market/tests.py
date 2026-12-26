from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Neighborhood, Opportunity, ProfessionalProfile, Service, UsageEvent


User = get_user_model()


class MarketplaceFlowsTests(TestCase):
    def setUp(self):
        self.service = Service.objects.create(name="Faxina residencial")
        self.area = Neighborhood.objects.create(name="Setor 09")
        self.pro = User.objects.create_user(phone="(69) 99999-0001", password="TesteSeguro123!", full_name="Profissional Teste", role=User.Role.PROFESSIONAL)
        self.client_user = User.objects.create_user(
            phone="(69) 99999-0002", password="TesteSeguro123!", full_name="Cliente Teste", role=User.Role.CLIENT,
            contact_verified_at=timezone.now(), pilot_verified_at=timezone.now(),
        )
        self.other_client = User.objects.create_user(phone="(69) 99999-0003", password="TesteSeguro123!", full_name="Outro Cliente", role=User.Role.CLIENT)
        self.profile = ProfessionalProfile.objects.create(user=self.pro, display_name="Profissional Teste", publish_phone=True)
        self.profile.services.add(self.service)
        self.profile.neighborhoods.add(self.area)

    def test_profile_is_public_only_after_approval(self):
        listing = self.client.get(reverse("profiles"))
        self.assertNotContains(listing, "Profissional Teste")
        self.assertEqual(self.client.get(reverse("profile_detail", args=[self.profile.pk])).status_code, 404)
        self.profile.status = ProfessionalProfile.Status.APPROVED
        self.profile.save()
        self.assertContains(self.client.get(reverse("profiles") + f"?service={self.service.pk}&neighborhood={self.area.pk}"), "Profissional Teste")
        wrong_area = Neighborhood.objects.create(name="Outro bairro")
        self.assertNotContains(self.client.get(reverse("profiles") + f"?neighborhood={wrong_area.pk}"), "Profissional Teste")

    def test_contact_requires_profile_consent_and_records_authenticated_click(self):
        self.profile.status = ProfessionalProfile.Status.APPROVED
        self.profile.save()
        self.client.force_login(self.client_user)
        response = self.client.get(reverse("professional_contact", args=[self.profile.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith("https://wa.me/5569999990001?text="))
        self.assertTrue(UsageEvent.objects.filter(user=self.client_user, action="contato_whatsapp_clicado").exists())
        self.profile.publish_phone = False
        self.profile.save()
        self.assertEqual(self.client.get(reverse("professional_contact", args=[self.profile.pk])).status_code, 404)

    def test_opportunity_publishes_directly_and_other_client_cannot_edit_or_close(self):
        day = timezone.localdate() + timedelta(days=1)
        self.client.force_login(self.client_user)
        response = self.client.post(reverse("opportunity_create"), {
            "service": self.service.pk, "neighborhood": self.area.pk,
            "service_date": day.isoformat(), "service_period": "both", "description": "Limpeza de escritório",
            "allow_contact": "on",
        })
        self.assertEqual(response.status_code, 302)
        item = Opportunity.objects.get()
        self.assertEqual(item.status, Opportunity.Status.APPROVED)
        self.assertIsNotNone(item.published_at)
        self.assertEqual(item.service_date, day)
        self.assertEqual(item.service_period, Opportunity.ServicePeriod.BOTH)
        self.assertContains(self.client.get(reverse("dashboard")), f"{day:%d/%m/%Y} · Dia inteiro")
        self.client.force_login(self.other_client)
        self.assertEqual(self.client.get(reverse("opportunity_edit", args=[item.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("opportunity_close", args=[item.pk])).status_code, 404)
        self.assertEqual(Opportunity.objects.get(pk=item.pk).status, Opportunity.Status.APPROVED)

    def test_only_approved_professional_can_contact_opportunity(self):
        item = Opportunity.objects.create(
            client=self.client_user, service=self.service, neighborhood=self.area,
            period="Terça", description="Faxina comum", status=Opportunity.Status.APPROVED,
            allow_contact=True,
        )
        self.client.force_login(self.pro)
        self.assertEqual(self.client.get(reverse("opportunity_contact", args=[item.pk])).status_code, 403)
        self.profile.status = ProfessionalProfile.Status.APPROVED
        self.profile.save()
        response = self.client.get(reverse("opportunity_contact", args=[item.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith("https://wa.me/5569999990002?text="))

    def test_registration_records_real_user_login_with_name_and_time(self):
        response = self.client.post(reverse("register"), {
            "full_name": "Participante de Teste", "phone": "(69) 99999-0004", "role": User.Role.CLIENT,
            "password1": "SenhaComplexa123!", "password2": "SenhaComplexa123!", "accepted_privacy": "on",
        })
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(phone="+5569999990004")
        self.assertEqual(user.full_name, "Participante de Teste")
        self.assertIsNotNone(user.accepted_privacy_at)
        self.assertTrue(UsageEvent.objects.filter(user=user, action="login", occurred_at__isnull=False).exists())

    def test_login_accepts_formatted_phone_from_registration(self):
        url = reverse("login")
        phone = "+55 (69) 99999-0002"
        field = self.client.get(url).context["form"]["username"].field
        self.assertGreaterEqual(int(field.widget.attrs["maxlength"]), len(phone))
        response = self.client.post(url, {"username": phone, "password": "TesteSeguro123!"})
        self.assertRedirects(response, reverse("dashboard"))
        self.assertEqual(self.client.session["_auth_user_id"], str(self.client_user.pk))

    @override_settings(TINIR_REGISTRATION_OPEN=False)
    def test_closed_registration_does_not_collect_or_save_data(self):
        url = reverse("register")
        response = self.client.get(url)
        self.assertContains(response, "Inscrições ainda fechadas")
        self.assertNotContains(response, 'name="phone"')
        total = User.objects.count()
        self.assertEqual(self.client.post(url).status_code, 403)
        self.assertEqual(User.objects.count(), total)

    def test_registration_cannot_choose_admin_role(self):
        response = self.client.post(reverse("register"), {
            "full_name": "Pessoa Teste", "phone": "(69) 99999-0005", "role": User.Role.ADMIN,
            "password1": "SenhaComplexa123!", "password2": "SenhaComplexa123!", "accepted_privacy": "on",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(phone="+5569999990005").exists())

    def test_professional_can_hide_profile_immediately(self):
        self.profile.status = ProfessionalProfile.Status.APPROVED
        self.profile.save()
        self.client.force_login(self.pro)
        response = self.client.post(reverse("privacy_request"), {"kind": "hide", "detail": "Pausar meu perfil"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get(reverse("profile_detail", args=[self.profile.pk])).status_code, 404)

    def test_opportunity_description_rejects_full_address(self):
        self.client.force_login(self.client_user)
        response = self.client.post(reverse("opportunity_create"), {
            "service": self.service.pk, "neighborhood": self.area.pk,
            "service_date": timezone.localdate().isoformat(), "service_period": "morning",
            "description": "Rua Exemplo 123, limpeza de escritório",
            "allow_contact": "on",
        })
        self.assertContains(response, "Não inclua endereço completo")
        self.assertFalse(Opportunity.objects.exists())

    def test_opportunity_requires_valid_date_and_period(self):
        self.client.force_login(self.client_user)
        url = reverse("opportunity_create")
        data = {"service": self.service.pk, "neighborhood": self.area.pk, "description": "Faxina comum"}
        page = self.client.get(url)
        self.assertContains(page, 'type="date"')
        self.assertNotContains(page, 'name="period"')
        self.assertContains(page, '<option value="morning">Manhã</option>', html=True)
        self.assertContains(page, '<option value="afternoon">Tarde</option>', html=True)
        self.assertContains(page, '<option value="both">Dia inteiro</option>', html=True)
        for day, period, fields in [
            ("", "", {"service_date", "service_period"}),
            ("amanhã", "morning", {"service_date"}),
            ((timezone.localdate() - timedelta(days=1)).isoformat(), "morning", {"service_date"}),
            (timezone.localdate().isoformat(), "Qualquer horário", {"service_period"}),
        ]:
            with self.subTest(day=day, period=period):
                result = self.client.post(url, {**data, "service_date": day, "service_period": period})
                self.assertEqual(set(result.context["form"].errors), fields)
        self.assertFalse(Opportunity.objects.exists())

    def test_legacy_opportunity_keeps_text_and_can_be_updated_to_structured_schedule(self):
        item = Opportunity.objects.create(client=self.client_user, service=self.service, neighborhood=self.area,
                                          period="Próxima semana", description="Faxina comum", status=Opportunity.Status.APPROVED)
        url = reverse("opportunity_edit", args=[item.pk])
        self.client.force_login(self.client_user)
        self.assertContains(self.client.get(reverse("dashboard")), "Próxima semana")
        self.assertContains(self.client.get(url), "Prazo informado antes: Próxima semana")
        day = timezone.localdate()
        self.assertRedirects(self.client.post(url, {
            "service": self.service.pk, "neighborhood": self.area.pk, "description": "Faxina comum",
            "service_date": day.isoformat(), "service_period": "afternoon",
        }), reverse("dashboard"))
        item.refresh_from_db()
        self.assertEqual(item.period, "Próxima semana")
        self.assertEqual(item.status, Opportunity.Status.APPROVED)
        self.assertContains(self.client.get(url), f'value="{day.isoformat()}"')
        self.profile.status = ProfessionalProfile.Status.APPROVED
        self.profile.save(update_fields=["status"])
        self.client.force_login(self.pro)
        self.assertContains(self.client.get(reverse("dashboard")), f"{day:%d/%m/%Y} · Tarde")

    def test_opportunity_schedule_requires_date_and_valid_period_together(self):
        for data in (
            {"service_period": "both"},
            {"service_date": timezone.localdate()},
            {"service_date": timezone.localdate(), "service_period": "noite"},
        ):
            with self.subTest(data=data), self.assertRaises(IntegrityError), transaction.atomic():
                Opportunity.objects.create(client=self.client_user, service=self.service, neighborhood=self.area,
                                           description="Faxina comum", **data)

