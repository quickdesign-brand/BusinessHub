from io import BytesIO
from .vision import describe
from django.db.models import Avg, Count, Q
from PIL import Image, ImageOps
from django import forms
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from .models import Studio, Photo, Enquiry, Consultation


class Portfolio(forms.ModelForm):
    class Meta:
        model = Studio
        fields = ['name','area','style','budget','bio']

    def clean_budget(self):
        value = self.cleaned_data['budget']
        if value <= 0:
            raise forms.ValidationError('Enter a positive budget.')
        return value


class Brief(forms.ModelForm):
    class Meta:
        model = Enquiry
        fields = ['email','message']


def home(request):
    studios = [
        dict(id=s.pk+10, name=s.name, area=s.area, handle=s.owner.username,
             style=s.style, bio=s.bio, budget=s.budget,
             verified=bool(s.verified_name and s.verified_name == s.name), own=s.owner_id == request.user.pk,
             rating=round(s.score,1) if s.score else None, reviews=s.total,
             feedback=[dict(author=r.customer.username, comment=r.comment, stars=r.rating)
                       for r in s.review_set.all() if not r.hidden],
             rooms=' '.join(s.photo_set.values_list('room',flat=True).distinct()),
             images=[f'/photos/{pk}/' for pk in s.photo_set.values_list('pk',flat=True).order_by('pk')])
        for s in Studio.objects.filter(hidden=False,owner__is_active=True).select_related('owner').prefetch_related('review_set__customer')
        .annotate(score=Avg('review__rating',filter=Q(review__hidden=False)),total=Count('review',filter=Q(review__hidden=False)))
    ]
    return render(request, 'home.html', {'studios': studios})


def register(request):
    form = UserCreationForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.save())
        return redirect('/')
    return render(request,'form.html',dict(form=form,title='Create account'))


def compress(file):
    if file.size > 5*1024*1024:
        raise ValueError
    with Image.open(file, formats=['JPEG','PNG','WEBP']) as im:
        if im.width*im.height > 24000000:
            raise ValueError
        im.thumbnail((1500,1500))
        output = BytesIO()
        clean = ImageOps.exif_transpose(im).convert('RGB')
        clean.info.clear()
        clean.save(output, 'JPEG', quality=85)
        return output.getvalue()


@login_required
def editor(request):
    studio = Studio.objects.filter(owner=request.user).first()
    form = Portfolio(request.POST if request.method=='POST' else None,instance=studio)
    if request.method=='POST' and form.is_valid():
        files = request.FILES.getlist('photos')
        if len(files)>25 or (not studio and not files):
            form.add_error(None,'Choose one to 25 photos.')
        else:
            try:
                images = []
                for f in files:
                    data = compress(f)
                    room, features = describe(data)
                    images.append(Photo(jpeg=data,room=room,features=features))
            except (ValueError, OSError, SyntaxError, Image.DecompressionBombError):
                form.add_error(None,'Choose valid JPEG, PNG or WebP photos up to 5 MB and 24 megapixels each.')
            else:
                with transaction.atomic():
                    form.instance.owner = request.user
                    if 'name' in form.changed_data:
                        form.instance.verified_name = ''
                    studio = form.save(commit=False)
                    fields = list(Portfolio.Meta.fields)
                    if 'name' in form.changed_data:
                        fields.append('verified_name')
                    studio.save(update_fields=fields if studio.pk else None)
                    if images:
                        for image in images:
                            image.studio = studio
                        Photo.objects.bulk_create(images)
                return redirect('/#studio-'+str(studio.pk+10))
    return render(request,'form.html',dict(form=form,title='Publish interior design portfolio',upload=True))


def photo(request,pk):
    return HttpResponse(bytes(get_object_or_404(Photo,pk=pk,studio__hidden=False,studio__owner__is_active=True).jpeg), content_type='image/jpeg')


@login_required
def enquire(request,pk):
    studio = get_object_or_404(Studio,pk=pk,hidden=False,owner__is_active=True)
    if studio.owner_id == request.user.id:
        return HttpResponseForbidden('This is your studio.')
    form = Brief(request.POST if request.method=='POST' else None)
    if request.method=='POST' and form.is_valid():
        form.instance.customer = request.user
        form.instance.studio = studio
        form.save()
        return redirect('/inbox/')
    return render(request,'form.html',dict(form=form,title='Contact '+studio.name,brief=True))


@login_required
def inbox(request):
    items = Enquiry.objects.select_related('studio','customer').annotate(
        replies=Count('reply')).order_by('-created')
    calendar = Consultation.objects.filter(studio__owner=request.user)
    return render(request,'form.html',dict(title='Enquiries',
        designer=Studio.objects.filter(owner=request.user).exists(),
        pending=calendar.filter(status='requested').count(),
        completed=calendar.filter(status='completed').count(),
        confirmed=calendar.filter(status='confirmed').order_by('start'),
        received=items.filter(studio__owner=request.user),
                                          sent=items.filter(customer=request.user)))
