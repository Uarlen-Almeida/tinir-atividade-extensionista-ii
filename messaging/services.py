"""Private messaging. Every mutation checks membership on the server.

Lock order: sorted participant user rows, then conversation. Calendar events only
lock the conversation (calendar owns its client/profile locks). No message body
is written to audit/access logs. All timestamps and authors come from the server.
"""
import uuid
from datetime import datetime, time, timedelta

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.http import Http404

from market.models import Booking, Opportunity, ProfessionalProfile, User
from market.services.opportunities import publish_waiting_opportunities, published_opportunities
from .models import Audit, Block, Conversation, Message, Report


def enabled():
    return settings.TINIR_CHAT_ENABLED


def require_ready(user):
    if not user.pilot_ready:
        raise ValidationError("A organização precisa confirmar o contato e a participação no piloto antes de continuar.")


def is_blocked(a, b):
    return Block.objects.filter(Q(blocker_id=a, blocked_id=b) | Q(blocker_id=b, blocked_id=a)).exists()


def membership(c, user):
    if not user.is_active or user.pk not in (c.client_id, c.professional_id):
        raise PermissionDenied


def visible_to(user):
    return Conversation.objects.filter(Q(client=user) | Q(professional=user)).filter(
        Q(retain_until__gt=timezone.now()) | Q(reports__resolved_at__isnull=True, reports__pk__isnull=False)
    ).distinct()


def _expired(c):
    # Decide after locking: a pending report holds the history even past its date.
    return c.retain_until <= timezone.now() and not c.reports.filter(resolved_at__isnull=True).exists()


def participant_name(user):
    if user.role == User.Role.PROFESSIONAL:
        profile = ProfessionalProfile.objects.filter(user=user).first()
        if profile:
            return profile.display_name
    return user.full_name


def retention(until=None):
    return (until or timezone.now()) + timedelta(days=settings.TINIR_CHAT_RETENTION_DAYS)


def _lock_people(client_id, professional_id):
    return {u.pk: u for u in User.objects.select_for_update(no_key=True).filter(pk__in=[client_id, professional_id]).order_by("pk")}


def _lock_existing(actor, conversation_id):
    try:
        c = visible_to(actor).get(pk=conversation_id)
        people = _lock_people(c.client_id, c.professional_id)
        c = Conversation.objects.select_for_update(no_key=True).get(pk=c.pk)
    except Conversation.DoesNotExist:
        raise Http404
    if _expired(c):
        raise Http404
    membership(c, people[actor.pk])
    c.client = people[c.client_id]
    c.professional = people[c.professional_id]
    return c


def _can_send(c, actor):
    if not enabled():
        raise ValidationError("As conversas estão pausadas neste momento.")
    membership(c, actor)
    require_ready(c.client)
    require_ready(c.professional)
    if c.client.role != User.Role.CLIENT or c.professional.role != User.Role.PROFESSIONAL:
        raise ValidationError("O tipo de conta mudou. Peça ajuda à organização.")
    if is_blocked(c.client_id, c.professional_id):
        raise ValidationError("O envio está bloqueado nesta conversa. O histórico continua disponível.")
    if c.status == Conversation.Status.DECLINED:
        raise ValidationError("O pedido de conversa foi recusado.")
    if c.status == Conversation.Status.PENDING:
        if c.initiated_by_id != actor.pk or c.messages.filter(kind=Message.Kind.TEXT).exists():
            raise ValidationError("Aguarde a outra pessoa aceitar o pedido de conversa.")


def _append(c, actor, body, *, key=None, event_key=None, booking=None):
    now = timezone.now()
    c.sequence += 1
    c.updated_at = now
    c.retain_until = max(c.retain_until, retention(now))
    if booking:
        end = timezone.make_aware(datetime.combine(booking.date, time.max))
        c.retain_until = max(c.retain_until, retention(end))
    c.save(update_fields=["sequence", "updated_at", "retain_until"])
    return Message.objects.create(conversation=c, sender=actor, sequence=c.sequence, body=body,
                                  kind=Message.Kind.EVENT if event_key else Message.Kind.TEXT,
                                  request_key=key, event_key=event_key, booking=booking)


def _send(c, actor, body, key):
    body = (body or "").strip()
    if not body or len(body) > 2000:
        raise ValidationError("Escreva uma mensagem de até 2.000 caracteres.")
    try:
        key = uuid.UUID(str(key))
    except (ValueError, TypeError, AttributeError):
        raise ValidationError("Atualize a página e tente enviar novamente.")
    prior = Message.objects.filter(request_key=key).first()
    if prior:
        if prior.conversation_id != c.pk or prior.sender_id != actor.pk or prior.body != body:
            raise ValidationError("Este envio já foi utilizado. Atualize a página.")
        return prior
    _can_send(c, actor)
    recent = Message.objects.filter(sender=actor, kind=Message.Kind.TEXT)
    if recent.filter(created_at__gt=timezone.now()-timedelta(minutes=1)).count() >= 20 or recent.filter(created_at__gt=timezone.now()-timedelta(hours=1)).count() >= 200:
        raise ValidationError("Você enviou muitas mensagens. Aguarde um pouco antes de continuar.")
    return _append(c, actor, body, key=key)


def _pair(client, professional, actor, *, allow_new=True, initiated_by=None):
    # Lock on lookup so a simultaneous purge can't remove the row before use.
    locked = Conversation.objects.select_for_update(no_key=True)
    c = locked.filter(client=client, professional=professional).first()
    if c and _expired(c):
        if not allow_new:
            return None
        old_id = c.pk
        c.delete()
        Audit.objects.create(actor=actor, action="expired_conversation_removed", conversation_id=old_id)
        c = None
    if c is None:
        if not allow_new:
            return None
        c, _ = locked.get_or_create(client=client, professional=professional,
            defaults={"initiated_by": initiated_by or actor, "retain_until": retention()})
    c.client = client
    c.professional = professional
    return c


@transaction.atomic
def start(actor, *, profile=None, opportunity=None, booking=None, body, key):
    if not enabled():
        raise ValidationError("As conversas estão pausadas neste momento.")
    if profile is not None and actor.role == User.Role.CLIENT and profile.public:
        client_id, professional_id = actor.pk, profile.user_id
    elif opportunity is not None and actor.role == User.Role.PROFESSIONAL:
        if opportunity.status != Opportunity.Status.APPROVED:
            raise PermissionDenied
        profile = ProfessionalProfile.objects.filter(user=actor).first()
        if not profile or not profile.public:
            raise PermissionDenied
        client_id, professional_id = opportunity.client_id, actor.pk
    elif booking is not None and booking.client_id and actor.pk in (booking.client_id, booking.professional.user_id):
        client_id, professional_id = booking.client_id, booking.professional.user_id
    else:
        raise PermissionDenied
    people = _lock_people(client_id, professional_id)
    client, pro = people[client_id], people[professional_id]
    actor = people[actor.pk]
    require_ready(client); require_ready(pro)
    if opportunity is not None and not published_opportunities().filter(pk=opportunity.pk).exists():
        raise PermissionDenied
    if client.role != User.Role.CLIENT or pro.role != User.Role.PROFESSIONAL or is_blocked(client.pk, pro.pk):
        raise ValidationError("Não é possível iniciar esta conversa.")
    if not visible_to(actor).filter(client=client, professional=pro).exists() and Conversation.objects.filter(initiated_by=actor, created_at__gte=timezone.now()-timedelta(days=1)).count() >= 5:
        raise ValidationError("Você já iniciou cinco conversas hoje. Aguarde para falar com outra pessoa.")
    c = _pair(client, pro, actor)
    _send(c, actor, body, key)
    return c


@transaction.atomic
def send(actor, conversation_id, body, key):
    c = _lock_existing(actor, conversation_id)
    return _send(c, actor, body, key)


@transaction.atomic
def act(actor, conversation_id, action, through=0):
    c = _lock_existing(actor, conversation_id)
    other = c.other(actor)
    if action == "read":
        field = c.read_field(actor)
        try:
            through = max(0, min(int(through), c.sequence))
        except (TypeError, ValueError, OverflowError):
            raise ValidationError("Posição de leitura inválida.")
        setattr(c, field, max(getattr(c, field), through))
        c.save(update_fields=[field])
        return c
    if action in ("accept", "decline"):
        if c.initiated_by_id == actor.pk:
            raise PermissionDenied
        if not enabled():
            raise ValidationError("As conversas estão pausadas neste momento.")
        if action == "accept":
            require_ready(c.client); require_ready(c.professional)
            if is_blocked(c.client_id, c.professional_id):
                raise ValidationError("Desbloqueie o contato antes de aceitar.")
        target = Conversation.Status.OPEN if action == "accept" else Conversation.Status.DECLINED
        if c.status != target:
            c.status = target
            c.save(update_fields=["status"])
            _append(c, actor, "Pedido de conversa aceito." if action == "accept" else "Pedido de conversa recusado.", event_key=f"conversation:{c.pk}:{uuid.uuid4()}")
    elif action == "block":
        Block.objects.get_or_create(blocker=actor, blocked=other)
        setattr(c, c.share_field(actor), False)
        number_field = "client_shared_number" if actor.pk == c.client_id else "professional_shared_number"
        setattr(c, number_field, "")
        c.save(update_fields=[c.share_field(actor), number_field])
    elif action == "unblock":
        Block.objects.filter(blocker=actor, blocked=other).delete()
    elif action in ("share", "unshare"):
        if action == "share":
            _can_send(c, actor)
            if c.status != Conversation.Status.OPEN:
                raise ValidationError("A conversa precisa ser aceita antes de compartilhar o contato.")
        field = c.share_field(actor)
        setattr(c, field, action == "share")
        number_field = "client_shared_number" if actor.pk == c.client_id else "professional_shared_number"
        setattr(c, number_field, c.other(other).phone if action == "share" else "")
        c.save(update_fields=[field, number_field])
    else:
        raise PermissionDenied
    Audit.objects.create(actor=actor, action=f"chat_{action}", conversation_id=c.pk)
    return c


@transaction.atomic
def report(actor, conversation_id, message_id, reason, detail=""):
    c = _lock_existing(actor, conversation_id)
    message = c.messages.filter(pk=message_id, kind=Message.Kind.TEXT).exclude(sender=actor).first()
    if not message or reason not in Report.Reason.values or len(detail) > 1000:
        raise ValidationError("Selecione uma mensagem recebida e informe o motivo.")
    old = Report.objects.filter(reporter=actor, message=message).first()
    if old:
        return old
    if Report.objects.filter(reporter=actor, created_at__gt=timezone.now()-timedelta(days=1)).count() >= 5:
        raise ValidationError("Você já enviou cinco denúncias hoje. Aguarde a análise da organização.")
    item = Report.objects.create(conversation=c, reporter=actor, message=message, reason=reason, detail=detail.strip())
    c.retain_until = max(c.retain_until, retention())
    c.save(update_fields=["retain_until"])
    Audit.objects.create(actor=actor, action="report_created", conversation_id=c.pk, subject_id=item.pk)
    return item


@transaction.atomic
def booking_event(item, actor):
    """Calendar calls this in its transaction; never changes the booking itself."""
    if not enabled() or not item.client_id or item.manual:
        return
    client, professional = item.client, item.professional.user
    allow_new = client.pilot_ready and professional.pilot_ready and not is_blocked(client.pk, professional.pk)
    c = _pair(client, professional, actor, allow_new=allow_new, initiated_by=client)
    if c is None:
        return
    event_key = f"booking:{item.pk}:{item.status}"
    if not Message.objects.filter(event_key=event_key).exists():
        text = f"Agendamento #{item.pk} · {item.date:%d/%m/%Y} · {item.get_period_display()}: {item.get_status_display()}."
        _append(c, actor, text, event_key=event_key, booking=item)


@transaction.atomic
def verify_participant(admin, user_id, method, reason, *, revoke=False):
    if not admin.is_active or not admin.is_staff or not admin.has_perm("market.validate_participant"):
        raise PermissionDenied
    user = User.objects.select_for_update(no_key=True).get(pk=user_id)
    if user.pk == admin.pk:
        raise PermissionDenied("A confirmação deve ser feita por outra pessoa autorizada.")
    if user.role not in (User.Role.CLIENT, User.Role.PROFESSIONAL):
        raise ValidationError("Valide somente clientes e profissionais do piloto.")
    if not reason.strip() or len(reason) > 300:
        raise ValidationError("Registre uma justificativa de até 300 caracteres, sem documentos ou dados sensíveis.")
    if not revoke and method not in ("known_contact", "in_person"):
        raise ValidationError("Selecione como o contato e a participação foram confirmados.")
    user.contact_verified_at = user.pilot_verified_at = None if revoke else timezone.now()
    user.pilot_verified_by = None if revoke else admin
    user.verification_method = "" if revoke else method
    user.save(update_fields=["contact_verified_at", "pilot_verified_at", "pilot_verified_by", "verification_method"])
    if not revoke and user.role == User.Role.CLIENT:
        publish_waiting_opportunities(user.pk)
    Audit.objects.create(actor=admin, subject_id=user.pk, action="participant_revoked" if revoke else "participant_verified", detail=reason)
    return user
