from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST
from .models import Enquiry, Reply


def accessible(user):
    return Enquiry.objects.filter(Q(customer=user) | Q(studio__owner=user))


@login_required
@never_cache
@require_GET
def updates(request):
    user = request.user
    items = accessible(user)
    unseen = Reply.objects.filter(enquiry__in=items, seen=False).exclude(author=user)
    pending = set(unseen.values_list('enquiry_id', flat=True))
    pending.update(items.filter(studio__owner=user, seen=False).values_list('pk', flat=True))
    data = {'pending': sorted(pending)}
    if 'thread' in request.GET:
        try:
            pk = int(request.GET['thread'])
            after = int(request.GET.get('after', 0))
            if not 0 <= after < 2**63 or not 0 < pk < 2**63:
                raise ValueError
        except ValueError:
            return JsonResponse({'error':'Invalid cursor'}, status=400)
        item = get_object_or_404(items, pk=pk)
        rows = item.reply_set.filter(pk__gt=after).select_related('author').order_by('pk')[:100]
        data['replies'] = [
            dict(id=r.pk, author=r.author.username, mine=r.author_id == user.id,
                 body=r.body, time=timezone.localtime(r.created).strftime('%d %b, %H:%M IST'))
            for r in rows
        ]
    return JsonResponse(data)


@login_required
@require_POST
def read(request, pk):
    item = get_object_or_404(accessible(request.user), pk=pk)
    try:
        through = int(request.POST.get('through', ''))
        if not 0 <= through < 2**63:
            raise ValueError
    except ValueError:
        return JsonResponse({'error':'Invalid cursor'}, status=400)
    if item.studio.owner_id == request.user.id and not item.seen:
        Enquiry.objects.filter(pk=pk).update(seen=True)
    item.reply_set.filter(pk__lte=through, seen=False).exclude(author=request.user).update(seen=True)
    return JsonResponse({'ok':True})
