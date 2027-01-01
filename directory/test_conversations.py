from datetime import timedelta
from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone
from .models import Consultation, Studio, Enquiry, Review


class ConversationTests(TestCase):
    def setUp(self):
        self.owner, self.customer, self.other = [
            User.objects.create_user(name) for name in ('designer','buyer','other')]
        self.studio = Studio.objects.create(owner=self.owner,name='Example',area='Madhapur',
                                            style='Modern',budget=5,bio='Living spaces')
        self.item = self.create_item(self.customer)
        self.url = f'/inbox/{self.item.pk}/'
        self.start = (timezone.localtime()+timedelta(days=1)).replace(minute=0,second=0,microsecond=0)
        self.client.force_login(self.customer)

    def create_item(self, customer):
        return Enquiry.objects.create(customer=customer,studio=self.studio,
                                      email='buyer@example.org',message='Kitchen')

    def post(self, action, **data):
        return self.client.post(self.url,dict(action=action,**data))

    def test_private_replies(self):
        self.assertContains(self.client.get('/inbox/'),self.url)
        self.post('reply',body='Private requirements')
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(self.url),'Private requirements')
        self.post('reply',body='Which materials?')
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code,404)
        self.assertEqual(self.post('reply',body='invalid').status_code,404)
        self.assertEqual(self.item.reply_set.count(),2)

    def test_booking_and_review(self):
        self.assertEqual(self.post('review',rating=5,comment='early').status_code,403)
        self.post('request',start=self.start.isoformat())
        booking = Consultation.objects.get()
        self.assertEqual(self.post('confirmed',booking=booking.pk).status_code,403)
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(self.url),'Confirm')
        self.post('confirmed',booking=booking.pk)
        booking.refresh_from_db()
        self.assertEqual(booking.status,'confirmed')
        self.assertEqual(self.post('completed',booking=booking.pk).status_code,403)
        booking.start = timezone.now()-timedelta(hours=2)
        booking.save()
        self.post('completed',booking=booking.pk)
        self.client.force_login(self.customer)
        self.assertContains(self.client.get(self.url),'Publish review')
        self.post('review',rating=6,comment='invalid')
        self.assertFalse(Review.objects.exists())
        for rating in (4,5):
            self.post('review',rating=rating,comment='Helpful consultation')
        self.assertEqual(Review.objects.get().rating,5)
        home=self.client.get('/')
        self.assertContains(home,'Helpful consultation')
        self.assertEqual(home.context['studios'][0]['rating'],5)

    def test_conflict_and_release(self):
        self.post('request', start=(self.start-timedelta(days=3)).isoformat())
        self.assertFalse(Consultation.objects.exists())
        self.post('request',start=self.start.isoformat())
        booking=Consultation.objects.get()
        second=Consultation.objects.create(studio=self.studio,customer=self.other,
                            enquiry=self.create_item(self.other),start=self.start)
        self.client.force_login(self.owner)
        self.post('confirmed',booking=booking.pk)
        other_url=f'/inbox/{second.enquiry_id}/'
        confirm=dict(action='confirmed',booking=second.pk)
        self.client.post(other_url,confirm)
        second.refresh_from_db()
        self.assertEqual(second.status,'requested')
        self.post('cancelled',booking=booking.pk)
        self.client.post(other_url,confirm)
        second.refresh_from_db()
        self.assertEqual(second.status,'confirmed')
