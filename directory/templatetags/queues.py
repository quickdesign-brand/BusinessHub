from django import template
from django.db.models import Count, Q
from directory.models import Case

register = template.Library()


@register.simple_tag
def queues():
    return Case.objects.filter(status__in=['Open','In review']).aggregate(
        pending=Count('pk'), reports=Count('pk',filter=Q(kind='Report')),
        disputes=Count('pk',filter=Q(kind='Dispute')),
        verification=Count('pk',filter=Q(kind='Verification')))
