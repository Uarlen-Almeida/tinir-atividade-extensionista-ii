import re

from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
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
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "bairro"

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
    publish_phone = models.BooleanField("autoriza contato pelo WhatsApp", default=False)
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
        return self.status == self.Status.APPROVED and self.publish_phone and self.user.is_active


class Opportunity(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Em análise"
        APPROVED = "approved", "Publicada"
        CLOSED = "closed", "Encerrada"
        REJECTED = "rejected", "Recusada"

    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name="opportunities")
    service = models.ForeignKey(Service, on_delete=models.PROTECT)
    neighborhood = models.ForeignKey(Neighborhood, on_delete=models.PROTECT)
    period = models.CharField("dia ou período", max_length=100)
    description = models.CharField("descrição", max_length=400)
    allow_contact = models.BooleanField("autoriza contato via WhatsApp", default=False)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "oportunidade"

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

