from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.http import HttpResponseBadRequest
from django.db import transaction
from PIL import Image

from .models import Photo, Studio, Collection, STYLES
from .views import compress
from .vision import ROOMS, EXAMPLES, examples, features, vector, engine


@login_required
def library(request):
    studio = get_object_or_404(Studio,owner=request.user)
    pictures = studio.photo_set.defer('jpeg','features')
    if request.method == 'POST':
        action = request.POST.get('action')
        room = request.POST.get('room','')
        if room and room not in ROOMS:
            return HttpResponseBadRequest()
        if action == 'revoke':
            get_object_or_404(studio.collection_set,pk=request.POST['collection']).delete()
        elif action in ('tag','remove','create'):
            ids = set(request.POST.getlist('photos'))
            if any(not x.isdecimal() or len(x)>18 for x in ids):
                return HttpResponseBadRequest()
            selected = pictures.filter(pk__in=ids)
            if selected.count()!=len(ids):
                return HttpResponseBadRequest()
            if action == 'create':
                title = request.POST.get('title','').strip()
                if not 0<len(title)<=90 or not (ids or room):
                    messages.error(request,'Name the collection and choose photos or a room.')
                else:
                    with transaction.atomic():
                        group = studio.collection_set.create(title=title,room=room)
                        if not room:
                            group.photos.set(selected)
                    return redirect('collection',group.key)
            elif not ids:
                messages.error(request,'Select photos first.')
            elif action == 'tag' and room:
                selected.update(room=room)
            elif action == 'remove':
                if pictures.count()<=len(ids):
                    messages.error(request,'Keep at least one portfolio photo.')
                else:
                    selected.delete()
            else:
                messages.error(request,'Choose a room to apply.')
        return redirect('library')
    return render(request,'library.html',dict(title='Photo library',studio=studio,rooms=ROOMS,
        pictures=pictures.order_by('-pk'),groups=studio.collection_set.order_by('-pk')))


def collection(request,key):
    group = get_object_or_404(Collection,key=key,studio__hidden=False,studio__owner__is_active=True)
    photos = group.studio.photo_set
    photos = photos.filter(room=group.room) if group.room else group.photos.filter(studio=group.studio)
    return render(request,'collection.html',dict(title=group.title,group=group,
        pictures=photos.defer('jpeg','features').order_by('pk'),link=request.build_absolute_uri()))


def discover(request):
    source = request.POST if request.method=='POST' else request.GET
    room = source.get('room','')
    style = source.get('style','')
    ref = request.FILES.get('reference')
    target = None
    error = ''
    if ref:
        try:
            target = vector(compress(ref))
        except (ValueError,OSError,SyntaxError,Image.DecompressionBombError):
            error = 'Choose a valid JPG, PNG or WebP up to 5 MB and 24 megapixels.'
    photos = Photo.objects.filter(studio__hidden=False,studio__owner__is_active=True).select_related('studio').defer('jpeg')
    if room:
        photos = photos.filter(room=room)
    saved = [int(v) for v in source.get('favorites','').split(',')[:100]
             if v.isdecimal() and len(v)<15]
    preferred = {STYLES[i] for i in saved if i < len(STYLES)}
    preferred.update(Studio.objects.filter(hidden=False,owner__is_active=True,pk__in=[i-10 for i in saved if i>10]).values_list('style',flat=True))
    ranked = []
    for photo in photos.iterator():
        score = float(features(photo) @ target) if target is not None else 0
        if style and style==photo.studio.style:
            score += .12
        if photo.studio.style in preferred:
            score += .05
        ranked.append(dict(score=score,room=photo.room,style=photo.studio.style,
            name=photo.studio.name,url=f'/photos/{photo.pk}/',studio=photo.studio_id+10))
    if target is not None:
        for i,score in enumerate(examples() @ target):
            label = ROOMS[EXAMPLES[i]]
            if not room or room==label:
                ranked.append(dict(score=float(score),room=label,name='Sample inspiration',
                                   url=f'/static/{i}.jpg'))
    ranked.sort(key=lambda r:r['score'], reverse=True)
    return render(request,'discover.html',dict(title='Discover interiors',results=ranked[:36],
        rooms=ROOMS,styles=STYLES,room=room,style=style,error=error,visual=target is not None,
        ai=engine() is not None))
