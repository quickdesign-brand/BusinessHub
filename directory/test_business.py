from datetime import timedelta
from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone
from .models import Studio, Enquiry, Quotation


class BusinessTests(TestCase):
    def setUp(self):
        self.owner, self.customer, self.other = [User.objects.create_user(name)
            for name in ['designer','customer','other']]
        studio = Studio.objects.create(owner=self.owner,name='Demo',area='Madhapur',
                                       style='Modern',budget=5,bio='Home')
        self.item = Enquiry.objects.create(customer=self.customer,studio=studio,
                                           email='buyer@example.org',message='Kitchen')
        self.client.force_login(self.owner)
        self.url = f'/business/{self.item.pk}/'
        self.today = timezone.localdate()
        self.data = {'action':'quote','valid_until':self.today,'terms':'Delivery included',
                     'form-TOTAL_FORMS':'2','form-INITIAL_FORMS':'0',
                     'form-0-description':'Cabinet','form-0-quantity':2,'form-0-rate':'100.75',
                     'form-1-description':'Sink','form-1-quantity':1,'form-1-rate':'300.50'}

    def test_follow_up(self):
        self.assertContains(self.client.get(self.url),'Send quotation')
        self.client.post(self.url,dict(action='edit',stage='Contacted',progress=0,
                                       notes='Confidential',follow_up=self.today))
        self.assertEqual(self.client.get('/business/?stage=due').context['due'],1)
        self.client.force_login(self.customer)
        self.assertEqual(self.client.get(self.url).status_code,404)
        self.assertNotContains(self.client.get(f'/inbox/{self.item.pk}/'),'Confidential')

    def test_accept(self):
        response = self.client.post(self.url,self.data)
        q = Quotation.objects.get()
        self.assertEqual(q.total,502)
        url = response.url
        self.assertEqual(self.client.post(url,{'decision':'Accepted'}).status_code,403)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code,404)
        self.client.force_login(self.customer)
        self.assertContains(self.client.get(url),'Accept quotation')
        self.client.post(url,{'decision':'Accepted'})
        self.assertEqual(self.client.post(url,{'decision':'Declined'}).status_code,403)
        self.item.refresh_from_db()
        self.assertEqual(self.item.stage,'In progress')
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get('/business/').context['value'],502)

    def test_revisions(self):
        first = self.client.post(self.url,self.data).url
        self.client.post(self.url,self.data)
        self.client.force_login(self.customer)
        self.assertEqual(self.client.post(first,{'decision':'Accepted'}).status_code,403)
        active = Quotation.objects.get(status='Pending')
        active.valid_until=self.today-timedelta(days=1)
        active.save()
        self.assertEqual(self.client.post(f'/quotes/{active.pk}/',{'decision':'Accepted'}).status_code,403)

    def test_invalid_line(self):
        self.client.post(self.url,{**self.data,'form-1-quantity':-1})
        self.assertFalse(Quotation.objects.exists())
