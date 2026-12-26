from django.test import TestCase, override_settings
from django.urls import reverse

from messaging import services
from messaging.tests import ChatFixtures

from .models import Opportunity


@override_settings(TINIR_CHAT_ENABLED=True)
class PhoneConsentTests(ChatFixtures, TestCase):
    def test_client_phone_change_revokes_booking_opportunity_and_chat_consent(self):
        booking = self.request()
        opportunity = Opportunity.objects.create(
            client=self.customer, service=self.service, neighborhood=self.area,
            status=Opportunity.Status.APPROVED, allow_contact=True,
            service_date=self.day, service_period=Opportunity.ServicePeriod.BOTH,
        )
        conversation = self.customer.client_conversations.get()
        services.act(self.pro, conversation.pk, "accept")
        services.act(self.customer, conversation.pk, "share")
        services.act(self.pro, conversation.pk, "share")
        old = self.customer.phone
        self.customer.phone = "+5569999991998"
        self.customer.save(update_fields=["phone"])
        self.customer.refresh_from_db()
        self.assertFalse(self.customer.pilot_ready)
        booking.refresh_from_db()
        self.assertIsNone(booking.contact_consent_at)
        self.client.force_login(self.pro)
        self.assertNotContains(self.client.get(reverse("booking_detail", args=[booking.pk])), "wa.me/")
        services.verify_participant(self.admin, self.customer.pk, "known_contact", "Contato fictício")
        opportunity.refresh_from_db()
        self.assertFalse(opportunity.allow_contact)
        self.assertEqual(self.client.get(reverse("opportunity_contact", args=[opportunity.pk])).status_code, 404)
        self.customer.phone = old
        self.customer.save(update_fields=["phone"])
        services.verify_participant(self.admin, self.customer.pk, "known_contact", "Retorno ao número inicial")
        conversation.refresh_from_db()
        self.assertFalse(conversation.client_share_phone)
        self.assertEqual(conversation.client_shared_number, "")
        self.assertTrue(conversation.professional_share_phone)
        self.assertNotContains(self.client.get(reverse("chat_feed", args=[conversation.pk])), old)

    def test_only_a_real_phone_change_withdraws_professional_consent(self):
        self.profile.publish_phone = True
        self.profile.save(update_fields=["publish_phone"])
        contact = reverse("professional_contact", args=[self.profile.pk])
        self.pro.phone = "(69) 99999-1001"
        self.pro.save()
        self.assertTrue(self.pro.pilot_ready)
        self.pro.phone = "+5569999991999"
        self.pro.save(update_fields=["last_login"])
        self.assertEqual(self.client.get(contact).status_code, 302)
        self.pro.save()
        self.profile.refresh_from_db()
        self.assertFalse(self.profile.publish_phone)
        self.assertTrue(self.profile.agenda_public)
        self.assertEqual(self.client.get(contact).status_code, 404)
