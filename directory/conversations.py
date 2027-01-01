from datetime import timedelta

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .models import Consultation, Enquiry, Reply, Review


class Feedback(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'comment']


class Slot(forms.Form):
    start = forms.DateTimeField(label='Date and time (IST)',
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'step': 1800}))

    def clean_start(self):
        value = self.cleaned_data['start']
        now = timezone.now()
        if not now < value <= now + timedelta(days=90):
            raise forms.ValidationError('Choose a future time within 90 days.')
        if value.minute not in (0, 30) or value.second or value.microsecond:
            raise forms.ValidationError('Choose a time on the hour or half hour.')
        return value


@login_required
def conversation(request, pk):
    user = request.user
    item = get_object_or_404(Enquiry.objects.filter(Q(customer=user) | Q(studio__owner=user))
                             .select_related('customer','studio__owner'), pk=pk)
    owner = item.studio.owner == user
    public = dict(customer=item.customer, studio=item.studio)
    bookings = item.consultation_set.order_by('-start')
    current = bookings.filter(status__in=['requested','confirmed']).first()
    reviewable = not owner and Consultation.objects.filter(**public,status='completed').exists()
    review = Review.objects.filter(**public).first()
    feedback = Feedback(instance=review)
    slot = Slot()
    done = redirect('conversation', pk=pk)
    if request.method == 'POST':
        action = request.POST.get('action')
        try:
            if action == 'reply':
                text = request.POST.get('body','').strip()
                if 0 < len(text) <= 2000:
                    Reply.objects.create(author=user, enquiry=item, body=text)
                else:
                    messages.error(request,'Enter a message of up to 2,000 characters.')
                return done
            if action == 'request' and not owner and not current:
                slot = Slot(request.POST)
                if slot.is_valid():
                    start = slot.cleaned_data['start']
                    if Consultation.objects.filter(Q(customer=user)|Q(studio=item.studio),
                                                   start=start,status='confirmed').exists():
                        slot.add_error('start','Time unavailable. Choose another slot.')
                    else:
                        Consultation.objects.create(**public, enquiry=item, start=start)
                        return done
            elif action == 'review' and reviewable:
                feedback = Feedback(request.POST, instance=review)
                if feedback.is_valid():
                    Review.objects.update_or_create(**public, defaults=feedback.cleaned_data)
                    messages.success(request,'Your consultation review is public.')
                    return done
            elif current and request.POST.get('booking') == str(current.pk):
                allowed = {'cancelled'}
                if owner and current.status == 'requested':
                    allowed.add('declined')
                    if current.start > timezone.now():
                        allowed.add('confirmed')
                if owner and current.status == 'confirmed' and current.start + timedelta(minutes=30) <= timezone.now():
                    allowed.add('completed')
                if action not in allowed:
                    return HttpResponseForbidden()
                with transaction.atomic():
                    changed = bookings.filter(pk=current.pk,status=current.status).update(status=action)
                    if not changed:
                        messages.error(request,'Booking changed. Check its latest status.')
                return done
            else:
                return HttpResponseForbidden()
        except IntegrityError:
            messages.error(request,'This request conflicts with an existing entry. Refresh and try another time.')
            return done
    return render(request,'conversation.html',dict(title=item.studio.name, item=item, owner=owner,
        replies=item.reply_set.select_related('author').order_by('created'), bookings=bookings,
        current=current, slot=slot, feedback=feedback, reviewable=reviewable, now=timezone.now(),
        finish_cutoff=timezone.now()-timedelta(minutes=30)))
