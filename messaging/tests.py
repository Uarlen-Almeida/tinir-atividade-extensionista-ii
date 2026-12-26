import io
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest import skipUnless

from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.db import connection, connections, close_old_connections
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from market.models import User, ProfessionalProfile, Booking, AvailabilitySlot, Opportunity
from market.test_agenda import Fixtures
from market.services import agenda
from . import services
from .context_processors import unread_count
from .models import Conversation, Message, Block, Report, Audit


class ChatFixtures(Fixtures):
    def setUp(self):
        super().setUp()
        self.admin = User.objects.create_superuser(phone='69999994000', full_name='Organização fictícia')
        for user in (self.pro, self.customer, self.other):
            services.verify_participant(self.admin, user.pk, 'known_contact', 'Teste automatizado fictício')
            user.refresh_from_db()
        self.profile.publish_phone = False
        self.profile.save()

    def conversation(self, opened=True):
        c = services.start(self.customer, profile=self.profile, body='Olá, podemos conversar?', key=uuid.uuid4())
        if opened:
            services.act(self.pro, c.pk, 'accept')
        c.refresh_from_db()
        return c

    def url(self, name, *args):
        return reverse(name, args=args)


@override_settings(TINIR_CHAT_ENABLED=True)
class ChatTests(ChatFixtures, TestCase):
    def test_pending_only_one_first_message_and_recipient_accepts(self):
        c = self.conversation(False)
        for user in (self.customer, self.pro):
            with self.assertRaises(ValidationError): services.send(user, c.pk, 'segunda', uuid.uuid4())
        with self.assertRaises(PermissionDenied): services.act(self.customer, c.pk, 'accept')
        services.act(self.pro, c.pk, 'accept')
        for user in (self.customer, self.pro): services.send(user, c.pk, 'Agora sim', uuid.uuid4())
        self.assertEqual(c.messages.count(), 4)
        services.act(self.pro, c.pk, 'decline')
        with self.assertRaises(ValidationError): services.send(self.customer, c.pk, 'Não enviar', uuid.uuid4())
        services.act(self.pro, c.pk, 'accept')
        self.assertEqual(c.messages.filter(kind='event').count(), 3)

    def test_every_private_route_denies_other_accounts_even_admin(self):
        c = self.conversation(); msg = c.messages.first()
        get_urls = [self.url('chat_detail', c.pk), self.url('chat_feed', c.pk), self.url('chat_report', c.pk, msg.pk)]
        post_urls = [self.url('chat_send', c.pk), self.url('chat_report', c.pk, msg.pk)] + [self.url('chat_action', c.pk, a) for a in ('read','accept','decline','block','unblock','share','unshare')]
        for user in (self.other, self.admin):
            self.client.force_login(user)
            for url in get_urls: self.assertEqual(self.client.get(url).status_code, 404, url)
            for url in post_urls: self.assertEqual(self.client.post(url, {'body':'Tentativa','key':uuid.uuid4()}).status_code, 404, url)
        self.assertEqual(c.messages.count(), 2)
        self.client.logout()
        self.assertEqual(self.client.get(get_urls[0]).status_code, 302)

    def test_csrf_post_only_and_get_never_marks_read(self):
        c = self.conversation()
        browser = Client(enforce_csrf_checks=True); browser.force_login(self.pro)
        self.assertEqual(browser.post(self.url('chat_send', c.pk), {'body':'sem CSRF','key':uuid.uuid4()}).status_code, 403)
        self.client.force_login(self.pro)
        for name in ('chat_send',): self.assertEqual(self.client.get(self.url(name, c.pk)).status_code, 405)
        self.assertEqual(self.client.get(self.url('chat_action', c.pk, 'read')).status_code, 405)
        self.client.get(self.url('chat_detail', c.pk)); self.client.get(self.url('chat_feed', c.pk))
        c.refresh_from_db(); self.assertEqual(c.professional_read, 0)
        self.assertGreater(unread_count(self.pro), 0)
        services.act(self.pro, c.pk, 'read', through=c.sequence)
        self.assertEqual(unread_count(self.pro), 0)
        services.act(self.pro, c.pk, 'read', through=0)
        c.refresh_from_db(); self.assertEqual(c.professional_read, c.sequence)
        response = self.client.get(self.url('chat_feed', c.pk))
        self.assertIn('no-store', response['Cache-Control'])

    def test_text_is_escaped_and_nonce_retry_cannot_change_message(self):
        c = self.conversation(); nonce=uuid.uuid4(); body='<script>alert(1)</script>'
        first=services.send(self.customer, c.pk, body, nonce)
        second=services.send(self.customer, c.pk, body, nonce)
        self.assertEqual(first.pk, second.pk)
        with self.assertRaises(ValidationError): services.send(self.customer, c.pk, 'changed', nonce)
        with self.assertRaises(ValidationError): services.send(self.pro, c.pk, body, nonce)
        self.client.force_login(self.pro)
        page=self.client.get(self.url('chat_detail', c.pk))
        self.assertContains(page, '&lt;script&gt;alert(1)&lt;/script&gt;')
        self.assertNotContains(page, body)
        for body in ('', ' '*20, 'x'*2001):
            with self.assertRaises(ValidationError): services.send(self.pro, c.pk, body, uuid.uuid4())

    def test_phone_private_until_share_revoked_and_not_reused_after_change(self):
        c=self.conversation(); self.client.force_login(self.customer)
        url=self.url('chat_feed',c.pk)
        self.assertNotContains(self.client.get(url), self.pro.phone)
        services.act(self.pro,c.pk,'share')
        self.assertContains(self.client.get(url), self.pro.phone)
        services.act(self.pro,c.pk,'unshare')
        self.assertNotContains(self.client.get(url), self.pro.phone)
        services.act(self.pro,c.pk,'share')
        self.pro.phone='+5569999999998';self.pro.save()
        services.verify_participant(self.admin,self.pro.pk,'known_contact','Novo contato confirmado para teste')
        self.assertNotContains(self.client.get(url), self.pro.phone)
        services.act(self.pro,c.pk,'share')
        self.assertContains(self.client.get(url), self.pro.phone)

    def test_block_both_directions_keeps_history_and_reservations(self):
        item=self.request('both'); agenda.change_booking(self.pro,item.pk,'confirm')
        c=Conversation.objects.get(); services.act(self.pro,c.pk,'accept')
        services.send(self.customer,c.pk,'Histórico preservado',uuid.uuid4())
        services.act(self.pro,c.pk,'share'); services.act(self.customer,c.pk,'block')
        for u in (self.customer,self.pro):
            with self.assertRaises(ValidationError): services.send(u,c.pk,'Bloqueado',uuid.uuid4())
        self.client.force_login(self.customer)
        self.assertContains(self.client.get(self.url('chat_detail',c.pk)), 'Histórico preservado')
        self.assertNotContains(self.client.get(self.url('chat_feed',c.pk)), self.pro.phone)
        with self.assertRaises(ValidationError): self.request('morning',day=self.day+timedelta(days=1))
        item.refresh_from_db();self.assertEqual(item.status,'confirmed')
        self.assertEqual(AvailabilitySlot.objects.filter(booking=item).count(),2)
        services.act(self.pro,c.pk,'unblock')
        self.assertTrue(services.is_blocked(self.pro.pk,self.customer.pk))
        services.act(self.customer,c.pk,'unblock')
        services.send(self.customer,c.pk,'Liberado',uuid.uuid4())

    def test_revoked_or_inactive_participant_cannot_send_but_active_peer_can_read(self):
        c=self.conversation()
        services.verify_participant(self.admin,self.pro.pk,'','Teste revogado',revoke=True)
        with self.assertRaises(ValidationError): services.send(self.customer,c.pk,'não',uuid.uuid4())
        self.client.force_login(self.customer)
        self.assertEqual(self.client.get(self.url('chat_detail',c.pk)).status_code,200)
        self.pro.is_active=False;self.pro.save(update_fields=['is_active'])
        with self.assertRaises(ValidationError): services.send(self.customer,c.pk,'não',uuid.uuid4())

    def test_manual_validation_permission_audit_and_identity_changes(self):
        with self.assertRaises(PermissionDenied): services.verify_participant(self.customer,self.other.pk,'known_contact','Tentativa')
        self.other.full_name='Outro nome';self.other.save()
        self.assertFalse(self.other.pilot_ready)
        self.assertTrue(Audit.objects.filter(action='participant_verified',subject_id=self.other.pk).exists())
        self.client.force_login(self.admin)
        page=self.client.get(reverse('admin:market_user_validate',args=[self.other.pk]))
        self.assertEqual(page.status_code,200)
        result=self.client.post(reverse('admin:market_user_validate',args=[self.other.pk]),{'method':'known_contact','reason':'Conversa confirmada','confirmed':'on'})
        self.assertEqual(result.status_code,302)
        self.other.refresh_from_db();self.assertTrue(self.other.pilot_ready)
        self.other.role='professional';self.other.save();self.assertFalse(self.other.pilot_ready)
        self.customer.is_staff=True;self.customer.is_superuser=True;self.customer.save()
        with self.assertRaises(PermissionDenied): services.verify_participant(self.customer,self.customer.pk,'known_contact','Eu mesmo')

    def test_public_profile_and_agenda_without_whatsapp(self):
        for url in (self.url('profile_detail',self.profile.pk), self.url('public_calendar',self.profile.pk), self.url('profiles')):
            page=self.client.get(url);self.assertEqual(page.status_code,200);self.assertNotContains(page,self.pro.phone)
        self.assertEqual(self.client.get(self.url('professional_contact',self.profile.pk)).status_code,404)
        self.profile.publish_profile=False;self.profile.save()
        self.assertEqual(self.client.get(self.url('profile_detail',self.profile.pk)).status_code,404)
        self.assertEqual(self.client.get(self.url('public_calendar',self.profile.pk)).status_code,404)

    def test_booking_no_phone_and_events_do_not_confirm_reservation(self):
        item=agenda.request_booking(self.customer,self.profile.pk,self.day,'both',self.service,self.area,False,uuid.uuid4())
        c=Conversation.objects.get()
        self.assertEqual(c.messages.filter(kind='event').count(),1)
        self.assertEqual(AvailabilitySlot.objects.filter(booking=item).count(),0)
        services.act(self.pro,c.pk,'accept')
        services.send(self.customer,c.pk,'Confirmado por texto?',uuid.uuid4())
        item.refresh_from_db();self.assertEqual(item.status,'pending')
        self.client.force_login(self.pro)
        self.assertNotContains(self.client.get(self.url('booking_detail',item.pk)),self.customer.phone)
        agenda.change_booking(self.pro,item.pk,'confirm');agenda.change_booking(self.pro,item.pk,'confirm')
        self.assertEqual(c.messages.filter(event_key=f'booking:{item.pk}:confirmed').count(),1)
        agenda.change_booking(self.customer,item.pk,'cancel')
        self.assertEqual(AvailabilitySlot.objects.filter(state='blocked',booking=None).count(),2)
        self.assertEqual(c.messages.filter(event_key=f'booking:{item.pk}:cancelled').count(),1)
        c.refresh_from_db();self.assertGreater(c.retain_until,services.retention())

    def test_booking_phone_permission_can_be_withdrawn_only_by_owner(self):
        item=self.request(); self.client.force_login(self.pro)
        self.assertContains(self.client.get(self.url('booking_detail',item.pk)),self.customer.phone.lstrip('+'))
        url=self.url('booking_action',item.pk,'unshare')
        self.assertEqual(self.client.post(url).status_code,403)
        self.client.force_login(self.customer);self.assertEqual(self.client.post(url).status_code,302)
        item.refresh_from_db();self.assertIsNone(item.contact_consent_at)
        self.client.force_login(self.pro);self.assertNotContains(self.client.get(self.url('booking_detail',item.pk)),self.customer.phone.lstrip('+'))

    def test_booking_allows_intro_but_not_sharing_until_accepted(self):
        self.request()
        c = Conversation.objects.get()
        self.client.force_login(self.customer)
        page = self.client.get(self.url('chat_detail', c.pk))
        self.assertTrue(page.context['chat_state']['can_send'])
        self.assertContains(page, 'hidden id="share-form"')
        self.assertFalse(self.client.get(self.url('chat_feed', c.pk)).json()['state']['can_share'])
        with self.assertRaises(ValidationError):
            services.act(self.customer, c.pk, 'share')
        services.act(self.pro, c.pk, 'accept')
        self.assertTrue(self.client.get(self.url('chat_feed', c.pk)).json()['state']['can_share'])
        self.assertNotContains(self.client.get(self.url('chat_detail', c.pk)), 'hidden id="share-form"')

    def test_booking_starts_fresh_after_expiry_before_purge(self):
        old = self.conversation()
        services.act(self.pro, old.pk, 'share')
        Conversation.objects.filter(pk=old.pk).update(retain_until=timezone.now()-timedelta(days=1))
        booking = self.request()
        fresh = services.visible_to(self.customer).get()
        self.assertNotEqual(fresh.pk, old.pk)
        self.assertEqual(fresh.status, Conversation.Status.PENDING)
        self.assertFalse(fresh.professional_share_phone)
        self.assertEqual(fresh.messages.get().booking_id, booking.pk)
        self.assertFalse(Message.objects.filter(conversation_id=old.pk).exists())
        self.assertTrue(Audit.objects.filter(action='expired_conversation_removed', conversation_id=old.pk).exists())

    def test_booking_keeps_expired_conversation_with_pending_report(self):
        old = self.conversation()
        reported = old.messages.get(kind='text')
        report = services.report(self.pro, old.pk, reported.pk, 'other')
        Conversation.objects.filter(pk=old.pk).update(retain_until=timezone.now()-timedelta(days=1))
        booking = self.request()
        self.assertTrue(old.messages.filter(booking=booking).exists())
        self.assertEqual(Report.objects.get(pk=report.pk).message_id, reported.pk)

    def test_blocked_cancellation_does_not_revive_expired_chat(self):
        booking = self.request()
        old = Conversation.objects.get()
        services.act(self.customer, old.pk, 'block')
        Conversation.objects.filter(pk=old.pk).update(retain_until=timezone.now()-timedelta(days=1))
        agenda.change_booking(self.customer, booking.pk, 'cancel')
        self.assertFalse(services.visible_to(self.customer).exists())
        self.assertEqual(Booking.objects.get(pk=booking.pk).status, Booking.Status.CANCELLED)

    def test_unverified_accounts_do_not_get_chat_or_booking_through_direct_post(self):
        services.verify_participant(self.admin,self.customer.pk,'','Teste',revoke=True)
        with self.assertRaises(ValidationError):self.request()
        self.client.force_login(self.customer)
        response=self.client.post(self.url('chat_start','profissional',self.profile.pk),{'body':'Oi','key':uuid.uuid4()})
        self.assertContains(response,'confirmar')
        self.assertFalse(Conversation.objects.exists())

    def test_reports_only_received_message_and_scoped_moderation(self):
        c=self.conversation(); own=c.messages.filter(kind='text').get()
        other=services.send(self.pro,c.pk,'Mensagem denunciável',uuid.uuid4())
        services.send(self.pro,c.pk,'Mensagem não denunciada e privada',uuid.uuid4())
        with self.assertRaises(ValidationError): services.report(self.customer,c.pk,own.pk,'other')
        r=services.report(self.customer,c.pk,other.pk,'harassment','Exemplo fictício')
        self.assertEqual(services.report(self.customer,c.pk,other.pk,'fraud').pk,r.pk)
        self.other.is_staff=True;self.other.save()
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse('admin:messaging_report_change',args=[r.pk])).status_code,403)
        self.other.user_permissions.add(Permission.objects.get(codename='review_report',content_type__app_label='messaging'))
        page=self.client.get(reverse('admin:messaging_report_change',args=[r.pk]))
        self.assertEqual(page.status_code,200)
        self.assertContains(page,'Mensagem denunciável');self.assertNotContains(page,'Mensagem não denunciada e privada')
        self.assertTrue(Audit.objects.filter(action='report_accessed',actor=self.other,subject_id=r.pk).exists())
        response=self.client.post(reverse('admin:messaging_report_change',args=[r.pk]),{'resolution':'Encerrado como teste fictício','close':'on','_save':'Salvar'})
        self.assertEqual(response.status_code,302)
        r.refresh_from_db();self.assertIsNotNone(r.resolved_at)
        self.assertEqual(self.client.get(self.url('chat_detail',c.pk)).status_code,404)
        self.assertEqual(self.client.get('/admin/messaging/message/').status_code,404)

    def test_retention_dry_run_hold_and_delete_preserves_accounts_bookings(self):
        item=self.request();c=Conversation.objects.get();services.act(self.pro,c.pk,'accept')
        m=services.send(self.pro,c.pk,'Mensagem teste',uuid.uuid4())
        r=services.report(self.customer,c.pk,m.pk,'other')
        Conversation.objects.filter(pk=c.pk).update(retain_until=timezone.now()-timedelta(days=1))
        output=io.StringIO();call_command('purge_chat',execute=True,stdout=output)
        self.assertTrue(Conversation.objects.filter(pk=c.pk).exists())
        Report.objects.filter(pk=r.pk).update(resolved_at=timezone.now())
        self.assertFalse(services.visible_to(self.customer).exists())
        call_command('purge_chat',stdout=output);self.assertTrue(Conversation.objects.filter(pk=c.pk).exists())
        call_command('purge_chat',execute=True,stdout=output)
        self.assertFalse(Conversation.objects.exists());self.assertFalse(Message.objects.exists())
        self.assertTrue(Booking.objects.filter(pk=item.pk).exists());self.assertEqual(User.objects.count(),4)
        self.assertTrue(Audit.objects.filter(action='expired_conversation_removed').exists())

    def test_pagination_and_read_cursor_dont_skip_new_arrivals(self):
        c=self.conversation()
        # Stored history fixture, bypassing the send rate limit.
        Message.objects.bulk_create([Message(conversation=c,sender=self.pro,sequence=i,body=f'Texto {i}',created_at=timezone.now()-timedelta(hours=2)) for i in range(3,124)])
        Conversation.objects.filter(pk=c.pk).update(sequence=123)
        self.client.force_login(self.customer)
        page=self.client.get(self.url('chat_detail',c.pk));self.assertEqual(len(page.context['chat_messages']),50)
        first=self.client.get(self.url('chat_feed',c.pk)+'?after=0').json()
        self.assertEqual(len(first['messages']),50);self.assertTrue(first['more'])
        before=self.client.get(self.url('chat_feed',c.pk)+'?before=74').json()
        self.assertEqual([x['sequence'] for x in before['messages']], list(range(24,74)))
        services.act(self.customer,c.pk,'read',through=123)
        services.send(self.pro,c.pk,'Nova chegada',uuid.uuid4())
        self.assertEqual(unread_count(self.customer),1)
        for query in ('?after=nope','?after=-1','?before=999999999999999999999999'):
            self.assertEqual(self.client.get(self.url('chat_feed',c.pk)+query).status_code,200)

    def test_text_and_new_conversation_rate_limits(self):
        c=self.conversation()
        for _ in range(19):services.send(self.customer,c.pk,'Teste',uuid.uuid4())
        with self.assertRaises(ValidationError): services.send(self.customer,c.pk,'Limite',uuid.uuid4())
        Message.objects.filter(sender=self.customer).update(created_at=timezone.now()-timedelta(minutes=2))
        for i in range(4):
            pro=User.objects.create_user(phone=f'69999995{i:03}',full_name=f'Profissional fictícia {i}',role='professional',contact_verified_at=timezone.now(),pilot_verified_at=timezone.now())
            p=ProfessionalProfile.objects.create(user=pro,display_name=pro.full_name,status='approved')
            services.start(self.customer,profile=p,body='Oi',key=uuid.uuid4())
        extra=User.objects.create_user(phone='69999995999',full_name='Extra fictício',role='professional',contact_verified_at=timezone.now(),pilot_verified_at=timezone.now())
        p=ProfessionalProfile.objects.create(user=extra,display_name=extra.full_name,status='approved')
        with self.assertRaises(ValidationError):services.start(self.customer,profile=p,body='Oi',key=uuid.uuid4())
        Conversation.objects.filter(pk=c.pk).update(retain_until=timezone.now()-timedelta(days=1))
        with self.assertRaises(ValidationError):services.start(self.customer,profile=self.profile,body='Reabrir vencida',key=uuid.uuid4())

    def test_feature_pause_keeps_history_report_and_unshare(self):
        c=self.conversation();services.act(self.pro,c.pk,'share')
        with override_settings(TINIR_CHAT_ENABLED=False):
            with self.assertRaises(ValidationError):services.send(self.pro,c.pk,'pausa',uuid.uuid4())
            self.client.force_login(self.customer)
            self.assertContains(self.client.get(self.url('chat_detail',c.pk)),'pausadas')
            services.act(self.pro,c.pk,'unshare')
            services.report(self.pro,c.pk,c.messages.filter(kind='text').first().pk,'other')
            services.act(self.customer,c.pk,'block')

    def test_all_templates_and_whatsapp_free_opportunity(self):
        opportunity=Opportunity.objects.create(client=self.customer,service=self.service,neighborhood=self.area,period='Amanhã',status='approved',allow_contact=False)
        self.client.force_login(self.pro)
        url=self.url('chat_start','oportunidade',opportunity.pk)
        self.assertContains(self.client.get(url), 'Fale com ' + self.customer.full_name)
        self.assertEqual(self.client.post(url,{'body':'Posso ajudar?','key':uuid.uuid4()}).status_code,302)
        c=Conversation.objects.get()
        services.act(self.customer,c.pk,'accept')
        self.client.force_login(self.customer)
        self.assertEqual(self.client.get(self.url('chat_report',c.pk,c.messages.filter(kind='text').first().pk)).status_code,200)
        for user in (self.customer,self.pro):
            self.client.force_login(user)
            for name in ('chat_inbox','dashboard','pilot_verification','privacy'):
                self.assertEqual(self.client.get(self.url(name)).status_code,200,name)
        self.assertEqual(self.client.get(self.url('opportunity_contact',opportunity.pk)).status_code,404)


@override_settings(TINIR_CHAT_ENABLED=True)
@skipUnless(connection.vendor=='postgresql','Row locks require PostgreSQL')
class ChatConcurrencyTests(ChatFixtures, TransactionTestCase):
    def parallel(self, *jobs):
        barrier=Barrier(len(jobs))
        def run(job):
            close_old_connections()
            try:
                with connection.cursor() as cursor: cursor.execute("SET lock_timeout TO '5s'")
                barrier.wait(timeout=5)
                try:return job()
                except ValidationError:return 'rejected'
            finally:connections.close_all()
        with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
            futures=[pool.submit(run,j) for j in jobs]
            return [f.result(timeout=15) for f in futures]

    def test_parallel_messages_have_distinct_order(self):
        c=self.conversation()
        self.parallel(lambda:services.send(self.customer,c.pk,'Cliente',uuid.uuid4()),lambda:services.send(self.pro,c.pk,'Pro',uuid.uuid4()))
        self.assertEqual(list(c.messages.values_list('sequence',flat=True)),[1,2,3,4])

    def test_parallel_initial_double_submit_creates_one_message(self):
        key=uuid.uuid4()
        self.parallel(*[lambda:services.start(self.customer,profile=self.profile,body='Mesmo envio',key=key)]*2)
        self.assertEqual(Conversation.objects.count(),1);self.assertEqual(Message.objects.count(),1)

    def test_booking_confirmation_with_message_does_not_deadlock(self):
        item=self.request();c=Conversation.objects.get();services.act(self.pro,c.pk,'accept')
        self.parallel(lambda:agenda.change_booking(self.pro,item.pk,'confirm'),lambda:services.send(self.customer,c.pk,'Obrigada',uuid.uuid4()))
        item.refresh_from_db();self.assertEqual(item.status,'confirmed')
        self.assertEqual(c.messages.filter(event_key=f'booking:{item.pk}:confirmed').count(),1)

    def test_booking_racing_with_purge_keeps_only_the_new_event(self):
        old = self.conversation()
        Conversation.objects.filter(pk=old.pk).update(retain_until=timezone.now()-timedelta(days=1))
        booking, _ = self.parallel(self.request, lambda: call_command('purge_chat', execute=True, stdout=io.StringIO()))
        fresh = Conversation.objects.get()
        self.assertNotEqual(fresh.pk, old.pk)
        self.assertEqual(fresh.messages.get().booking_id, booking.pk)
        self.assertEqual(Audit.objects.filter(action='expired_conversation_removed', conversation_id=old.pk).count(), 1)

    def test_block_races_with_send_without_later_messages(self):
        c=self.conversation()
        self.parallel(lambda:services.act(self.pro,c.pk,'block'),lambda:services.send(self.customer,c.pk,'Em trânsito',uuid.uuid4()))
        with self.assertRaises(ValidationError):services.send(self.customer,c.pk,'Depois do bloqueio',uuid.uuid4())
