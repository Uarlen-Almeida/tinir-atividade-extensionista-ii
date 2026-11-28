import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class Conversation(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pedido de conversa"
        OPEN = "open", "Conversa aceita"
        DECLINED = "declined", "Conversa recusada"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="client_conversations")
    professional = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="professional_conversations")
    initiated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="started_conversations")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    sequence = models.PositiveBigIntegerField(default=0)
    client_read = models.PositiveBigIntegerField(default=0)
    professional_read = models.PositiveBigIntegerField(default=0)
    client_share_phone = models.BooleanField(default=False)
    professional_share_phone = models.BooleanField(default=False)
    client_shared_number = models.CharField(max_length=14, blank=True)
    professional_shared_number = models.CharField(max_length=14, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now, db_index=True)
    retain_until = models.DateTimeField(db_index=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["client", "professional"], name="chat_one_pair"),
            models.CheckConstraint(condition=~models.Q(client=models.F("professional")), name="chat_two_people"),
            models.CheckConstraint(condition=models.Q(status__in=["pending", "open", "declined"]), name="chat_valid_status"),
        ]
        indexes = [models.Index(fields=["client", "-updated_at"]), models.Index(fields=["professional", "-updated_at"])]

    def other(self, user):
        return self.professional if user.pk == self.client_id else self.client

    def read_field(self, user):
        return "client_read" if user.pk == self.client_id else "professional_read"

    def share_field(self, user):
        return "client_share_phone" if user.pk == self.client_id else "professional_share_phone"


class Message(models.Model):
    class Kind(models.TextChoices):
        TEXT = "text", "Mensagem"
        EVENT = "event", "Acontecimento"

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT)
    sequence = models.PositiveBigIntegerField()
    kind = models.CharField(max_length=8, choices=Kind.choices, default=Kind.TEXT)
    body = models.CharField(max_length=2000)
    request_key = models.UUIDField(null=True, unique=True, editable=False)
    event_key = models.CharField(max_length=100, null=True, unique=True, editable=False)
    booking = models.ForeignKey("market.Booking", null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["sequence"]
        constraints = [models.UniqueConstraint(fields=["conversation", "sequence"], name="chat_sequence_unique")]
        indexes = [models.Index(fields=["sender", "created_at"])]


class Block(models.Model):
    blocker = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="chat_blocks")
    blocked = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="chat_blocked_by")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["blocker", "blocked"], name="chat_unique_block")]


class Report(models.Model):
    class Reason(models.TextChoices):
        HARASSMENT = "harassment", "Ofensa ou assédio"
        FRAUD = "fraud", "Suspeita de golpe"
        PRIVACY = "privacy", "Exposição de dados pessoais"
        OTHER = "other", "Outro problema"

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="reports")
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    message = models.ForeignKey(Message, on_delete=models.CASCADE)
    reason = models.CharField(max_length=15, choices=Reason.choices)
    detail = models.CharField(max_length=1000, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="resolved_chat_reports")
    resolution = models.CharField(max_length=500, blank=True)

    class Meta:
        permissions = [("review_report", "Pode analisar denúncias de conversas")]
        constraints = [models.UniqueConstraint(fields=["reporter", "message"], name="chat_report_once")]
        verbose_name = "denúncia de conversa"
        verbose_name_plural = "denúncias de conversas"


class Audit(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=40)
    conversation_id = models.UUIDField(null=True)
    subject_id = models.PositiveBigIntegerField(null=True)
    detail = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "auditoria do piloto"
