from datetime import timedelta
from urllib.parse import quote, urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView, PasswordResetConfirmView, PasswordResetCompleteView
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Exists, F, OuterRef, Q
from django.http import HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache

from messaging.models import Block
from messaging.services import is_blocked

from .forms import OpportunityForm, OpportunitySearchForm, PhoneAuthenticationForm, PrivacyRequestForm, ProfileForm, ProfileSearchForm, RegisterForm
from .models import AvailabilitySlot, Opportunity, ProfessionalProfile, UsageEvent, User
from .services.agenda import AGENDA_HORIZON_DAYS, period_values
from .services.opportunities import published_opportunities


def record(request, action, resource_id=None):
    if request.user.is_authenticated:
        UsageEvent.objects.create(user=request.user, action=action, resource_id=resource_id)


def home(request):
    profiles = ProfessionalProfile.objects.filter(
        status=ProfessionalProfile.Status.APPROVED, publish_profile=True, user__is_active=True,
    ).prefetch_related("services", "neighborhoods").order_by("-approved_at")[:3]
    return render(request, "market/home.html", {"profiles": profiles})


def profile_list(request):
    profiles = ProfessionalProfile.objects.filter(
        status=ProfessionalProfile.Status.APPROVED, publish_profile=True, user__is_active=True,
    ).select_related("user").prefetch_related("services", "neighborhoods")
    filters = ProfileSearchForm(request.GET)
    availability_query = ""
    if filters.is_valid():
        service, neighborhood, day, period = (filters.cleaned_data[key] for key in ("service", "neighborhood", "date", "period"))
        if service:
            profiles = profiles.filter(services=service)
        if neighborhood:
            profiles = profiles.filter(neighborhoods=neighborhood)
        if day or period:
            today = filters.today
            free = AvailabilitySlot.objects.filter(
                professional_id=OuterRef("pk"), state=AvailabilitySlot.State.AVAILABLE,
                booking__isnull=True, date__range=(day or today, day or today + timedelta(days=AGENDA_HORIZON_DAYS)),
            )
            if period:
                periods = period_values(period)
                free = free.filter(period__in=periods).order_by().values("date").annotate(total=Count("period")).filter(total=len(periods))
            profiles = profiles.filter(agenda_public=True).filter(Exists(free))
            availability_query = urlencode({key: value for key, value in (("date", day), ("period", period)) if value})
    else:
        profiles = profiles.none()
    record(request, "busca_executada")
    return render(request, "market/profile_list.html", {
        "profiles": profiles.distinct(),
        "filters": filters, "availability_query": availability_query,
    })


def public_profile_context(user, profile):
    own_profile = profile.user_id == user.pk
    # Visitantes podem iniciar o fluxo e entrar como clientes na etapa seguinte.
    client_actions = not user.is_authenticated or (
        not own_profile and user.role == User.Role.CLIENT and not is_blocked(user.pk, profile.user_id)
    )
    return {
        "profile": profile,
        "is_own_profile": own_profile,
        "show_booking": client_actions and profile.agenda_public,
        "show_contact": client_actions and (settings.TINIR_CHAT_ENABLED or profile.publish_phone),
    }


def profile_detail(request, pk):
    profile = get_object_or_404(
        ProfessionalProfile.objects.select_related("user").prefetch_related("services", "neighborhoods"),
        pk=pk, status=ProfessionalProfile.Status.APPROVED, publish_profile=True, user__is_active=True,
    )
    record(request, "perfil_visualizado", profile.pk)
    return render(request, "market/profile_detail.html", public_profile_context(request.user, profile))


def professional_contact(request, pk):
    profile = get_object_or_404(
        ProfessionalProfile.objects.select_related("user"), pk=pk,
        status=ProfessionalProfile.Status.APPROVED, publish_profile=True, publish_phone=True, user__is_active=True,
    )
    if profile.user_id == request.user.pk:
        return redirect("profile_detail", pk=profile.pk)
    if request.user.is_authenticated and is_blocked(request.user.pk, profile.user_id):
        raise PermissionDenied
    record(request, "contato_whatsapp_clicado", profile.pk)
    text = quote(f"Olá, {profile.display_name}! Encontrei seu perfil no Tinir e gostaria de conversar sobre um serviço.")
    return redirect(f"https://wa.me/{profile.user.phone.lstrip('+')}?text={text}")


def register(request):
    next_url = request.POST.get("next") or request.GET.get("next", "")
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        next_url = ""
    if request.user.is_authenticated:
        return redirect(next_url or "dashboard")
    if not settings.TINIR_REGISTRATION_OPEN:
        return render(request, "market/register.html", {"registration_closed": True, "next": next_url},
                      status=403 if request.method == "POST" else 200)
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Cadastro criado. Agora você pode completar seus dados.")
        return redirect(next_url or "dashboard")
    return render(request, "market/register.html", {"form": form, "next": next_url})


class TinirLoginView(LoginView):
    template_name = "market/login.html"
    authentication_form = PhoneAuthenticationForm
    redirect_authenticated_user = True


class TinirLogoutView(LogoutView):
    pass


class TinirPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = "market/reset_password.html"
    success_url = "/senha-alterada/"


class TinirPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = "market/reset_complete.html"


def _published_opportunities(professional):
    blocked = Block.objects.filter(
        Q(blocker_id=professional.pk, blocked_id=OuterRef("client_id")) |
        Q(blocked_id=professional.pk, blocker_id=OuterRef("client_id"))
    )
    return published_opportunities().filter(~Exists(blocked)).select_related(
        "service", "neighborhood",
    ).order_by(F("published_at").desc(nulls_last=True), "-pk")


@never_cache
def opportunity_list(request):
    context = {}
    if request.user.is_authenticated and request.user.role == User.Role.PROFESSIONAL:
        has_public_profile = ProfessionalProfile.objects.filter(
            user=request.user, status=ProfessionalProfile.Status.APPROVED,
            publish_profile=True, user__is_active=True,
        ).exists()
        if has_public_profile:
            form = OpportunitySearchForm(request.GET)
            opportunities = _published_opportunities(request.user)
            if form.is_valid():
                for field in ("service", "neighborhood"):
                    value = form.cleaned_data[field]
                    if value:
                        opportunities = opportunities.filter(**{field: value})
                if form.cleaned_data["date"]:
                    opportunities = opportunities.filter(service_date=form.cleaned_data["date"])
                if form.cleaned_data["period"]:
                    opportunities = opportunities.filter(service_period=form.cleaned_data["period"])
            else:
                opportunities = opportunities.none()
            context.update(filters=form, opportunity_page=Paginator(opportunities, 12).get_page(request.GET.get("page")))
    return render(request, "market/opportunity_list.html", context)


@login_required
def dashboard(request):
    if request.user.role == User.Role.PROFESSIONAL:
        profile = ProfessionalProfile.objects.filter(user=request.user).first()
        opportunities = Opportunity.objects.none()
        if profile and profile.public:
            opportunities = _published_opportunities(request.user)[:5]
        from .services.agenda import valid_pending
        pending_count = valid_pending().filter(professional=profile).count() if profile else 0
        return render(request, "market/dashboard_professional.html", {"profile": profile, "opportunities": opportunities, "pending_count": pending_count})
    if request.user.role == User.Role.CLIENT:
        items = Opportunity.objects.filter(client=request.user).select_related("service", "neighborhood")
        return render(request, "market/dashboard_client.html", {"opportunities": items, "today": timezone.localdate()})
    return redirect("admin:index")


@login_required
def profile_edit(request):
    if request.user.role != User.Role.PROFESSIONAL:
        raise PermissionDenied
    profile = ProfessionalProfile.objects.filter(user=request.user).first()
    created = profile is None
    form = ProfileForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        profile = form.save(commit=False)
        profile.user = request.user
        profile.status = ProfessionalProfile.Status.PENDING
        profile.save()
        form.save_m2m()
        record(request, "perfil_criado" if created else "perfil_atualizado", profile.pk)
        messages.success(request, "Perfil salvo e enviado para análise. Ele aparecerá na busca após aprovação, se você autorizou a publicação.")
        return redirect("dashboard")
    return render(request, "market/form_page.html", {"form": form, "title": "Meu perfil", "hint": "Seu perfil ficará público após aprovação. Bairros são áreas de atendimento, não seu endereço."})


@login_required
def opportunity_create(request):
    if request.user.role != User.Role.CLIENT:
        raise PermissionDenied
    if not request.user.pilot_ready:
        return redirect("pilot_verification")
    form = OpportunityForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.client = request.user
        item.status = Opportunity.Status.APPROVED
        item.published_at = timezone.now()
        item.save()
        record(request, "oportunidade_criada", item.pk)
        messages.success(request, "Oportunidade publicada. Profissionais com perfil aprovado já podem encontrá-la.")
        return redirect("dashboard")
    return render(request, "market/form_page.html", {"form": form, "title": "Publicar oportunidade", "hint": "Escolha o bairro, a data e o período do serviço. Combine o endereço completo diretamente com a profissional."})


@login_required
@transaction.atomic
def opportunity_edit(request, pk):
    items = Opportunity.objects.select_for_update() if request.method == "POST" else Opportunity.objects.all()
    item = get_object_or_404(items, pk=pk, client=request.user)
    if request.user.role != User.Role.CLIENT or item.status in (Opportunity.Status.CLOSED, Opportunity.Status.REJECTED):
        raise PermissionDenied
    if not request.user.pilot_ready:
        return redirect("pilot_verification")
    form = OpportunityForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        if item.status == Opportunity.Status.PENDING or not item.published_at:
            item.published_at = timezone.now()
        item.status = Opportunity.Status.APPROVED
        item.save()
        record(request, "oportunidade_atualizada", item.pk)
        messages.success(request, "Alteração salva. Sua oportunidade está publicada.")
        return redirect("dashboard")
    hint = f"Prazo informado antes: {item.period}. Selecione uma data e um período para salvar a alteração." if item.period and not item.service_date else ""
    return render(request, "market/form_page.html", {"form": form, "title": "Editar oportunidade", "hint": hint})


@login_required
def opportunity_close(request, pk):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    item = get_object_or_404(Opportunity, pk=pk, client=request.user)
    if request.user.role != User.Role.CLIENT:
        raise PermissionDenied
    item.status = Opportunity.Status.CLOSED
    item.closed_at = timezone.now()
    item.save(update_fields=["status", "closed_at"])
    record(request, "oportunidade_encerrada", item.pk)
    messages.success(request, "Oportunidade encerrada.")
    return redirect("dashboard")


@login_required
def opportunity_contact(request, pk):
    if request.user.role != User.Role.PROFESSIONAL:
        raise PermissionDenied
    profile = ProfessionalProfile.objects.filter(user=request.user, status=ProfessionalProfile.Status.APPROVED, publish_profile=True).first()
    if not profile:
        raise PermissionDenied
    item = get_object_or_404(
        published_opportunities().select_related("client", "service"), pk=pk, allow_contact=True,
    )
    if is_blocked(request.user.pk, item.client_id):
        raise PermissionDenied
    record(request, "oportunidade_visualizada", item.pk)
    record(request, "contato_oportunidade_clicado", item.pk)
    text = quote(f"Olá! Sou {profile.display_name}, diarista cadastrada no Tinir. Vi sua oportunidade de {item.service.name} e gostaria de conversar.")
    return redirect(f"https://wa.me/{item.client.phone.lstrip('+')}?text={text}")


@login_required
def privacy_request(request):
    form = PrivacyRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.user = request.user
        item.save()
        if item.kind == item.Kind.HIDE and request.user.role == User.Role.PROFESSIONAL:
            ProfessionalProfile.objects.filter(user=request.user).update(status=ProfessionalProfile.Status.HIDDEN)
        messages.success(request, "Pedido registrado. Se pediu ocultação, seu perfil já saiu da busca.")
        return redirect("dashboard")
    return render(request, "market/form_page.html", {"form": form, "title": "Meus dados", "hint": "Você pode pedir correção, ocultação ou exclusão dos dados do piloto."})


def help_page(request):
    return render(request, "market/help.html")


def safety_page(request):
    return render(request, "market/safety.html")


def privacy_page(request):
    return render(request, "market/privacy.html")

