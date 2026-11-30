"""Regression coverage for the validation form and profile moderation permissions."""
from django.contrib import admin
from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from messaging.models import Audit
from messaging.services import verify_participant
from .models import ModerationLog, Neighborhood, ProfessionalProfile, Service, User


class AdminValidationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.operator = User.objects.create_user(
            phone="69999997001", full_name="Operador fictício", role=User.Role.ADMIN, is_staff=True,
        )
        cls.operator.user_permissions.add(*Permission.objects.filter(
            content_type__app_label="market", codename__in=["view_user", "validate_participant"],
        ))
        cls.pro = User.objects.create_user(
            phone="69999997002", full_name="Profissional fictício", role=User.Role.PROFESSIONAL,
            contact_verified_at=timezone.now(), pilot_verified_at=timezone.now(),
        )
        cls.profile = ProfessionalProfile.objects.create(
            user=cls.pro, display_name="Perfil fictício", status=ProfessionalProfile.Status.APPROVED,
            publish_profile=True, publish_phone=False, agenda_public=True,
        )
        cls.service = Service.objects.create(name="Serviço fictício")
        cls.area = Neighborhood.objects.create(name="Bairro fictício")
        cls.profile.services.add(cls.service)
        cls.profile.neighborhoods.add(cls.area)

    def validation_url(self, user=None, revoke=False):
        return reverse("admin:market_user_revoke" if revoke else "admin:market_user_validate", args=[(user or self.pro).pk])

    def validation_data(self):
        return {"method": "known_contact", "reason": "Confirmação fictícia no teste", "confirmed": "on"}

    def test_administrative_account_has_no_validation_link_or_form(self):
        self.client.force_login(self.operator)
        listing = self.client.get(reverse("admin:market_user_changelist"))
        self.assertContains(listing, "Conta administrativa: validação de participante não se aplica.")
        self.assertNotContains(listing, f'href="{self.validation_url(self.operator)}"')
        for revoke in (False, True):
            for method in ("get", "post"):
                with self.subTest(revoke=revoke, method=method):
                    response = getattr(self.client, method)(self.validation_url(self.operator, revoke), self.validation_data() if method == "post" else {})
                    self.assertContains(response, "Esta é uma conta administrativa", status_code=403)
                    self.assertNotContains(response, 'name="reason"', status_code=403)
        self.operator.refresh_from_db()
        self.assertFalse(self.operator.pilot_ready)
        self.assertFalse(Audit.objects.exists())

    def test_self_validation_is_explained_and_remains_blocked_in_service(self):
        self.pro.is_staff = True
        self.pro.save(update_fields=["is_staff"])
        self.pro.user_permissions.add(*self.operator.user_permissions.all())
        before = self.pro.pilot_verified_at
        self.client.force_login(self.pro)
        for revoke in (False, True):
            response = self.client.post(self.validation_url(self.pro, revoke), self.validation_data())
            self.assertContains(response, "Você não pode validar ou revogar a validação da própria conta", status_code=403)
            self.assertNotContains(response, 'name="reason"', status_code=403)
            with self.assertRaises(PermissionDenied):
                verify_participant(self.pro, self.pro.pk, "known_contact", "Teste", revoke=revoke)
        self.pro.refresh_from_db()
        self.assertEqual(self.pro.pilot_verified_at, before)
        self.assertFalse(Audit.objects.exists())

    def test_staff_without_validation_permission_cannot_get_or_post(self):
        self.operator.user_permissions.remove(Permission.objects.get(content_type__app_label="market", codename="validate_participant"))
        self.client.force_login(self.operator)
        for method in ("get", "post"):
            response = getattr(self.client, method)(self.validation_url(), self.validation_data() if method == "post" else {})
            self.assertEqual(response.status_code, 403)
        self.assertFalse(Audit.objects.exists())

    def test_validation_does_not_approve_profile_and_points_to_correct_review(self):
        self.profile.status = ProfessionalProfile.Status.PENDING
        self.profile.save(update_fields=["status"])
        self.operator.user_permissions.add(Permission.objects.get(content_type__app_label="market", codename="view_professionalprofile"))
        self.client.force_login(self.operator)
        page = self.client.get(self.validation_url())
        self.assertContains(page, reverse("admin:market_professionalprofile_change", args=[self.profile.pk]))
        self.assertContains(page, "Em análise")
        response = self.client.post(self.validation_url(), self.validation_data(), follow=True)
        self.assertContains(response, "O perfil profissional continua em análise")
        self.profile.refresh_from_db()
        self.pro.refresh_from_db()
        self.assertTrue(self.pro.pilot_ready)
        self.assertEqual(self.profile.status, ProfessionalProfile.Status.PENDING)
        self.assertTrue(Audit.objects.filter(actor=self.operator, subject_id=self.pro.pk, action="participant_verified").exists())

    def test_missing_profile_access_has_explanation_and_no_broken_link(self):
        self.client.force_login(self.operator)
        page = self.client.get(self.validation_url())
        self.assertContains(page, "conferir as permissões específicas")
        self.assertNotContains(page, reverse("admin:market_professionalprofile_change", args=[self.profile.pk]))
        self.assertEqual(self.client.get(reverse("admin:market_professionalprofile_changelist")).status_code, 403)

    def test_view_only_profile_access_cannot_approve_or_hide_through_actions(self):
        self.operator.user_permissions.add(Permission.objects.get(content_type__app_label="market", codename="view_professionalprofile"))
        self.client.force_login(self.operator)
        url = reverse("admin:market_professionalprofile_changelist")
        self.assertEqual(self.client.get(url).status_code, 200)
        request = RequestFactory().post(url)
        request.user = User.objects.get(pk=self.operator.pk)
        model_admin = admin.site._registry[ProfessionalProfile]
        for action in ("approve", "hide"):
            self.assertNotIn(action, model_admin.get_actions(request))
            self.client.post(url, {"action": action, "index": "0", "_selected_action": str(self.profile.pk)})
            with self.assertRaises(PermissionDenied):
                getattr(model_admin, action)(request, ProfessionalProfile.objects.filter(pk=self.profile.pk))
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.status, ProfessionalProfile.Status.APPROVED)
        self.assertFalse(ModerationLog.objects.exists())

    def test_view_only_user_access_cannot_issue_password_reset_links(self):
        self.client.force_login(self.operator)
        url = reverse("admin:market_user_changelist")
        response = self.client.post(url, {"action": "issue_reset_link", "index": "0", "_selected_action": str(self.pro.pk)})
        self.assertNotContains(response, "/redefinir-senha/")
        request = RequestFactory().post(url)
        request.user = User.objects.get(pk=self.operator.pk)
        model_admin = admin.site._registry[User]
        self.assertNotIn("issue_reset_link", model_admin.get_actions(request))
        with self.assertRaises(PermissionDenied):
            model_admin.issue_reset_link(request, User.objects.filter(pk=self.pro.pk))

    def test_profile_edit_requires_moderation_but_keeps_contact_validation_and_privacy(self):
        before = self.pro.pilot_verified_at
        self.client.force_login(self.pro)
        result = self.client.post(reverse("profile_edit"), {
            "display_name": "Apresentação atualizada", "description": "Limpeza residencial",
            "services": [self.service.pk], "neighborhoods": [self.area.pk],
            "availability": "Manhã", "publish_profile": "on",
        })
        self.assertRedirects(result, reverse("dashboard"))
        self.profile.refresh_from_db()
        self.pro.refresh_from_db()
        self.assertEqual(self.profile.status, ProfessionalProfile.Status.PENDING)
        self.assertEqual(self.pro.pilot_verified_at, before)
        self.assertTrue(self.pro.pilot_ready)
        self.operator.user_permissions.add(*Permission.objects.filter(
            content_type__app_label="market", codename__in=["view_professionalprofile", "change_professionalprofile"],
        ))
        self.client.force_login(self.operator)
        response = self.client.post(reverse("admin:market_professionalprofile_changelist"), {
            "action": "approve", "index": "0", "_selected_action": str(self.profile.pk),
        })
        self.assertEqual(response.status_code, 302)
        self.profile.refresh_from_db()
        self.pro.refresh_from_db()
        self.assertEqual(self.profile.status, ProfessionalProfile.Status.APPROVED)
        self.assertTrue(self.profile.public)
        self.assertFalse(self.profile.publish_phone)
        self.assertTrue(self.profile.agenda_public)
        self.assertEqual(self.pro.pilot_verified_at, before)
        self.assertTrue(ModerationLog.objects.filter(admin=self.operator, resource_type="profile", resource_id=self.profile.pk, action="approve").exists())
