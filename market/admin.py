from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.urls import reverse, path
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import router
from django.db.models import Exists, OuterRef
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.html import format_html
from django.utils import timezone

from .models import (
    AvailabilitySlot, Booking,
    ModerationLog, Neighborhood, Opportunity, PrivacyRequest,
    ProfessionalProfile, Service, UsageEvent, User,
)


@admin.register(User)
class TinirUserAdmin(UserAdmin):
    change_list_template = "admin/market/user/change_list.html"
    ordering = ("phone",)
    list_display = ("phone", "full_name", "role", "is_active", "is_staff", "participant_status", "participant_tools")
    list_filter = ("role", "is_active", "is_staff", "is_superuser", "groups")
    search_fields = ("phone", "full_name")
    readonly_fields = ("contact_verified_at", "pilot_verified_at", "pilot_verified_by", "verification_method", "participant_tools")
    fieldsets = (
        (None, {"fields": ("phone", "password")}),
        ("Identificação", {"fields": ("full_name", "role", "city", "email", "accepted_privacy_at")}),
        ("Piloto", {"fields": ("contact_verified_at", "pilot_verified_at", "pilot_verified_by", "verification_method", "participant_tools")}),
        ("Permissões", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Datas", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("phone", "full_name", "role", "password1", "password2")}),)
    actions = ["issue_reset_link"]

    def get_urls(self):
        return [path("<int:user_id>/validar/", self.admin_site.admin_view(self.validate_view), name="market_user_validate"),
                path("<int:user_id>/revogar/", self.admin_site.admin_view(self.revoke_view), name="market_user_revoke")] + super().get_urls()

    @admin.display(description="Validação do piloto")
    def participant_tools(self, obj):
        if not obj or not obj.pk:
            return "Salve a conta primeiro."
        if obj.role not in (User.Role.CLIENT, User.Role.PROFESSIONAL):
            return "Conta administrativa: validação de participante não se aplica."
        return format_html('<a href="{}">Validar participante</a> · <a href="{}">Revogar validação</a>',
                           reverse("admin:market_user_validate", args=[obj.pk]), reverse("admin:market_user_revoke", args=[obj.pk]))

    @admin.display(description="Participação no piloto")
    def participant_status(self, obj):
        if obj.role not in (User.Role.CLIENT, User.Role.PROFESSIONAL):
            return "Não se aplica"
        return "Confirmada" if obj.pilot_ready else "Pendente"

    def validate_view(self, request, user_id):
        return self.verification_view(request, user_id, False)

    def revoke_view(self, request, user_id):
        return self.verification_view(request, user_id, True)

    def verification_view(self, request, user_id, revoke):
        from messaging.forms import VerificationForm, RevokeForm
        from messaging.services import verify_participant
        if not request.user.has_perm("market.validate_participant"):
            raise PermissionDenied
        participant = get_object_or_404(User, pk=user_id)
        profile = ProfessionalProfile.objects.filter(user=participant).first()
        profile_admin = self.admin_site._registry.get(ProfessionalProfile)
        context = {
            **self.admin_site.each_context(request),
            "participant": participant,
            "title": "Revogar validação" if revoke else "Validar participante",
            "submit": "Revogar validação" if revoke else "Registrar validação",
            "profile": profile,
            "can_view_profile": bool(profile and profile_admin and profile_admin.has_view_or_change_permission(request, profile)),
            "can_list_users": self.has_view_or_change_permission(request),
        }
        # Keep the service authorization in place; explain invalid targets before
        # showing a form that the service would refuse on submission.
        if participant.role not in (User.Role.CLIENT, User.Role.PROFESSIONAL):
            context["blocked_reason"] = "Esta é uma conta administrativa. A validação do piloto se aplica somente a clientes e profissionais. Selecione a conta da pessoa que deseja validar."
        elif participant.pk == request.user.pk:
            context["blocked_reason"] = "Você não pode validar ou revogar a validação da própria conta. Peça a outra pessoa autorizada da organização para realizar essa revisão."
        if "blocked_reason" in context:
            return render(request, "admin/messaging/verify.html", context, status=403)
        form = (RevokeForm if revoke else VerificationForm)(request.POST or None)
        if request.method == "POST" and form.is_valid():
            try:
                verify_participant(request.user, user_id, form.cleaned_data.get("method", ""), form.cleaned_data["reason"], revoke=revoke)
            except ValidationError as error:
                form.add_error(None, error)
            else:
                self.message_user(request, "Validação atualizada. A ação foi registrada na auditoria.")
                if profile and profile.status == ProfessionalProfile.Status.PENDING:
                    self.message_user(request, "O perfil profissional continua em análise. Para liberar sua publicação, revise-o em Perfis profissionais.", level="warning")
                return redirect("admin:market_user_changelist")
        return render(request, "admin/messaging/verify.html", {**context, "form": form})

    @admin.action(description="Gerar link temporário para redefinir senha (após confirmar identidade)", permissions=["change"])
    def issue_reset_link(self, request, queryset):
        if not self.has_change_permission(request):
            raise PermissionDenied
        if queryset.count() != 1:
            self.message_user(request, "Selecione uma única conta por vez.", level="error")
            return
        user = queryset.get()
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        link = request.build_absolute_uri(reverse("password_reset_confirm", args=[uid, token]))
        self.message_user(request, f"Após confirmar a identidade da pessoa por canal conhecido, envie este link. Ele expira em 1 hora: {link}")


@admin.register(ProfessionalProfile)
class ProfileAdmin(admin.ModelAdmin):
    readonly_fields = ("agenda_public", "agenda_reviewed_at")
    list_display = ("display_name", "user", "status", "publish_profile", "publish_phone", "updated_at")
    list_filter = ("status", "publish_profile", "publish_phone")
    search_fields = ("display_name", "user__full_name", "user__phone")
    filter_horizontal = ("services", "neighborhoods")
    actions = ["approve", "hide"]

    @admin.action(description="Aprovar perfis selecionados", permissions=["change"])
    def approve(self, request, queryset):
        if not self.has_change_permission(request):
            raise PermissionDenied
        for profile in queryset.select_related("user"):
            profile.status = ProfessionalProfile.Status.APPROVED
            profile.approved_at = timezone.now()
            profile.save(update_fields=["status", "approved_at", "updated_at"])
            ModerationLog.objects.create(admin=request.user, resource_type="profile", resource_id=profile.pk, action="approve")

    @admin.action(description="Ocultar perfis selecionados", permissions=["change"])
    def hide(self, request, queryset):
        if not self.has_change_permission(request):
            raise PermissionDenied
        for profile in queryset:
            profile.status = ProfessionalProfile.Status.HIDDEN
            profile.save(update_fields=["status", "updated_at"])
            ModerationLog.objects.create(admin=request.user, resource_type="profile", resource_id=profile.pk, action="hide")

    def save_model(self, request, obj, form, change):
        prior = ProfessionalProfile.objects.filter(pk=obj.pk).values_list("status", flat=True).first() if change else None
        if obj.status == ProfessionalProfile.Status.APPROVED and not obj.approved_at:
            obj.approved_at = timezone.now()
        super().save_model(request, obj, form, change)
        if prior != obj.status:
            ModerationLog.objects.create(admin=request.user, resource_type="profile", resource_id=obj.pk, action=obj.status)


class OpportunityAdminForm(forms.ModelForm):
    class Meta:
        model = Opportunity
        exclude = ("period",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk or self.instance.service_date:
            for field in ("service_date", "service_period"):
                if field in self.fields:
                    self.fields[field].required = True


@admin.register(Opportunity)
class OpportunityAdmin(admin.ModelAdmin):
    form = OpportunityAdminForm
    list_display = ("service", "neighborhood", "scheduled_for", "client", "status", "created_at")
    list_filter = ("status", "service", "service_period")
    readonly_fields = ("scheduled_for",)
    search_fields = ("client__full_name", "description")
    actions = ["approve", "close"]

    @admin.display(description="Quando precisa", ordering="service_date")
    def scheduled_for(self, obj):
        return obj.schedule_label

    @admin.action(description="Publicar oportunidades selecionadas", permissions=["change"])
    def approve(self, request, queryset):
        if not self.has_change_permission(request):
            raise PermissionDenied
        for item in queryset:
            item.status = Opportunity.Status.APPROVED
            item.published_at = timezone.now()
            item.save(update_fields=["status", "published_at"])
            ModerationLog.objects.create(admin=request.user, resource_type="opportunity", resource_id=item.pk, action="approve")

    @admin.action(description="Encerrar oportunidades selecionadas", permissions=["change"])
    def close(self, request, queryset):
        if not self.has_change_permission(request):
            raise PermissionDenied
        for item in queryset:
            item.status = Opportunity.Status.CLOSED
            item.closed_at = timezone.now()
            item.save(update_fields=["status", "closed_at"])
            ModerationLog.objects.create(admin=request.user, resource_type="opportunity", resource_id=item.pk, action="close")

    def save_model(self, request, obj, form, change):
        prior = Opportunity.objects.filter(pk=obj.pk).values_list("status", flat=True).first() if change else None
        if obj.status == Opportunity.Status.APPROVED and not obj.published_at:
            obj.published_at = timezone.now()
        super().save_model(request, obj, form, change)
        if prior != obj.status:
            ModerationLog.objects.create(admin=request.user, resource_type="opportunity", resource_id=obj.pk, action=obj.status)


@admin.register(UsageEvent)
class UsageEventAdmin(admin.ModelAdmin):
    list_display = ("user_name", "action", "resource_id", "occurred_at")
    list_filter = ("action", "occurred_at")
    search_fields = ("user__full_name", "user__phone")
    readonly_fields = ("user", "action", "resource_id", "occurred_at")

    def user_name(self, obj):
        return obj.user.full_name
    user_name.short_description = "Nome do usuário"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(PrivacyRequest)
class PrivacyRequestAdmin(admin.ModelAdmin):
    list_display = ("user", "kind", "created_at", "resolved_at")
    readonly_fields = ("user", "kind", "detail", "created_at")


@admin.register(ModerationLog)
class ModerationLogAdmin(admin.ModelAdmin):
    list_display = ("admin", "resource_type", "resource_id", "action", "created_at")
    readonly_fields = ("admin", "resource_type", "resource_id", "action", "reason", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


admin.site.register(Service)


class AgendaReadOnlyAdmin(admin.ModelAdmin):
    """All writes must go through the calendar services, including cancellations."""
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Booking)
class BookingAdmin(AgendaReadOnlyAdmin):
    list_display = ("id", "professional", "date", "period", "state_label", "manual")
    list_filter = ("status", "manual", "date")


@admin.register(AvailabilitySlot)
class SlotAdmin(AgendaReadOnlyAdmin):
    list_display = ("professional", "date", "period", "state", "booking")
    list_filter = ("date", "state")

@admin.register(Neighborhood)
class NeighborhoodAdmin(admin.ModelAdmin):
    list_display = ("name", "active", "in_use")
    list_filter = ("active",)
    search_fields = ("name",)
    fields = ("name", "active")
    actions = None

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            has_profiles=Exists(ProfessionalProfile.objects.filter(neighborhoods=OuterRef("pk"))),
            has_opportunities=Exists(Opportunity.objects.filter(neighborhood=OuterRef("pk"))),
            has_bookings=Exists(Booking.objects.filter(neighborhood=OuterRef("pk"))),
        )

    @admin.display(boolean=True, description="Em uso")
    def in_use(self, obj):
        return obj.has_profiles or obj.has_opportunities or obj.has_bookings

    def get_deleted_objects(self, objs, request):
        # The admin runs POST deletion inside a transaction. Lock each bairro
        # before rechecking relations, including the many-to-many profile links
        # Django would otherwise remove automatically.
        db = router.db_for_write(Neighborhood)
        ids = [obj.pk for obj in objs]
        if request.method == "POST":
            locked = Neighborhood.objects.using(db).select_for_update().filter(pk__in=ids).order_by("pk")
            list(locked.values_list("pk", flat=True))

        blockers = []
        if ProfessionalProfile.objects.using(db).filter(neighborhoods__in=ids).exists():
            blockers.append("Perfis de profissionais")
        if Opportunity.objects.using(db).filter(neighborhood_id__in=ids).exists():
            blockers.append("Oportunidades de serviço")
        if Booking.objects.using(db).filter(neighborhood_id__in=ids).exists():
            blockers.append("Agendamentos")
        if blockers:
            return [], {}, set(), blockers
        return super().get_deleted_objects(objs, request)

