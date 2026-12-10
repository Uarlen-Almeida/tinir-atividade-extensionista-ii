from django.db import migrations
from django.utils import timezone


def publish_ready_requests(apps, schema_editor):
    Opportunity = apps.get_model("market", "Opportunity")
    Opportunity.objects.using(schema_editor.connection.alias).filter(
        status="pending", client__role="client", client__is_active=True,
        client__contact_verified_at__isnull=False, client__pilot_verified_at__isnull=False,
        service__active=True, neighborhood__active=True, service_date__gte=timezone.localdate(),
    ).update(status="approved", published_at=timezone.now())


class Migration(migrations.Migration):
    dependencies = [("market", "0005_opportunity_schedule")]
    operations = [migrations.RunPython(publish_ready_requests, migrations.RunPython.noop)]
