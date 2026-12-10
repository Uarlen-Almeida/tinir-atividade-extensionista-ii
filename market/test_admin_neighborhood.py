from datetime import date

from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from .forms import ProfileForm
from .models import Booking, Neighborhood, Opportunity, ProfessionalProfile, Service, User


class NeighborhoodAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.operator = User.objects.create_user(
            phone="69999997101", full_name="Operador fictício", role=User.Role.ADMIN, is_staff=True,
        )
        cls.operator.user_permissions.add(*Permission.objects.filter(content_type__app_label="market", content_type__model="neighborhood"))
        cls.pro = User.objects.create_user(phone="69999997102", full_name="Profissional fictício", role=User.Role.PROFESSIONAL)
        cls.customer = User.objects.create_user(phone="69999997103", full_name="Cliente fictício", role=User.Role.CLIENT)
        cls.profile = ProfessionalProfile.objects.create(user=cls.pro, display_name="Perfil fictício")
        cls.service = Service.objects.create(name="Serviço fictício")

    def setUp(self):
        self.client.force_login(self.operator)

    def url(self, action, *args):
        return reverse(f"admin:market_neighborhood_{action}", args=args)

    def test_manage_and_delete_unlinked_neighborhood(self):
        self.assertEqual(self.client.post(self.url("add"), {"name": "Jardim Novo", "active": "on"}).status_code, 302)
        area = Neighborhood.objects.get(name="Jardim Novo", active=True)
        page = self.client.get(self.url("changelist"), {"q": "Jardim"})
        self.assertContains(page, "Jardim Novo")
        self.assertContains(page, "Em uso")
        self.assertEqual(self.client.post(self.url("change", area.pk), {"name": "Jardim Renomeado", "active": "on"}).status_code, 302)
        self.assertContains(self.client.get(self.url("delete", area.pk)), "Jardim Renomeado")
        self.assertEqual(self.client.post(self.url("delete", area.pk), {"post": "yes"}).status_code, 302)
        self.assertFalse(Neighborhood.objects.filter(pk=area.pk).exists())

    def test_neighborhood_linked_after_opening_confirmation_cannot_be_deleted(self):
        area = Neighborhood.objects.create(name="Bairro de atendimento")
        url = self.url("delete", area.pk)
        self.assertContains(self.client.get(url), 'name="post"')
        self.profile.neighborhoods.add(area)
        self.assertContains(self.client.get(url), "Perfis de profissionais")
        result = self.client.post(url, {"post": "yes"})
        self.assertContains(result, "Perfis de profissionais")
        self.assertNotContains(result, 'name="post"')
        self.assertTrue(self.profile.neighborhoods.filter(pk=area.pk).exists())

    def test_opportunity_and_booking_each_independently_block_delete(self):
        opportunity_area = Neighborhood.objects.create(name="Bairro da oportunidade")
        booking_area = Neighborhood.objects.create(name="Bairro da reserva")
        opportunity = Opportunity.objects.create(client=self.customer, service=self.service, neighborhood=opportunity_area, period="Manhã", status=Opportunity.Status.CLOSED)
        booking = Booking.objects.create(client=self.customer, professional=self.profile, service=self.service, neighborhood=booking_area,
                                         date=date(2027, 1, 7), period=Booking.Period.MORNING, status=Booking.Status.CANCELLED)
        for area, reason in [(opportunity_area, "Oportunidades de serviço"), (booking_area, "Agendamentos")]:
            with self.subTest(reason=reason):
                result = self.client.post(self.url("delete", area.pk), {"post": "yes"})
                self.assertContains(result, reason)
                self.assertTrue(Neighborhood.objects.filter(pk=area.pk).exists())
        self.assertTrue(Opportunity.objects.filter(pk=opportunity.pk, neighborhood=opportunity_area).exists())
        self.assertTrue(Booking.objects.filter(pk=booking.pk, neighborhood=booking_area).exists())

    def test_view_only_operator_cannot_delete(self):
        area = Neighborhood.objects.create(name="Bairro somente consulta")
        self.operator.user_permissions.remove(Permission.objects.get(content_type__app_label="market", codename="delete_neighborhood"))
        self.assertContains(self.client.get(self.url("changelist")), area.name)
        self.assertEqual(self.client.post(self.url("delete", area.pk), {"post": "yes"}).status_code, 403)
        self.assertTrue(Neighborhood.objects.filter(pk=area.pk).exists())

    def test_inactive_neighborhood_stays_available_only_on_linked_profiles(self):
        area = Neighborhood.objects.create(name="Bairro vinculado")
        other = Neighborhood.objects.create(name="Outro bairro inativo", active=False)
        self.profile.neighborhoods.add(area)
        self.assertEqual(self.client.post(self.url("change", area.pk), {"name": area.name}).status_code, 302)
        area.refresh_from_db()
        self.assertFalse(area.active)
        self.assertTrue(self.profile.neighborhoods.filter(pk=area.pk).exists())
        form = ProfileForm(instance=self.profile)
        self.assertIn(area, form.fields["neighborhoods"].queryset)
        self.assertNotIn(other, form.fields["neighborhoods"].queryset)
        self.assertNotIn(area, ProfileForm().fields["neighborhoods"].queryset)
