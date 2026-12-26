"""Ensaio local e descartável do Tinir. Execute na raiz: python ensaio_live.py."""

import os
import secrets
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

import django
from django.conf import settings
from django.core.management import call_command
from django.utils import timezone


def rehearsal_context(request):
    return {"ensaio_local": True}


def prepare():
    from market.models import Neighborhood, ProfessionalProfile, Service, User
    from market.services.agenda import set_availability

    call_command("migrate", interactive=False, verbosity=0)
    call_command("seed_catalog")
    print("Ensaio local • credenciais temporárias (não compartilhe esta janela)")
    for role, name, phone in (
        (User.Role.CLIENT, "Cliente Ensaio", "69999990200"),
        (User.Role.PROFESSIONAL, "Diarista Ensaio", "69999990201"),
    ):
        password = secrets.token_urlsafe(10)
        user = User.objects.create_user(
            phone=phone, full_name=name, role=role, password=password,
            contact_verified_at=timezone.now(), pilot_verified_at=timezone.now(),
        )
        print(f"{name}: {phone}  •  senha: {password}")
        if role == User.Role.PROFESSIONAL:
            profile = ProfessionalProfile.objects.create(
                user=user, display_name=name, status=ProfessionalProfile.Status.APPROVED,
                agenda_public=True, publish_phone=False,
            )
            profile.services.add(Service.objects.get(name="Faxina residencial"))
            profile.neighborhoods.add(Neighborhood.objects.get(name="Setor 09"))
            for days, period in ((1, "morning"), (2, "both")):
                day = timezone.localdate() + timedelta(days=days)
                set_availability(user, profile.pk, day, period, "available")


def main():
    # Não herde o banco, chaves nem origens confiáveis de outro ambiente.
    os.environ.pop("PGHOST", None)
    os.environ.update(
        DJANGO_SETTINGS_MODULE="config.settings", DJANGO_DEBUG="1",
        DJANGO_SECRET_KEY=secrets.token_urlsafe(48), DJANGO_ALLOWED_HOSTS="127.0.0.1",
        DJANGO_CSRF_TRUSTED_ORIGINS="", DJANGO_TRUST_PROXY_SSL="0",
        TINIR_CHAT_ENABLED="1", TINIR_CHAT_RETENTION_DAYS="90", TINIR_REGISTRATION_OPEN="0",
    )
    with TemporaryDirectory(prefix="tinir-ensaio-") as folder:
        settings.DATABASES = {"default": {
            "ENGINE": "django.db.backends.sqlite3", "NAME": Path(folder) / "ensaio.sqlite3",
        }}
        settings.SESSION_COOKIE_NAME = "tinir_ensaio_session"
        settings.CSRF_COOKIE_NAME = "tinir_ensaio_csrf"
        settings.TEMPLATES[0]["OPTIONS"]["context_processors"].append("ensaio_live.rehearsal_context")
        django.setup()
        prepare()
        print("Abra http://127.0.0.1:8001/ • Ctrl+C encerra e descarta o ensaio.", flush=True)
        call_command("runserver", "127.0.0.1:8001", use_reloader=False, use_threading=False)


if __name__ == "__main__":
    main()
