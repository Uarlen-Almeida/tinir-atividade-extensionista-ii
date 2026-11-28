from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.urls import reverse
from django.utils import timezone

from .models import (
    AvailabilitySlot, Booking,
    ModerationLog, Neighborhood, Opportunity, PrivacyRequest,
    ProfessionalProfile, Service, UsageEvent, User,
)


@admin.register(User)
class TinirUserAdmin(UserAdmin):
    ordering = ("phone",)
    list_display = ("phone", "full_name", "role", "is_active", "is_staff")
    search_fields = ("phone", "full_name")
    fieldsets = (
        (None, {"fields": ("phone", "password")}),
        ("Identificação", {"fields": ("full_name", "role", "city", "email", "accepted_privacy_at")}),
        ("Permissões", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Datas", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("phone", "full_name", "role", "password1", "password2")}),)
    actions = ["issue_reset_link"]

    @admin.action(description="Gerar link temporário para redefinir senha (após confirmar identidade)")
    def issue_reset_link(self, request, queryset):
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
    list_display = ("display_name", "user", "status", "publish_phone", "updated_at")
    list_filter = ("status", "publish_phone")
    search_fields = ("display_name", "user__full_name", "user__phone")
    filter_horizontal = ("services", "neighborhoods")
    actions = ["approve", "hide"]

    @admin.action(description="Aprovar perfis selecionados")
    def approve(self, request, queryset):
        for profile in queryset.select_related("user"):
            profile.status = ProfessionalProfile.Status.APPROVED
            profile.approved_at = timezone.now()
            profile.save(update_fields=["status", "approved_at", "updated_at"])
            ModerationLog.objects.create(admin=request.user, resource_type="profile", resource_id=profile.pk, action="approve")

    @admin.action(description="Ocultar perfis selecionados")
    def hide(self, request, queryset):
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


@admin.register(Opportunity)
class OpportunityAdmin(admin.ModelAdmin):
    list_display = ("service", "neighborhood", "client", "status", "created_at")
    list_filter = ("status", "service")
    search_fields = ("client__full_name", "description")
    actions = ["approve", "close"]

    @admin.action(description="Publicar oportunidades selecionadas")
    def approve(self, request, queryset):
        for item in queryset:
            item.status = Opportunity.Status.APPROVED
            item.published_at = timezone.now()
            item.save(update_fields=["status", "published_at"])
            ModerationLog.objects.create(admin=request.user, resource_type="opportunity", resource_id=item.pk, action="approve")

    @admin.action(description="Encerrar oportunidades selecionadas")
    def close(self, request, queryset):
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

admin.site.register(Neighborhood)
admin.site.site_header = "Tinir — administração"

