"""All calendar writes serialize on the professional row (PostgreSQL).

Request creation also locks the client first, enforcing its global pending limit.
No other operation locks a client after a professional: lock order is stable.
GET views calculate expiry and never mutate state.
"""
from datetime import timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from messaging.services import booking_event, enabled, require_ready, is_blocked

from market.models import AvailabilitySlot as Slot, Booking, ProfessionalProfile, UsageEvent, User


AGENDA_HORIZON_DAYS = 30


def public_agenda(profile):
    return profile.agenda_public and profile.public


def valid_date(day, online=False):
    today = timezone.localdate()
    if day < today or day > today + timedelta(days=AGENDA_HORIZON_DAYS):
        raise ValidationError("Escolha uma data entre hoje e os próximos 30 dias.")
    if online and day == today:
        raise ValidationError("Para um serviço hoje, converse diretamente com o profissional.")


def period_values(period):
    if period not in Booking.Period.values:
        raise ValidationError("Escolha manhã, tarde ou dia inteiro.")
    return ["morning", "afternoon"] if period == "both" else [period]


def lock_profile(pk):
    return ProfessionalProfile.objects.select_related("user").select_for_update(of=("self",)).get(pk=pk)


def owner(profile, actor):
    if not actor.is_active or actor.role != User.Role.PROFESSIONAL or profile.user_id != actor.pk:
        raise PermissionDenied


def event(actor, action, pk):
    UsageEvent.objects.create(user=actor, action=action, resource_id=pk)


def valid_pending():
    return Booking.objects.filter(status=Booking.Status.PENDING, expires_at__gt=timezone.now(), date__gte=timezone.localdate())


def ensure_free(profile, day, periods):
    slots = list(Slot.objects.filter(professional=profile, date=day, period__in=periods))
    if len(slots) != len(periods) or any(s.state != Slot.State.AVAILABLE or s.booking_id for s in slots):
        raise ValidationError("Esse período não está mais disponível. Escolha outra opção ou converse diretamente com o profissional.")
    return slots


def close_conflicts(booking):
    periods = [*booking.periods, Booking.Period.BOTH]
    conflicts = Booking.objects.filter(
        professional=booking.professional, date=booking.date,
        period__in=periods, status=Booking.Status.PENDING,
        expires_at__gt=timezone.now(),
    ).exclude(pk=booking.pk)
    for displaced in conflicts.select_related("professional__user", "client"):
        displaced.status = Booking.Status.UNAVAILABLE
        displaced.save(update_fields=["status", "updated_at"])
        booking_event(displaced, booking.professional.user)


@transaction.atomic
def set_availability(actor, profile_id, day, period, state):
    profile = lock_profile(profile_id)
    owner(profile, actor)
    valid_date(day)
    periods = period_values(period)
    if state not in Slot.State.values:
        raise ValidationError("Escolha se pode atender nesse período.")
    if Slot.objects.filter(professional=profile, date=day, period__in=periods, booking__isnull=False).exists():
        raise ValidationError("Há uma reserva confirmada nesse período. Abra o agendamento para cancelar antes de alterar.")
    for item in periods:
        Slot.objects.update_or_create(professional=profile, date=day, period=item, defaults={"state": state})
    if state == Slot.State.BLOCKED:
        for displaced in valid_pending().filter(professional=profile, date=day, period__in=[*periods, "both"]).select_related("client", "professional__user"):
            displaced.status = Booking.Status.UNAVAILABLE
            displaced.save(update_fields=["status", "updated_at"])
            booking_event(displaced, actor)
    profile.agenda_reviewed_at = timezone.now()
    profile.save(update_fields=["agenda_reviewed_at"])
    event(actor, "agenda_disponibilidade", profile.pk)


@transaction.atomic
def update_settings(actor, profile_id, publish=None):
    profile = lock_profile(profile_id)
    owner(profile, actor)
    fields = ["agenda_reviewed_at"]
    if publish is not None:
        if publish and not profile.public:
            raise ValidationError("Para publicar a agenda, seu perfil precisa estar aprovado e com publicação autorizada.")
        profile.agenda_public = publish
        fields.append("agenda_public")
    profile.agenda_reviewed_at = timezone.now()
    profile.save(update_fields=fields)
    event(actor, "agenda_revisada", profile.pk)


def copy_candidates(profile, start):
    today = timezone.localdate()
    sources = Slot.objects.filter(professional=profile, date__range=(start, start + timedelta(days=6)), booking__isnull=True)
    occupied = set(Slot.objects.filter(professional=profile, date__range=(start + timedelta(days=7), start + timedelta(days=13))).values_list("date", "period"))
    return [(s, s.date + timedelta(days=7)) for s in sources
            if today <= s.date + timedelta(days=7) <= today + timedelta(days=30)
            and (s.date + timedelta(days=7), s.period) not in occupied]


@transaction.atomic
def copy_week(actor, profile_id, start):
    profile = lock_profile(profile_id)
    owner(profile, actor)
    valid_date(start)
    candidates = copy_candidates(profile, start)
    for source, target in candidates:
        Slot.objects.create(professional=profile, date=target, period=source.period, state=source.state)
    profile.agenda_reviewed_at = timezone.now()
    profile.save(update_fields=["agenda_reviewed_at"])
    event(actor, "agenda_semana_copiada", profile.pk)
    return len(candidates)


def existing_request(key, actor, profile, day, period, manual):
    prior = Booking.objects.filter(request_key=key).first()
    if prior:
        permitted = prior.professional_id == profile.pk and prior.manual == manual
        permitted = permitted and (manual or prior.client_id == actor.pk)
        if not permitted or prior.date != day or prior.period != period:
            raise ValidationError("Este formulário já foi usado. Abra um novo agendamento.")
    return prior


@transaction.atomic
def request_booking(actor, profile_id, day, period, service, neighborhood, consent, key):
    actor = User.objects.select_for_update(no_key=True).get(pk=actor.pk)
    if actor.role != User.Role.CLIENT or not actor.is_active:
        raise PermissionDenied
    profile = lock_profile(profile_id)
    if not public_agenda(profile):
        raise ValidationError("Esta agenda não está recebendo novos pedidos. Consulte outro profissional.")
    valid_date(day, online=True)
    periods = period_values(period)
    prior = existing_request(key, actor, profile, day, period, False)
    if prior:
        return prior
    if enabled():
        require_ready(actor)
        require_ready(profile.user)
    if is_blocked(actor.pk, profile.user_id):
        raise ValidationError("Não é possível enviar novos pedidos a este contato.")
    if not profile.services.filter(pk=service.pk, active=True).exists() or not profile.neighborhoods.filter(pk=neighborhood.pk, active=True).exists():
        raise ValidationError("Escolha um serviço e bairro atendidos por este profissional.")
    ensure_free(profile, day, periods)
    pending = valid_pending().filter(client=actor)
    if pending.count() >= 5:
        raise ValidationError("Você já tem 5 pedidos aguardando resposta. Acompanhe ou cancele um deles antes de enviar outro.")
    overlap = Booking.objects.filter(client=actor, professional=profile, date=day, period__in=[*periods, "both"])
    if overlap.filter(status=Booking.Status.CONFIRMED).exists() or pending.filter(pk__in=overlap.values("pk")).exists():
        raise ValidationError("Você já tem um pedido ou reserva nesse período. Consulte Meus agendamentos.")
    item = Booking.objects.create(
        professional=profile, client=actor, date=day, period=period, service=service,
        neighborhood=neighborhood, contact_consent_at=timezone.now() if consent else None,
        expires_at=timezone.now() + timedelta(hours=24), request_key=key,
    )
    booking_event(item, actor)
    event(actor, "agenda_pedido_enviado", item.pk)
    return item


@transaction.atomic
def manual_booking(actor, profile_id, day, period, note, key):
    profile = lock_profile(profile_id)
    owner(profile, actor)
    valid_date(day)
    periods = period_values(period)
    prior = existing_request(key, actor, profile, day, period, True)
    if prior:
        return prior
    if len(note) > 160:
        raise ValidationError("Use até 160 caracteres na referência privada.")
    if Slot.objects.filter(professional=profile, date=day, period__in=periods, booking__isnull=False).exists():
        raise ValidationError("Já existe uma reserva nesse período. Confira sua agenda.")
    item = Booking.objects.create(professional=profile, date=day, period=period,
                                  status=Booking.Status.CONFIRMED, manual=True,
                                  private_note=note, request_key=key)
    for value in periods:
        Slot.objects.update_or_create(professional=profile, date=day, period=value,
                                      defaults={"state": Slot.State.BLOCKED, "booking": item})
    close_conflicts(item)
    event(actor, "agenda_servico_manual", item.pk)
    return item


@transaction.atomic
def change_booking(actor, booking_id, action, release=False):
    profile_id = Booking.objects.values_list("professional_id", flat=True).get(pk=booking_id)
    profile = lock_profile(profile_id)
    item = Booking.objects.select_related("client").get(pk=booking_id)
    is_owner = actor.is_active and actor.role == User.Role.PROFESSIONAL and profile.user_id == actor.pk
    is_client = actor.is_active and actor.role == User.Role.CLIENT and item.client_id == actor.pk
    if not (is_owner or is_client):
        raise PermissionDenied
    if action not in ("confirm", "decline", "cancel") or (action != "cancel" and not is_owner):
        raise PermissionDenied
    if action == "confirm" and item.status == Booking.Status.CONFIRMED:
        return item
    if action == "cancel" and item.status == Booking.Status.CANCELLED:
        return item
    if item.date < timezone.localdate():
        raise ValidationError("Este agendamento já está no histórico.")
    if action == "cancel":
        if not item.can_cancel:
            raise ValidationError("Este pedido já foi encerrado ou expirou.")
        Slot.objects.filter(booking=item).update(booking=None, state=Slot.State.AVAILABLE if is_owner and release else Slot.State.BLOCKED)
        item.status = Booking.Status.CANCELLED
    else:
        if not item.awaiting_response:
            raise ValidationError("Este pedido já foi respondido ou expirou. Atualize a página.")
        if action == "decline":
            item.status = Booking.Status.DECLINED
        else:
            if not profile.public or not item.client or not item.client.is_active:
                raise ValidationError("O perfil ou a conta do cliente não está ativo para confirmar este pedido.")
            slots = ensure_free(profile, item.date, item.periods)
            Slot.objects.filter(pk__in=[s.pk for s in slots]).update(booking=item)
            item.status = Booking.Status.CONFIRMED
            close_conflicts(item)
    item.save(update_fields=["status", "updated_at"])
    booking_event(item, actor)
    event(actor, "agenda_" + action, item.pk)
    return item
