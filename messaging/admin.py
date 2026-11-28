from django import forms
from django.contrib import admin
from django.db import transaction
from django.utils import timezone
from django.utils.html import format_html

from .models import Audit, Conversation, Report
from .services import retention


class ReportReviewForm(forms.ModelForm):
    close = forms.BooleanField(label="Concluir análise desta denúncia", required=False)

    class Meta:
        model = Report
        fields = ["resolution"]

    def clean(self):
        data = super().clean()
        if data.get("close") and not (data.get("resolution") or "").strip():
            self.add_error("resolution", "Registre a providência tomada antes de concluir.")
        return data


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    form = ReportReviewForm
    list_display = ("id", "reason", "created_at", "resolved_at")
    list_filter = ("reason", "resolved_at")
    readonly_fields = ("reporter", "reason", "detail", "reported_text", "created_at", "resolved_at", "resolved_by")
    fields = (*readonly_fields, "resolution", "close")
    actions = None

    def has_module_permission(self, request):
        return request.user.has_perm("messaging.review_report")

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm("messaging.review_report")

    def has_change_permission(self, request, obj=None):
        return request.user.has_perm("messaging.review_report")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related("message", "message__sender") if self.has_view_permission(request) else qs.none()

    @admin.display(description="Mensagem encaminhada pelo participante")
    def reported_text(self, obj):
        return format_html("<p><strong>{}</strong> · {}</p><div style='white-space:pre-wrap'>{}</div>",
                           obj.message.sender.full_name, timezone.localtime(obj.message.created_at).strftime("%d/%m/%Y %H:%M"), obj.message.body)

    def change_view(self, request, object_id, form_url="", extra_context=None):
        if self.has_view_permission(request):
            report = self.get_object(request, object_id)
            if report:
                Audit.objects.create(actor=request.user, action="report_accessed", subject_id=report.pk, conversation_id=report.conversation_id)
        return super().change_view(request, object_id, form_url, extra_context)

    def save_model(self, request, obj, form, change):
        with transaction.atomic():
            c = Conversation.objects.select_for_update().get(pk=obj.conversation_id)
            prior = Report.objects.select_for_update().get(pk=obj.pk)
            prior.resolution = obj.resolution
            if form.cleaned_data.get("close") and prior.resolved_at is None:
                prior.resolved_at = timezone.now()
                prior.resolved_by = request.user
                c.retain_until = max(c.retain_until, retention())
                c.save(update_fields=["retain_until"])
            prior.save(update_fields=["resolution", "resolved_at", "resolved_by"])
            Audit.objects.create(actor=request.user, action="report_reviewed", subject_id=prior.pk, conversation_id=c.pk)


@admin.register(Audit)
class AuditAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "subject_id")
    list_filter = ("action", "created_at")
    readonly_fields = ("actor", "action", "conversation_id", "subject_id", "detail", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

# Conversations and Messages are deliberately not registered in the admin.
# Moderators only receive the individual message selected in a report.
