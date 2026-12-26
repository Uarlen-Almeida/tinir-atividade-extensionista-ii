import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone as dt_timezone
from threading import Barrier
from unittest import skipUnless
from unittest.mock import patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import close_old_connections, connection, connections
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from messaging.models import Block

from .models import AvailabilitySlot as Slot, Booking, Neighborhood, ProfessionalProfile, Service, User
from .services import agenda


class Fixtures:
    def setUp(self):
        now = timezone.now()
        verified = {"contact_verified_at": now, "pilot_verified_at": now}
        self.pro = User.objects.create_user(phone="69999991001", full_name="Diarista Teste", role=User.Role.PROFESSIONAL, **verified)
        self.customer = User.objects.create_user(phone="69999991002", full_name="Cliente Privado", role=User.Role.CLIENT, **verified)
        self.other = User.objects.create_user(phone="69999991003", full_name="Outro Cliente", role=User.Role.CLIENT, **verified)
        self.profile = ProfessionalProfile.objects.create(user=self.pro, display_name="Diarista Teste", status="approved", publish_phone=True, agenda_public=True)
        self.service = Service.objects.create(name="Limpeza teste")
        self.area = Neighborhood.objects.create(name="Bairro teste")
        self.profile.services.add(self.service)
        self.profile.neighborhoods.add(self.area)
        self.day = timezone.localdate() + timedelta(days=3)
        agenda.set_availability(self.pro, self.profile.pk, self.day, "both", "available")

    def request(self, period="morning", client=None, key=None, day=None):
        return agenda.request_booking(client or self.customer, self.profile.pk, day or self.day, period,
                                      self.service, self.area, True, key or uuid.uuid4())


class AgendaTests(Fixtures, TestCase):
    def test_availability_search_requires_public_free_slots_on_the_same_day(self):
        slot = Slot.objects.get(professional=self.profile, date=self.day, period=Booking.Period.AFTERNOON)
        slot.date = self.day + timedelta(days=1)
        slot.save(update_fields=["date"])
        url = reverse("profiles")
        self.assertNotContains(self.client.get(url, {"period": "both"}), self.profile.display_name)
        params = {"date": self.day.isoformat(), "period": "morning", "service": self.service.pk, "neighborhood": self.area.pk}
        self.assertContains(
            self.client.get(url, params),
            f'{reverse("public_calendar", args=[self.profile.pk])}?date={self.day.isoformat()}&amp;period=morning',
        )
        self.assertNotContains(self.client.get(url, {**params, "period": "afternoon"}), self.profile.display_name)
        booking = self.request("morning")
        agenda.change_booking(self.pro, booking.pk, "confirm")
        self.assertNotContains(self.client.get(url, params), self.profile.display_name)
        self.profile.agenda_public = False
        self.profile.save(update_fields=["agenda_public"])
        self.assertNotContains(self.client.get(url, {"period": "afternoon"}), self.profile.display_name)
        self.assertContains(self.client.get(url), self.profile.display_name)

    def test_public_calendar_date_and_period_filters_preserve_reservation_rules(self):
        url = reverse("public_calendar", args=[self.profile.pk])
        morning = self.client.get(url, {"date": self.day.isoformat(), "period": "morning"})
        self.assertEqual([row["date"] for row in morning.context["days"]], [self.day])
        self.assertContains(morning, "Solicitar manhã")
        self.assertNotContains(morning, "Solicitar tarde")
        self.assertNotContains(morning, "Solicitar dia inteiro")
        both = self.client.get(url, {"date": self.day.isoformat(), "period": "both"})
        self.assertContains(both, "Solicitar dia inteiro")
        no_match = self.client.get(url, {"date": (self.day + timedelta(days=1)).isoformat()})
        self.assertContains(no_match, "Nenhum horário disponível")
        invalid = self.client.get(url, {"date": (timezone.localdate() + timedelta(days=31)).isoformat()})
        self.assertContains(invalid, "Escolha uma data dentro dos próximos 30 dias.")
        self.assertEqual(invalid.context["days"], [])

    @override_settings(TINIR_CHAT_ENABLED=True)
    def test_owners_can_preview_their_profile_and_agenda_without_self_contact(self):
        args = [self.profile.pk]
        profile_url = reverse("profile_detail", args=args)
        calendar_url = reverse("public_calendar", args=args)
        chat_url = reverse("chat_start", args=["profissional", self.profile.pk])
        whatsapp_url = reverse("professional_contact", args=args)
        booking_url = reverse("booking_request", args=args)

        for url in (profile_url, calendar_url):
            page = self.client.get(url)
            self.assertContains(page, chat_url)
            self.assertContains(page, whatsapp_url)
        self.assertContains(self.client.get(calendar_url), booking_url)

        self.client.force_login(self.pro)
        for url in (profile_url, calendar_url):
            page = self.client.get(url)
            self.assertNotContains(page, chat_url)
            self.assertNotContains(page, whatsapp_url)
        page = self.client.get(calendar_url)
        self.assertContains(page, "Gerenciar minha agenda")
        self.assertNotContains(page, booking_url)
        for url in (chat_url, whatsapp_url):
            self.assertRedirects(self.client.get(url), profile_url)

        self.client.force_login(self.customer)
        for url in (profile_url, calendar_url):
            page = self.client.get(url)
            self.assertContains(page, chat_url)
            self.assertContains(page, whatsapp_url)
        self.assertContains(self.client.get(calendar_url), booking_url)
        self.assertEqual(self.client.get(chat_url).status_code, 200)
        self.assertTrue(self.client.get(whatsapp_url).url.startswith("https://wa.me/"))

    @override_settings(TINIR_CHAT_ENABLED=True)
    def test_public_profile_and_calendar_are_read_only_for_incompatible_accounts(self):
        visitor = User.objects.create_user(phone="69999991004", full_name="Outra diarista", role=User.Role.PROFESSIONAL)
        admin = User.objects.create_user(phone="69999991005", full_name="Admin", role=User.Role.ADMIN, is_staff=True)
        Block.objects.create(blocker=self.pro, blocked=self.other)
        args = [self.profile.pk]
        calendar_url = reverse("public_calendar", args=args)
        for user in (visitor, admin, self.other):
            with self.subTest(role=user.role):
                self.client.force_login(user)
                profile = self.client.get(reverse("profile_detail", args=args))
                calendar = self.client.get(calendar_url)
                self.assertContains(profile, calendar_url)
                self.assertContains(calendar, "Disponível")
                self.assertNotContains(calendar, "Gerenciar minha agenda")
                self.assertNotContains(calendar, reverse("booking_request", args=args))
                self.assertNotContains(profile, "Vamos conversar?")
                for page in (profile, calendar):
                    self.assertNotContains(page, reverse("chat_start", args=["profissional", self.profile.pk]))
                    self.assertNotContains(page, reverse("professional_contact", args=args))

    @override_settings(TINIR_CHAT_ENABLED=False)
    def test_booking_remains_available_without_public_contact_channels(self):
        self.profile.publish_phone = False
        self.profile.save(update_fields=["publish_phone"])
        self.client.force_login(self.customer)
        args = [self.profile.pk]
        profile = self.client.get(reverse("profile_detail", args=args))
        calendar = self.client.get(reverse("public_calendar", args=args))
        self.assertNotContains(profile, "Vamos conversar?")
        self.assertNotContains(calendar, "Para hoje, confirme diretamente")
        self.assertNotContains(calendar, "Você também pode conversar diretamente")
        self.assertContains(calendar, reverse("booking_request", args=args))

    def test_request_does_not_hold_and_confirmation_is_atomic(self):
        item = self.request("both")
        self.assertEqual(Slot.objects.filter(booking=item).count(), 0)
        agenda.change_booking(self.pro, item.pk, "confirm")
        self.assertEqual(Slot.objects.filter(booking=item).count(), 2)
        item.refresh_from_db()
        self.assertEqual(item.status, "confirmed")

    def test_full_day_never_confirms_partially(self):
        item = self.request("both")
        agenda.set_availability(self.pro, self.profile.pk, self.day, "afternoon", "blocked")
        with self.assertRaises(ValidationError):
            agenda.change_booking(self.pro, item.pk, "confirm")
        self.assertFalse(Slot.objects.filter(booking=item).exists())
        self.assertEqual(Slot.objects.get(date=self.day, period="morning").state, "available")

    def test_competing_requests_resolved_without_affecting_other_half(self):
        full = self.request("both")
        morning = self.request(client=self.other)
        afternoon = self.request("afternoon", client=self.other)
        agenda.change_booking(self.pro, morning.pk, "confirm")
        full.refresh_from_db(); afternoon.refresh_from_db()
        self.assertEqual(full.status, "unavailable")
        self.assertEqual(afternoon.status, "pending")

    def test_repeated_request_and_confirm_are_idempotent(self):
        key = uuid.uuid4()
        one = self.request(key=key)
        two = self.request(key=key)
        self.assertEqual(one.pk, two.pk)
        agenda.change_booking(self.pro, one.pk, "confirm")
        agenda.change_booking(self.pro, one.pk, "confirm")
        self.assertEqual(Booking.objects.count(), 1)
        self.assertEqual(Slot.objects.filter(booking=one).count(), 1)
        with self.assertRaises(ValidationError):
            self.request("both", key=key)

    def test_overlap_rejected_and_phone_sharing_optional(self):
        self.request()
        with self.assertRaises(ValidationError): self.request("both")
        private = agenda.request_booking(self.other, self.profile.pk, self.day, "afternoon", self.service, self.area, False, uuid.uuid4())
        self.assertIsNone(private.contact_consent_at)

    def test_five_pending_limit_and_expiry(self):
        for i in range(5):
            day = self.day + timedelta(days=i)
            agenda.set_availability(self.pro, self.profile.pk, day, "morning", "available")
            self.request(day=day)
        day = self.day + timedelta(days=6)
        agenda.set_availability(self.pro, self.profile.pk, day, "morning", "available")
        with self.assertRaises(ValidationError): self.request(day=day)
        old = Booking.objects.first()
        Booking.objects.filter(pk=old.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        old.refresh_from_db()
        self.assertEqual(old.state_label, "Pedido expirado")
        with self.assertRaises(ValidationError): agenda.change_booking(self.pro, old.pk, "confirm")
        self.request(day=day)

    def test_client_cancel_keeps_blocked_until_professional_reviews(self):
        item = self.request("both")
        agenda.change_booking(self.pro, item.pk, "confirm")
        agenda.change_booking(self.customer, item.pk, "cancel", release=True)
        self.assertEqual(Slot.objects.filter(state="blocked", booking=None).count(), 2)
        agenda.set_availability(self.pro, self.profile.pk, self.day, "both", "available")
        self.assertEqual(Slot.objects.filter(state="available").count(), 2)

    def test_professional_can_cancel_and_release(self):
        item = self.request()
        agenda.change_booking(self.pro, item.pk, "confirm")
        agenda.change_booking(self.pro, item.pk, "cancel", release=True)
        slot = Slot.objects.get(period="morning")
        self.assertIsNone(slot.booking_id)
        self.assertEqual(slot.state, "available")
        self.request(client=self.other)
        agenda.change_booking(self.pro, item.pk, "cancel", release=True)
        self.assertEqual(Booking.objects.filter(status="pending").count(), 1)

    def test_manual_booking_and_no_overlap(self):
        key = uuid.uuid4()
        item = agenda.manual_booking(self.pro, self.profile.pk, self.day, "both", "Referência muito privada", key)
        self.assertEqual(agenda.manual_booking(self.pro, self.profile.pk, self.day, "both", "Referência muito privada", key).pk, item.pk)
        with self.assertRaises(ValidationError):
            agenda.manual_booking(self.pro, self.profile.pk, self.day, "morning", "Outro", uuid.uuid4())
        with self.assertRaises(ValidationError):
            agenda.set_availability(self.pro, self.profile.pk, self.day, "morning", "available")

    def test_manual_today_allowed_online_today_not_allowed(self):
        today = timezone.localdate()
        agenda.set_availability(self.pro, self.profile.pk, today, "both", "available")
        with self.assertRaises(ValidationError): self.request(day=today)
        agenda.manual_booking(self.pro, self.profile.pk, today, "morning", "", uuid.uuid4())

    def test_missing_availability_and_dates_rejected(self):
        for day in [self.day + timedelta(days=1), timezone.localdate()-timedelta(days=1), timezone.localdate()+timedelta(days=31)]:
            with self.assertRaises(ValidationError): self.request(day=day)
        with self.assertRaises(ValidationError):
            agenda.set_availability(self.pro, self.profile.pk, self.day, "evening", "available")

    def test_private_agenda_permissions_and_no_remoderation(self):
        agenda.update_settings(self.pro, self.profile.pk, False)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.status, "approved")
        with self.assertRaises(ValidationError): self.request()
        self.assertEqual(self.client.get(reverse("public_calendar", args=[self.profile.pk])).status_code, 404)
        self.client.force_login(self.pro)
        self.assertEqual(self.client.get(reverse("my_calendar")).status_code, 200)
        with self.assertRaises(PermissionDenied):
            agenda.set_availability(self.customer, self.profile.pk, self.day, "morning", "blocked")

    def test_hidden_profile_no_public_agenda_or_confirmation(self):
        item = self.request()
        ProfessionalProfile.objects.filter(pk=self.profile.pk).update(status="hidden")
        self.assertEqual(self.client.get(reverse("public_calendar", args=[self.profile.pk])).status_code, 404)
        with self.assertRaises(ValidationError): agenda.change_booking(self.pro, item.pk, "confirm")
        with self.assertRaises(ValidationError): agenda.update_settings(self.pro, self.profile.pk, True)

    def test_copy_preserves_target_and_does_not_copy_reservations(self):
        item = self.request()
        agenda.change_booking(self.pro, item.pk, "confirm")
        target = self.day + timedelta(days=7)
        agenda.set_availability(self.pro, self.profile.pk, target, "afternoon", "blocked")
        agenda.copy_week(self.pro, self.profile.pk, self.day)
        self.assertFalse(Slot.objects.filter(date=target, period="morning").exists())
        self.assertEqual(Slot.objects.get(date=target, period="afternoon").state, "blocked")
        extra = self.day + timedelta(days=1)
        agenda.set_availability(self.pro, self.profile.pk, extra, "morning", "available")
        self.assertEqual(agenda.copy_week(self.pro, self.profile.pk, self.day), 1)
        self.assertEqual(agenda.copy_week(self.pro, self.profile.pk, self.day), 0)

    def test_public_response_never_contains_private_details(self):
        item = self.request()
        agenda.change_booking(self.pro, item.pk, "confirm")
        Booking.objects.filter(pk=item.pk).update(private_note="SEGREDO DO CLIENTE")
        response = self.client.get(reverse("public_calendar", args=[self.profile.pk]))
        self.assertContains(response, "Indisponível")
        for text in ["Cliente Privado", self.customer.phone, "SEGREDO DO CLIENTE", reverse("booking_detail", args=[item.pk])]:
            self.assertNotContains(response, text)
        self.assertIn("no-store", response.headers["Cache-Control"])

    def test_owner_only_routes_csrf_and_method(self):
        item = self.request()
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("booking_detail", args=[item.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("booking_action", args=[item.pk,"cancel"])).status_code, 404)
        self.client.force_login(self.customer)
        self.assertEqual(self.client.post(reverse("booking_action", args=[item.pk,"confirm"])).status_code, 403)
        self.client.force_login(self.pro)
        self.assertEqual(self.client.get(reverse("booking_action", args=[item.pk,"confirm"])).status_code, 405)
        strict = Client(enforce_csrf_checks=True); strict.force_login(self.pro)
        self.assertEqual(strict.post(reverse("booking_action", args=[item.pk,"confirm"])).status_code, 403)

    def test_https_form_origin_and_csrf(self):
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.pro)
        response = strict.get(reverse("calendar_settings"), secure=True)
        self.assertEqual(response.headers["Referrer-Policy"], "same-origin")
        token = strict.cookies["csrftoken"].value
        data = {"publish":"on", "csrfmiddlewaretoken":token}
        self.assertEqual(strict.post(reverse("calendar_settings"), data, secure=True, HTTP_ORIGIN="https://testserver").status_code, 302)
        self.assertEqual(strict.post(reverse("calendar_settings"), data, secure=True, HTTP_ORIGIN="https://untrusted.example").status_code, 403)

    def test_view_flow_all_templates(self):
        self.client.force_login(self.customer)
        url = reverse("booking_request", args=[self.profile.pk])
        self.assertContains(self.client.get(url + f"?date={self.day}&period=both"), "Solicitar reserva")
        response = self.client.post(url, {"date": str(self.day), "period": "both", "service":self.service.pk,
                                        "neighborhood":self.area.pk,"consent":"on","key":str(uuid.uuid4())})
        item=Booking.objects.get()
        self.assertRedirects(response, reverse("booking_detail", args=[item.pk]))
        self.client.force_login(self.pro)
        for name in ["dashboard","my_calendar","calendar_copy","calendar_settings","availability_edit","booking_manual","booking_list"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        self.assertEqual(self.client.post(reverse("booking_action", args=[item.pk,"confirm"])).status_code,302)
        self.assertContains(self.client.get(reverse("booking_detail", args=[item.pk])), "Reserva confirmada")

    def test_registration_preserves_selection_and_prevents_open_redirect(self):
        target=reverse("booking_request",args=[self.profile.pk])+f"?date={self.day}&period=both"
        self.assertIn("next=", self.client.get(target).url)
        data={"full_name":"Cliente Novo","phone":"69999991004","role":"client","password1":"TesteComplexo987!","password2":"TesteComplexo987!","accepted_privacy":"on","next":target}
        self.assertEqual(self.client.post(reverse("register"),data).url,target)
        self.client.logout()
        data.update(phone="69999991005",next="https://example.org/evil")
        self.assertEqual(self.client.post(reverse("register"),data).url,reverse("dashboard"))

    def test_local_day_at_utc_boundary(self):
        moment=datetime(2026,12,2,2,0,tzinfo=dt_timezone.utc)
        with patch("django.utils.timezone.now", return_value=moment):
            self.assertEqual(timezone.localdate().isoformat(),"2026-12-01")
            with self.assertRaises(ValidationError): agenda.valid_date(timezone.localdate(),online=True)

    def test_copy_invalid_date_renders_error_instead_of_crashing(self):
        self.client.force_login(self.pro)
        response = self.client.post(reverse("calendar_copy"), {"start":"9999-12-31", "agree":"on"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Escolha uma data")

    def test_hidden_agenda_preserves_client_access_and_expiry_get_does_not_write(self):
        item = self.request()
        agenda.update_settings(self.pro, self.profile.pk, False)
        Booking.objects.filter(pk=item.pk).update(expires_at=timezone.now()-timedelta(seconds=1))
        self.client.force_login(self.customer)
        self.assertContains(self.client.get(reverse("booking_detail", args=[item.pk])), "Pedido expirado")
        self.assertEqual(Booking.objects.get(pk=item.pk).status, "pending")

    def test_profile_deletion_does_not_leave_orphan_slots(self):
        item = self.request()
        agenda.change_booking(self.pro, item.pk, "confirm")
        self.profile.delete()
        self.assertFalse(Slot.objects.exists())
        self.assertFalse(Booking.objects.exists())


@skipUnless(connection.vendor == "postgresql", "Concorrência exige PostgreSQL")
class AgendaConcurrencyTests(Fixtures, TransactionTestCase):
    def race(self, actions):
        barrier=Barrier(len(actions))
        def run(action):
            close_old_connections()
            try:
                with connections["default"].cursor() as cursor:
                    cursor.execute("SET lock_timeout = '5s'")
                barrier.wait(timeout=10)
                try:
                    action()
                    return "ok"
                except ValidationError:
                    return "conflict"
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=len(actions)) as pool:
            return list(pool.map(run, actions))

    def test_two_confirmations_same_period(self):
        a=self.request("both"); b=self.request(client=self.other)
        results=self.race([lambda:agenda.change_booking(self.pro,a.pk,"confirm"),lambda:agenda.change_booking(self.pro,b.pk,"confirm")])
        self.assertCountEqual(results,["ok","conflict"])
        self.assertEqual(Booking.objects.filter(status="confirmed").count(),1)
        winner=Booking.objects.get(status="confirmed")
        self.assertEqual(Slot.objects.filter(booking=winner).count(),len(winner.periods))

    def test_two_manual_reservations_missing_slot(self):
        day=self.day+timedelta(days=1)
        actions=[lambda:agenda.manual_booking(self.pro,self.profile.pk,day,"both","",uuid.uuid4()) for _ in range(2)]
        self.assertCountEqual(self.race(actions),["ok","conflict"])
        self.assertEqual(Slot.objects.filter(date=day,booking__isnull=False).count(),2)

    def test_confirmation_versus_manual(self):
        item=self.request("both")
        results=self.race([lambda:agenda.change_booking(self.pro,item.pk,"confirm"),lambda:agenda.manual_booking(self.pro,self.profile.pk,self.day,"afternoon","",uuid.uuid4())])
        self.assertCountEqual(results,["ok","conflict"])
        self.assertEqual(Booking.objects.filter(status="confirmed").count(),1)
