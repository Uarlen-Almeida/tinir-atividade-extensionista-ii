import re
import uuid

from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models, router, transaction
from django.utils import timezone


def normalize_phone(value):
    digits = re.sub(r"\D", "", value or "")
    if digits.startswith("55") and len(digits) in (12, 13):
        digits = digits[2:]
    if len(digits) not in (10, 11) or digits[0:2] == "00":
        raise ValidationError("Informe um telefone brasileiro com DDD.")
    return "+55" + digits


class UserManager(BaseUserManager):
    def create_user(self, phone, password=None, **extra_fields):
        if not phone:
            raise ValueError("O telefone é obrigatório")
        user = self.model(phone=normalize_phone(phone), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", User.Role.ADMIN)
        if not extra_fields["is_staff"] or not extra_fields["is_superuser"]:
            raise ValueError("Superusuário requer is_staff e is_superuser")
        return self.create_user(phone, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        PROFESSIONAL = "professional", "Profissional"
        CLIENT = "client", "Cliente"
        ADMIN = "admin", "Administração"

    username = None
    first_name = None
    last_name = None
    phone = models.CharField("telefone", max_length=14, unique=True)
    full_name = models.CharField("nome completo", max_length=120)
    role = models.CharField("papel", max_length=20, choices=Role.choices, default=Role.CLIENT)
    city = models.CharField("cidade", max_length=80, default="Ariquemes")
    accepted_privacy_at = models.DateTimeField("aceite de privacidade", null=True, blank=True)
    contact_verified_at = models.DateTimeField("contato confirmado em", null=True, blank=True)
    pilot_verified_at = models.DateTimeField("participação validada em", null=True, blank=True)
    pilot_verified_by = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="validated_participants")
    verification_method = models.CharField("método de confirmação", max_length=30, blank=True)

    class Meta:
        permissions = [("validate_participant", "Pode validar participantes do piloto")]

    @property
    def pilot_ready(self):
        return bool(self.is_active and self.contact_verified_at and self.pilot_verified_at)

    def save(self, *args, **kwargs):
        watched = {"phone", "full_name", "role"}
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"])
            watched &= kwargs["update_fields"]
        if not self.pk or not watched:
            return super().save(*args, **kwargs)

        using = kwargs.get("using") or router.db_for_write(type(self), instance=self)
        # A troca do número e a retirada das autorizações são uma única operação.
        with transaction.atomic(using=using):
            old = (type(self).objects.using(using).select_for_update(no_key=True)
                   .filter(pk=self.pk).values(*watched).first())
            if "phone" in watched:
                self.phone = normalize_phone(self.phone)
            if old and any(old[key] != getattr(self, key) for key in watched):
                self.contact_verified_at = self.pilot_verified_at = self.pilot_verified_by = None
                self.verification_method = ""
                if kwargs.get("update_fields") is not None:
                    kwargs["update_fields"].update({
                        "contact_verified_at", "pilot_verified_at", "pilot_verified_by", "verification_method",
                    })
            super().save(*args, **kwargs)
            if old and "phone" in watched and old["phone"] != self.phone:
                self._revoke_phone_consent(using)

    def _revoke_phone_consent(self, using):
        ProfessionalProfile.objects.using(using).filter(user=self, publish_phone=True).update(publish_phone=False)
        Opportunity.objects.using(using).filter(client=self, allow_contact=True).update(allow_contact=False)
        Booking.objects.using(using).filter(client=self, contact_consent_at__isnull=False).update(contact_consent_at=None)
        # Mesmo voltando ao número anterior, é necessário compartilhá-lo novamente.
        self.client_conversations.using(using).filter(client_share_phone=True).update(
            client_share_phone=False, client_shared_number="",
        )
        self.professional_conversations.using(using).filter(professional_share_phone=True).update(
            professional_share_phone=False, professional_shared_number="",
        )

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = ["full_name"]
    objects = UserManager()

    def clean(self):
        super().clean()
        self.phone = normalize_phone(self.phone)

    def __str__(self):
        return self.full_name or self.phone

    def get_full_name(self):
        return self.full_name

    def get_short_name(self):
        return self.full_name.split()[0] if self.full_name else self.phone


class Service(models.Model):
    name = models.CharField("serviço", max_length=80, unique=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "serviço"

    def __str__(self):
        return self.name


class Neighborhood(models.Model):
    name = models.CharField("bairro", max_length=100, unique=True)
    active = models.BooleanField("ativo", default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "bairro"
        verbose_name_plural = "bairros"

    def __str__(self):
        return self.name


class ProfessionalProfile(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Em análise"
        APPROVED = "approved", "Aprovado"
        HIDDEN = "hidden", "Oculto"
        REJECTED = "rejected", "Recusado"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="professional_profile")
    display_name = models.CharField("nome de exibição", max_length=100)
    description = models.CharField("apresentação", max_length=400, blank=True)
    services = models.ManyToManyField(Service, blank=True, related_name="professionals")
    neighborhoods = models.ManyToManyField(Neighborhood, blank=True, related_name="professionals")
    availability = models.CharField("disponibilidade", max_length=180, blank=True)
    agenda_public = models.BooleanField("publicar minha agenda", default=False)
    agenda_reviewed_at = models.DateTimeField(null=True, blank=True)
    publish_phone = models.BooleanField("autoriza contato pelo WhatsApp", default=False)
    publish_profile = models.BooleanField("publicar meu perfil após aprovação", default=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "perfil profissional"

    def __str__(self):
        return self.display_name

    @property
    def public(self):
        return self.status == self.Status.APPROVED and self.publish_profile and self.user.is_active


class Opportunity(models.Model):
    class ServicePeriod(models.TextChoices):
        MORNING = "morning", "Manhã"
        AFTERNOON = "afternoon", "Tarde"
        BOTH = "both", "Dia inteiro"

    class Status(models.TextChoices):
        PENDING = "pending", "Em análise"
        APPROVED = "approved", "Publicada"
        CLOSED = "closed", "Encerrada"
        REJECTED = "rejected", "Recusada"

    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name="opportunities")
    service = models.ForeignKey(Service, on_delete=models.PROTECT)
    neighborhood = models.ForeignKey(Neighborhood, on_delete=models.PROTECT)
    period = models.CharField("quando precisa (texto anterior)", max_length=100, blank=True)
    service_date = models.DateField("data do serviço", null=True, blank=True)
    service_period = models.CharField("período", max_length=10, choices=ServicePeriod.choices, blank=True, db_default="")
    description = models.CharField("descrição", max_length=400)
    allow_contact = models.BooleanField("autoriza contato via WhatsApp", default=False)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "oportunidade"
        constraints = [
            models.CheckConstraint(
                condition=(models.Q(service_date__isnull=True, service_period="") |
                           models.Q(service_date__isnull=False, service_period__in=["morning", "afternoon", "both"])),
                name="opportunity_valid_schedule",
            ),
        ]

    @property
    def schedule_label(self):
        if self.service_date:
            return f"{self.service_date:%d/%m/%Y} · {self.get_service_period_display()}"
        return self.period or "Data não informada"

    def __str__(self):
        return f"{self.service} em {self.neighborhood}"


class UsageEvent(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="usage_events")
    action = models.CharField(max_length=50)
    resource_id = models.PositiveBigIntegerField(null=True, blank=True)
    occurred_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-occurred_at"]
        verbose_name = "evento de uso"

    def __str__(self):
        return f"{self.user.full_name} — {self.action} — {self.occurred_at}"


class ModerationLog(models.Model):
    admin = models.ForeignKey(User, on_delete=models.PROTECT)
    resource_type = models.CharField(max_length=30)
    resource_id = models.PositiveBigIntegerField()
    action = models.CharField(max_length=30)
    reason = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "decisão de moderação"


class PrivacyRequest(models.Model):
    class Kind(models.TextChoices):
        CORRECTION = "correction", "Corrigir meus dados"
        HIDE = "hide", "Ocultar meu perfil"
        DELETE = "delete", "Solicitar exclusão"

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    kind = models.CharField(max_length=12, choices=Kind.choices)
    detail = models.CharField(max_length=400, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "solicitação de privacidade"


class Booking(models.Model):
    class Period(models.TextChoices):
        MORNING = "morning", "Período da manhã"
        AFTERNOON = "afternoon", "Período da tarde"
        BOTH = "both", "Dia inteiro — manhã e tarde"

    class Status(models.TextChoices):
        PENDING = "pending", "Aguardando confirmação"
        CONFIRMED = "confirmed", "Reserva confirmada"
        DECLINED = "declined", "Não aceito pelo profissional"
        UNAVAILABLE = "unavailable", "Período indisponível"
        CANCELLED = "cancelled", "Cancelado"

    professional = models.ForeignKey(ProfessionalProfile, on_delete=models.CASCADE, related_name="bookings")
    client = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="bookings")
    date = models.DateField("data", db_index=True)
    period = models.CharField("períodos", max_length=10, choices=Period.choices)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    manual = models.BooleanField(default=False)
    service = models.ForeignKey(Service, null=True, blank=True, on_delete=models.PROTECT)
    neighborhood = models.ForeignKey(Neighborhood, null=True, blank=True, on_delete=models.PROTECT)
    private_note = models.CharField("referência privada", max_length=160, blank=True)
    contact_consent_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    request_key = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["date", "period", "pk"]
        indexes = [models.Index(fields=["professional", "date", "status"], name="booking_agenda_lookup")]
        constraints = [
            models.CheckConstraint(condition=models.Q(period__in=["morning", "afternoon", "both"]), name="booking_valid_period"),
            models.CheckConstraint(condition=models.Q(status__in=["pending", "confirmed", "declined", "unavailable", "cancelled"]), name="booking_valid_status"),
        ]

    @property
    def periods(self):
        return ["morning", "afternoon"] if self.period == self.Period.BOTH else [self.period]

    @property
    def expired(self):
        return self.status == self.Status.PENDING and (
            self.date < timezone.localdate() or self.expires_at is None or self.expires_at <= timezone.now()
        )

    @property
    def state_label(self):
        return "Pedido expirado" if self.expired else self.get_status_display()

    @property
    def awaiting_response(self):
        return self.status == self.Status.PENDING and not self.expired

    @property
    def can_cancel(self):
        return self.date >= timezone.localdate() and (
            self.status == self.Status.CONFIRMED or self.awaiting_response
        )

    def __str__(self):
        return f"Agendamento {self.pk} — {self.date} — {self.get_period_display()}"


class AvailabilitySlot(models.Model):
    class State(models.TextChoices):
        AVAILABLE = "available", "Disponível"
        BLOCKED = "blocked", "Não posso atender"

    professional = models.ForeignKey(ProfessionalProfile, on_delete=models.CASCADE, related_name="agenda_slots")
    date = models.DateField(db_index=True)
    period = models.CharField(max_length=10, choices=[(p, label) for p, label in Booking.Period.choices if p != "both"])
    state = models.CharField(max_length=10, choices=State.choices)
    booking = models.ForeignKey(Booking, null=True, blank=True, on_delete=models.RESTRICT, related_name="occupied_slots")

    class Meta:
        ordering = ["date", "period"]
        constraints = [
            models.UniqueConstraint(fields=["professional", "date", "period"], name="unique_professional_date_period"),
            models.CheckConstraint(condition=models.Q(period__in=["morning", "afternoon"]), name="slot_valid_period"),
            models.CheckConstraint(condition=models.Q(state__in=["available", "blocked"]), name="slot_valid_state"),
        ]

