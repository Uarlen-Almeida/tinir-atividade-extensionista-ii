from datetime import date, timedelta
from urllib.parse import quote

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .agenda_forms import AvailabilityForm, CopyWeekForm, ManualBookingForm, PublicationForm, RequestBookingForm
from .forms import AgendaSearchForm
from .models import AvailabilitySlot as Slot, Booking, ProfessionalProfile, User
from .services import agenda
from .views import public_profile_context
from messaging.services import is_blocked


def own_profile(request):
    if request.user.role != User.Role.PROFESSIONAL:
        raise PermissionDenied
    return get_object_or_404(ProfessionalProfile.objects.select_related("user"), user=request.user)


def published_profile(pk):
    return get_object_or_404(ProfessionalProfile.objects.select_related("user"), pk=pk, agenda_public=True,
                            status=ProfessionalProfile.Status.APPROVED, publish_profile=True, user__is_active=True)


def week_start(request):
    today = timezone.localdate()
    try:
        start = date.fromisoformat(request.GET.get("start", ""))
    except ValueError:
        start = today
    return max(today, min(start, today + timedelta(days=28)))


def week_data(profile, start, private=False, *, end=None):
    today = timezone.localdate()
    last_day = today + timedelta(days=agenda.AGENDA_HORIZON_DAYS)
    end = min(end or start + timedelta(days=6), last_day)
    slots = {(s.date, s.period): s for s in Slot.objects.filter(professional=profile, date__range=(start, end))}
    days = []
    for offset in range((end-start).days + 1):
        day = start + timedelta(days=offset)
        row = {"date": day, "today": day == today, "tomorrow": day == today + timedelta(days=1), "slots": []}
        for value, label in Booking.Period.choices[:2]:
            slot = slots.get((day, value))
            available = bool(slot and slot.state == Slot.State.AVAILABLE and not slot.booking_id)
            state = "available" if available else "blocked" if slot else "unknown"
            text = "Disponível" if available else "Indisponível" if slot else "Não informado"
            if private and slot:
                text = "Reservado" if slot.booking_id else slot.get_state_display()
            cell = {"period": value, "label": label, "state": state, "text": text, "available": available}
            if private:
                cell["booking_id"] = slot.booking_id if slot else None
            row["slots"].append(cell)
        row["both"] = all(s["available"] for s in row["slots"])
        row["has_booking"] = private and any(s.get("booking_id") for s in row["slots"])
        days.append(row)
    return {"days": days, "start": start, "end": end,
            "previous": max(today, start - timedelta(days=7)) if start > today else None,
            "following": start + timedelta(days=7) if end < last_day else None}


@never_cache
def public_calendar(request, pk):
    profile = published_profile(pk)
    filters = AgendaSearchForm(request.GET)
    if not filters.is_valid():
        calendar = {"days": []}
        filtered = True
    else:
        day, period = filters.cleaned_data["date"], filters.cleaned_data["period"]
        filtered = bool(day or period)
        if filtered:
            today = filters.today
            calendar = week_data(profile, day or today, end=day or today + timedelta(days=agenda.AGENDA_HORIZON_DAYS))
            periods = agenda.period_values(period) if period else []
            days = []
            for row in calendar["days"]:
                slots = [slot for slot in row["slots"] if not periods or slot["period"] in periods]
                if (periods and all(slot["available"] for slot in slots)) or (not periods and any(slot["available"] for slot in slots)):
                    days.append({**row, "slots": slots, "both": row["both"] and len(slots) == 2})
            calendar["days"] = days
        else:
            calendar = week_data(profile, week_start(request))
    return render(request, "market/agenda_week.html", {
        **public_profile_context(request.user, profile),
        "availability_filters": filters, "availability_filtered": filtered, **calendar,
    })


@never_cache
@login_required
def my_calendar(request):
    profile = own_profile(request)
    return render(request, "market/agenda_week.html", {"profile": profile, "private": True,
                  "pending_count": agenda.valid_pending().filter(professional=profile).count(),
                  **week_data(profile, week_start(request), private=True)})


def initial_selection(request):
    return {"date": request.GET.get("date", timezone.localdate().isoformat()), "period": request.GET.get("period", "morning")}


def add_errors(form, error):
    for message in error.messages:
        form.add_error(None, message)


@never_cache
@login_required
def availability_edit(request):
    profile = own_profile(request)
    form = AvailabilityForm(request.POST or None, initial=initial_selection(request))
    if request.method == "POST" and form.is_valid():
        try:
            agenda.set_availability(request.user, profile.pk, form.cleaned_data["date"], form.cleaned_data["period"], form.cleaned_data["state"])
        except ValidationError as error:
            add_errors(form, error)
        else:
            messages.success(request, "Disponibilidade salva.")
            return redirect("my_calendar")
    return render(request, "market/agenda_form.html", {"form": form, "title": "Informar disponibilidade", "submit": "Salvar disponibilidade", "back": reverse("my_calendar")})


@never_cache
@login_required
def calendar_settings(request):
    profile = own_profile(request)
    form = PublicationForm(request.POST or None, initial={"publish": profile.agenda_public})
    if request.method == "POST" and form.is_valid():
        try:
            agenda.update_settings(request.user, profile.pk, form.cleaned_data["publish"])
        except ValidationError as error:
            add_errors(form, error)
        else:
            messages.success(request, "Preferência salva. Seus compromissos continuam na sua agenda privada.")
            return redirect("my_calendar")
    return render(request, "market/agenda_form.html", {"form": form, "title": "Publicação da agenda", "submit": "Salvar preferência",
                  "hint": "O público verá apenas disponibilidade. Nomes de clientes e anotações ficam privados. Para publicar, seu perfil precisa estar aprovado e com publicação autorizada.", "back": reverse("my_calendar")})


@login_required
@require_POST
def calendar_review(request):
    profile = own_profile(request)
    agenda.update_settings(request.user, profile.pk)
    messages.success(request, "Revisão registrada. Sua disponibilidade continua atualizada.")
    return redirect("my_calendar")


@never_cache
@login_required
def calendar_copy(request):
    profile = own_profile(request)
    start = week_start(request)
    form = CopyWeekForm(request.POST or None, initial={"start": start})
    if request.method == "POST" and form.is_valid():
        start = form.cleaned_data["start"]
        try:
            count = agenda.copy_week(request.user, profile.pk, start)
        except ValidationError as error:
            add_errors(form, error)
            start = week_start(request)
        else:
            messages.success(request, f"{count} períodos copiados. Compromissos e períodos já preenchidos foram preservados.")
            return redirect("my_calendar")
    candidates = agenda.copy_candidates(profile, start)
    return render(request, "market/agenda_copy.html", {"form": form, "candidates": candidates})


@never_cache
@login_required
def booking_manual(request):
    profile = own_profile(request)
    form = ManualBookingForm(request.POST or None, initial=initial_selection(request))
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            item = agenda.manual_booking(request.user, profile.pk, data["date"], data["period"], data["private_note"], data["key"])
        except ValidationError as error:
            add_errors(form, error)
        else:
            messages.success(request, "Serviço registrado. Os períodos estão ocupados na sua agenda.")
            return redirect("booking_detail", pk=item.pk)
    return render(request, "market/agenda_form.html", {"form": form, "title": "Registrar serviço combinado", "submit": "Confirmar registro",
                  "hint": "Use para serviços combinados pelo WhatsApp ou telefone. Se já recebeu um pedido no site, confirme esse pedido na aba Pedidos.", "back": reverse("my_calendar")})


@never_cache
@login_required
def booking_request(request, pk):
    if request.user.role != User.Role.CLIENT:
        raise PermissionDenied
    profile = published_profile(pk)
    initial = initial_selection(request)
    if "date" not in request.GET:
        initial["date"] = timezone.localdate() + timedelta(days=1)
    form = RequestBookingForm(request.POST or None, profile=profile, initial=initial)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            item = agenda.request_booking(request.user, profile.pk, data["date"], data["period"], data["service"], data["neighborhood"], data["consent"], data["key"])
        except ValidationError as error:
            add_errors(form, error)
        else:
            messages.success(request, "Pedido registrado. A reserva só estará confirmada quando o profissional aceitar.")
            return redirect("booking_detail", pk=item.pk)
    return render(request, "market/agenda_form.html", {"form": form, "title": "Solicitar reserva", "profile": profile,
                  "hint": "Confira data e períodos antes de enviar. A solicitação não garante a vaga. Seu nome será mostrado ao profissional. Combine horário, valor e detalhes na conversa. Compartilhar telefone é opcional.",
                  "submit": "Enviar pedido", "back": reverse("public_calendar", args=[pk])})


def permitted_bookings(user):
    if user.role == User.Role.PROFESSIONAL:
        return Booking.objects.filter(professional__user=user)
    if user.role == User.Role.CLIENT:
        return Booking.objects.filter(client=user)
    raise PermissionDenied


@never_cache
@login_required
def booking_list(request):
    items = permitted_bookings(request.user).select_related("professional", "client", "service", "neighborhood")
    mode = request.GET.get("show", "upcoming")
    if mode == "pending":
        items = items.filter(pk__in=agenda.valid_pending().values("pk"))
    elif mode == "history":
        items = items.filter(date__lt=timezone.localdate()).order_by("-date", "-pk")
    else:
        mode = "upcoming"
        items = items.filter(date__gte=timezone.localdate())
    page = Paginator(items, 20).get_page(request.GET.get("page"))
    return render(request, "market/agenda_bookings.html", {"page_obj": page, "mode": mode, "professional": request.user.role == User.Role.PROFESSIONAL})


@never_cache
@login_required
def booking_detail(request, pk):
    item = get_object_or_404(permitted_bookings(request.user).select_related("professional__user", "client", "service", "neighborhood"), pk=pk)
    is_owner = item.professional.user_id == request.user.pk
    whatsapp = None
    if is_owner and item.client and item.client.is_active and item.contact_consent_at:
        number = item.client.phone
    elif not is_owner and item.professional.public and item.professional.publish_phone:
        number = item.professional.user.phone
    else:
        number = None
    peer_id = item.client_id if is_owner else item.professional.user_id
    if peer_id and is_blocked(request.user.pk, peer_id):
        number = None
    if number:
        text = f"Olá! Sobre o agendamento #{item.pk} no Tinir, em {item.date:%d/%m/%Y}, {item.get_period_display().lower()}: {item.state_label.lower()}. Podemos conversar?"
        whatsapp = f"https://wa.me/{number.lstrip('+')}?text={quote(text)}"
    return render(request, "market/agenda_detail.html", {"item": item, "is_owner": is_owner, "whatsapp": whatsapp})


@login_required
@require_POST
def booking_action(request, pk, action):
    item = get_object_or_404(permitted_bookings(request.user), pk=pk)
    if action == "unshare":
        if item.client_id != request.user.pk:
            raise PermissionDenied
        Booking.objects.filter(pk=item.pk, client=request.user).update(contact_consent_at=None)
        from messaging.models import Audit
        Audit.objects.create(actor=request.user, action="booking_contact_revoked", subject_id=item.pk)
        messages.success(request, "Seu número não será mais mostrado neste agendamento. Um número já copiado não pode ser apagado remotamente.")
        return redirect("booking_detail", pk=item.pk)
    if action not in ("confirm", "decline", "cancel"):
        raise Http404
    try:
        result = agenda.change_booking(request.user, item.pk, action, release=request.POST.get("release") == "on")
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, result.state_label + ".")
    return redirect("booking_detail", pk=item.pk)
