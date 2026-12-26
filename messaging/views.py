import uuid
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, F, Q, OuterRef, Subquery
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from market.models import Booking, ProfessionalProfile, User
from market.services.opportunities import published_opportunities
from . import services
from .forms import MessageForm, ReportForm
from .models import Block, Conversation, Message
from .context_processors import unread_count


def current(request, pk):
    return get_object_or_404(services.visible_to(request.user).select_related("client", "professional"), pk=pk)


def state(c, user):
    other = c.other(user)
    blocked = services.is_blocked(c.client_id, c.professional_id)
    ready = c.client.pilot_ready and c.professional.pilot_ready
    pending_sent = c.status == "pending" and c.messages.filter(kind="text").exists()
    can_send = services.enabled() and ready and not blocked and (c.status == "open" or (c.status == "pending" and c.initiated_by_id == user.pk and not pending_sent))
    peer_snapshot = c.client_shared_number if other.pk == c.client_id else c.professional_shared_number
    own_snapshot = c.client_shared_number if user.pk == c.client_id else c.professional_shared_number
    phone = other.phone if getattr(c, c.share_field(other)) and peer_snapshot == other.phone and not blocked and other.pilot_ready else ""
    return {"status": c.status, "label": c.get_status_display(), "can_send": can_send,
            "can_share": can_send and c.status == Conversation.Status.OPEN,
            "blocked": blocked, "own_block": Block.objects.filter(blocker=user, blocked=other).exists(),
            "ready": ready, "peer_ready": other.pilot_ready, "enabled": services.enabled(), "own_share": getattr(c, c.share_field(user)) and own_snapshot == user.phone,
            "peer_phone": phone, "peer_whatsapp": "https://wa.me/" + phone.lstrip("+") if phone else "",
            "needs_response": c.initiated_by_id != user.pk and c.status != "open", "sequence": c.sequence}


def serialize(m, user):
    return {"id": m.pk, "sequence": m.sequence, "body": m.body, "kind": m.kind,
            "mine": m.sender_id == user.pk, "created_at": m.created_at.isoformat(),
            "booking_url": reverse("booking_detail", args=[m.booking_id]) if m.booking_id else "",
            "report_url": reverse("chat_report", args=[m.conversation_id, m.pk]) if m.kind == "text" and m.sender_id != user.pk else ""}


def number(value, default=0):
    try:
        n = int(value)
        if not 0 <= n <= 9223372036854775807:
            raise ValueError
        return n
    except (ValueError, TypeError, OverflowError):
        return default


def inbox_rows(user, page):
    qs = services.visible_to(user).select_related("client", "professional").annotate(
        last_body=Subquery(Message.objects.filter(conversation=OuterRef("pk")).order_by("-sequence").values("body")[:1]),
        unread=Count("messages", filter=(
            Q(client=user, messages__sequence__gt=F("client_read")) |
            Q(professional=user, messages__sequence__gt=F("professional_read"))) & ~Q(messages__sender=user), distinct=True)
    ).order_by("-updated_at", "pk")
    result = Paginator(qs, 20).get_page(page)
    for c in result:
        c.peer_name = services.participant_name(c.other(user))
    return result


@never_cache
@login_required
@require_GET
def inbox(request):
    return render(request, "messaging/chat.html", {"inbox_page": inbox_rows(request.user, request.GET.get("page"))})


@never_cache
@login_required
@require_GET
def detail(request, pk):
    c = current(request, pk)
    batch = list(c.messages.order_by("-sequence")[:50])[::-1]
    payload = [serialize(m, request.user) for m in batch]
    return render(request, "messaging/chat.html", {
        "conversation": c, "peer_name": services.participant_name(c.other(request.user)),
        "peer_validated": c.other(request.user).pilot_ready,
        "inbox_page": inbox_rows(request.user, request.GET.get("page")), "chat_state": state(c, request.user),
        "chat_messages": payload, "form": MessageForm(), "oldest": batch[0].sequence if batch else 0,
        "has_older": bool(batch and batch[0].sequence > 1), "latest_seen": batch[-1].sequence if batch else 0,
    })


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def start(request, source, pk):
    if not services.enabled():
        return render(request, "messaging/paused.html", status=503)
    obj = None
    kwargs = {}
    if source == "profissional":
        obj = get_object_or_404(ProfessionalProfile.objects.select_related("user"), pk=pk, status="approved", publish_profile=True, user__is_active=True)
        if obj.user_id == request.user.pk:
            return redirect("profile_detail", pk=obj.pk)
        if request.user.role != User.Role.CLIENT:
            raise Http404
        kwargs["profile"] = obj
        name = obj.display_name
    elif source == "oportunidade" and request.user.role == User.Role.PROFESSIONAL:
        if not ProfessionalProfile.objects.filter(
            user=request.user, status=ProfessionalProfile.Status.APPROVED, publish_profile=True,
        ).exists():
            raise Http404
        obj = get_object_or_404(published_opportunities().select_related("client"), pk=pk)
        if services.is_blocked(request.user.pk, obj.client_id):
            raise Http404
        kwargs["opportunity"] = obj
        name = obj.client.full_name
    elif source == "agendamento":
        obj = get_object_or_404(Booking.objects.select_related("client", "professional__user").filter(Q(client=request.user) | Q(professional__user=request.user)), pk=pk, client__isnull=False)
        kwargs["booking"] = obj
        name = obj.professional.display_name if request.user.pk == obj.client_id else obj.client.full_name
    else:
        raise Http404
    if "profile" in kwargs:
        pair = (request.user.pk, obj.user_id)
    elif "opportunity" in kwargs:
        pair = (obj.client_id, request.user.pk)
    else:
        pair = (obj.client_id, obj.professional.user_id)
    existing = services.visible_to(request.user).filter(client_id=pair[0], professional_id=pair[1]).first()
    if existing:
        return redirect("chat_detail", pk=existing.pk)
    form = MessageForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            c = services.start(request.user, **kwargs, body=form.cleaned_data["body"], key=form.cleaned_data["key"])
        except ValidationError as error:
            form.add_error(None, error)
        else:
            return redirect("chat_detail", pk=c.pk)
    return render(request, "messaging/start.html", {"form": form, "peer_name": name})


@never_cache
@login_required
@require_GET
def feed(request, pk):
    c = current(request, pk)
    before = number(request.GET.get("before"))
    after = number(request.GET.get("after"))
    qs = c.messages.all()
    if before:
        batch = list(qs.filter(sequence__lt=before).order_by("-sequence")[:51])
        more = len(batch) > 50
        batch = batch[:50][::-1]
    else:
        batch = list(qs.filter(sequence__gt=after).order_by("sequence")[:51])
        more = len(batch) > 50
        batch = batch[:50]
    return JsonResponse({"messages": [serialize(m, request.user) for m in batch], "more": more, "state": state(c, request.user)})


def result(request, pk, *, error=None):
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse({"ok": not bool(error), "error": " ".join(error.messages) if error else "", "next_key": str(uuid.uuid4()) if not error else None, "unread_total": min(unread_count(request.user), 99)}, status=400 if error else 200)
    if error:
        messages.error(request, " ".join(error.messages))
    return redirect("chat_detail", pk=pk)


@never_cache
@login_required
@require_POST
def send(request, pk):
    current(request, pk)
    form = MessageForm(request.POST)
    if not form.is_valid():
        error = ValidationError([str(e) for errors in form.errors.values() for e in errors])
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return result(request, pk, error=error)
        return render(request, "messaging/start.html", {"form": form, "peer_name": "esta conversa", "retry": True}, status=400)
    try:
        services.send(request.user, pk, form.cleaned_data["body"], form.cleaned_data["key"])
    except ValidationError as error:
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return result(request, pk, error=error)
        form.add_error(None, error)
        return render(request, "messaging/start.html", {"form": form, "peer_name": "esta conversa", "retry": True}, status=400)
    return result(request, pk)


@never_cache
@login_required
@require_POST
def action(request, pk, action):
    current(request, pk)
    try:
        services.act(request.user, pk, action, through=request.POST.get("through", 0))
    except ValidationError as error:
        return result(request, pk, error=error)
    return result(request, pk)


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def report(request, pk, message_id):
    c = current(request, pk)
    selected = get_object_or_404(c.messages.filter(kind="text").exclude(sender=request.user), pk=message_id)
    form = ReportForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            services.report(request.user, pk, message_id, form.cleaned_data["reason"], form.cleaned_data["detail"])
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "Denúncia registrada. A organização analisará a mensagem selecionada. Você também pode bloquear o contato.")
            return redirect("chat_detail", pk=pk)
    return render(request, "messaging/report.html", {"form": form, "selected": selected, "conversation": c})


@never_cache
@login_required
@require_GET
def verification(request):
    return render(request, "messaging/verification.html")
