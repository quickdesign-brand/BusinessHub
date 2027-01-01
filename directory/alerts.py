from datetime import timedelta
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.mail import send_mail
from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver
from django import forms
from django.shortcuts import render, redirect
from django.utils import timezone
from .models import AlertPreference, Enquiry, Reply, Consultation


class Address(forms.Form):
    email = forms.EmailField()


@login_required
def preferences(request):
    pref = AlertPreference.objects.filter(user=request.user).first()
    form = Address(request.POST if request.method=='POST' else None)
    if request.method=='POST':
        if 'disable' in request.POST:
            if pref:
                pref.delete()
            return redirect('alerts')
        if form.is_valid():
            if pref and pref.requested > timezone.now()-timedelta(minutes=2):
                form.add_error(None,'Wait two minutes before requesting another confirmation.')
            else:
                pref,_ = AlertPreference.objects.update_or_create(user=request.user,
                    defaults=dict(email=form.cleaned_data['email'],confirmed=False))
                token = signing.dumps([pref.pk,pref.requested.isoformat()],salt='alerts')
                link = settings.PUBLIC_ORIGIN+'/alerts/confirm/'+token+'/'
                sent = send_mail('Confirm Business Hub alerts',
                    'Sign in and confirm within one hour. Ignore this message if you did not request it.\n'+link,
                    None,[pref.email],fail_silently=True)
                if settings.EMAIL_BACKEND.endswith('locmem.EmailBackend'):
                    messages.info(request,'Staging preview only. No email was delivered.')
                else:
                    messages.info(request,'Check your inbox.' if sent else 'Delivery failed. Try again later.')
                return redirect('alerts')
    return render(request,'alerts.html',dict(title='Email alerts',pref=pref,form=form))


@login_required
def confirm(request,token):
    try:
        pk,stamp = signing.loads(token,salt='alerts',max_age=3600)
        pref = AlertPreference.objects.get(user=request.user,pk=pk,requested=stamp)
    except (signing.BadSignature,AlertPreference.DoesNotExist):
        messages.error(request,'Invalid or expired confirmation.')
        return redirect('alerts')
    if request.method=='POST':
        pref.confirmed = True
        pref.save()
        return redirect('alerts')
    return render(request,'alerts.html',dict(title='Confirm alerts',confirm=True,pref=pref))


def notify(user_id,subject):
    address = AlertPreference.objects.filter(user_id=user_id,confirmed=True,
        user__is_active=True).values_list('email',flat=True).first()
    if address:
        send_mail(subject,'Open Business Hub to review this update.\n'+settings.PUBLIC_ORIGIN+
                  '/inbox/\nManage alerts: '+settings.PUBLIC_ORIGIN+'/alerts/',
                  None,[address],fail_silently=True)


@receiver(post_save,sender=Enquiry)
@receiver(post_save,sender=Reply)
@receiver(post_save,sender=Consultation)
def created_alert(sender,instance,created,raw,**kwargs):
    if not created or raw:
        return
    item = instance if sender is Enquiry else instance.enquiry
    recipient = item.studio.owner_id
    if sender is Reply and instance.author_id==recipient:
        recipient = item.customer_id
    subject = {Enquiry:'New enquiry',Reply:'New reply',Consultation:'New consultation request'}[sender]
    transaction.on_commit(lambda:notify(recipient,subject),robust=True)
