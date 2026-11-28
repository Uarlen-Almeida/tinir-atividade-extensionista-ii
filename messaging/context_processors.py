from django.conf import settings
from django.db.models import F, Q
from .models import Message
from .services import visible_to


def unread_count(user):
    return Message.objects.filter(conversation__in=visible_to(user)).filter(
        Q(conversation__client=user, sequence__gt=F("conversation__client_read")) |
        Q(conversation__professional=user, sequence__gt=F("conversation__professional_read"))
    ).exclude(sender=user).count()


def messaging(request):
    active = settings.TINIR_CHAT_ENABLED
    unread = unread_count(request.user) if active and request.user.is_authenticated and request.user.is_active else 0
    return {"chat_enabled": active, "chat_unread": min(unread, 99), "chat_retention_days": settings.TINIR_CHAT_RETENTION_DAYS}
