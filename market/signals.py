from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

from .models import UsageEvent


@receiver(user_logged_in)
def record_login(sender, request, user, **kwargs):
    UsageEvent.objects.create(user=user, action="login")

