from django.db.models import Q
from django.utils import timezone

from market.models import Opportunity, User


def eligible_opportunities():
    return Opportunity.objects.filter(
        Q(service_date__isnull=True) | Q(service_date__gte=timezone.localdate()),
        client__role=User.Role.CLIENT, client__is_active=True,
        client__contact_verified_at__isnull=False, client__pilot_verified_at__isnull=False,
        service__active=True, neighborhood__active=True,
    )


def published_opportunities():
    return eligible_opportunities().filter(status=Opportunity.Status.APPROVED)


def publish_waiting_opportunities(client_id):
    return eligible_opportunities().filter(
        client_id=client_id, status=Opportunity.Status.PENDING, service_date__isnull=False,
    ).update(status=Opportunity.Status.APPROVED, published_at=timezone.now())
