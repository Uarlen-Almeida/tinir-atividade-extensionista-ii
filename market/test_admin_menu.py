"""Navigation, permissions and shortcuts on the staff home page."""
from django.contrib.admin.models import ADDITION, LogEntry
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from messaging.models import Conversation, Message, Report
from .models import Neighborhood, User


class AdminMenuTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = User.objects.create_user(
            phone="69999993901", full_name="Operadora", role=User.Role.ADMIN, is_staff=True,
        )
        cls.other = User.objects.create_user(
            phone="69999993902", full_name="Outro operador", role=User.Role.ADMIN, is_staff=True,
        )

    def setUp(self):
        self.client.force_login(self.staff)

    def grant(self, app, codename):
        self.staff.user_permissions.add(Permission.objects.get(
            content_type__app_label=app, codename=codename,
        ))

    def test_view_only_shortcut_matches_filtered_records_and_hides_add(self):
        self.grant("market", "view_neighborhood")
        active = Neighborhood.objects.create(name="Bairro ativo")
        Neighborhood.objects.create(name="Bairro inativo", active=False)
        page = self.client.get(reverse("admin:index"))
        self.assertContains(page, reverse("admin:market_neighborhood_changelist"))
        self.assertNotContains(page, reverse("admin:market_neighborhood_add"))
        self.assertNotContains(page, reverse("admin:market_user_changelist"))
        self.assertNotContains(page, "Moderação")
        card, = page.context["cards"]
        self.assertEqual(card["count"], 1)
        listing = self.client.get(card["url"])
        self.assertEqual(list(listing.context["cl"].result_list), [active])
        self.assertContains(listing, 'aria-current="page"', count=1)

    def test_add_only_permission_links_to_form_without_revealing_counts(self):
        self.grant("market", "add_neighborhood")
        page = self.client.get(reverse("admin:index"))
        self.assertContains(page, reverse("admin:market_neighborhood_add"))
        self.assertNotContains(page, 'href="{}"'.format(reverse("admin:market_neighborhood_changelist")))
        self.assertNotContains(page, "Bairros ativos")
        self.assertEqual(self.client.get(reverse("admin:market_neighborhood_changelist")).status_code, 403)

    def test_history_is_personal_and_respects_current_permissions(self):
        self.grant("market", "view_neighborhood")
        for operator, model, label in (
            (self.staff, Neighborhood, "Minha inclusão"),
            (self.other, Neighborhood, "Inclusão alheia"),
            (self.staff, User, "Conta restrita"),
        ):
            LogEntry.objects.create(
                user=operator, content_type=ContentType.objects.get_for_model(model),
                object_id="1", object_repr=label, action_flag=ADDITION,
            )
        page = self.client.get(reverse("admin:index"))
        self.assertContains(page, "Minha inclusão")
        self.assertNotContains(page, "Inclusão alheia")
        self.assertNotContains(page, "Conta restrita")
        self.staff.user_permissions.clear()
        page = self.client.get(reverse("admin:index"))
        self.assertNotContains(page, "Minha inclusão")
        self.assertNotContains(page, "Cadastros")

    def test_report_shortcut_requires_review_permission_and_lists_only_open_reports(self):
        self.grant("messaging", "view_report")
        page = self.client.get(reverse("admin:index"))
        self.assertNotContains(page, reverse("admin:messaging_report_changelist"))
        self.grant("messaging", "review_report")
        client = User.objects.create_user(phone="69999993903", full_name="Cliente", role=User.Role.CLIENT)
        pro = User.objects.create_user(phone="69999993904", full_name="Profissional", role=User.Role.PROFESSIONAL)
        conversation = Conversation.objects.create(
            client=client, professional=pro, initiated_by=client, retain_until=timezone.now(),
        )
        for sequence, resolved_at in enumerate((timezone.now(), None), start=1):
            message = Message.objects.create(
                conversation=conversation, sender=pro, sequence=sequence, body="Texto privado",
            )
            Report.objects.create(
                conversation=conversation, reporter=client, message=message,
                reason=Report.Reason.OTHER, resolved_at=resolved_at,
            )
        page = self.client.get(reverse("admin:index"))
        self.assertContains(page, "Denúncias abertas")
        self.assertNotContains(page, "Texto privado")
        card, = page.context["cards"]
        self.assertEqual(card["count"], 1)
        listing = self.client.get(card["url"])
        report, = listing.context["cl"].result_list
        self.assertIsNone(report.resolved_at)
