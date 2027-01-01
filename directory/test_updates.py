from django.test import TestCase
from django.contrib.auth.models import User
from .models import Studio, Enquiry, Reply


class UpdatesTest(TestCase):
    def setUp(self):
        self.owner, self.customer, self.other = [User.objects.create_user(name)
                                                 for name in ['owner','customer','other']]
        studio = Studio.objects.create(owner=self.owner,name='Example',area='Madhapur',
                                       style='Modern',budget=4,bio='Studio')
        self.item = Enquiry.objects.create(studio=studio,customer=self.customer,
                                           email='demo@example.org',message='Brief')
        self.url = f'/updates/?thread={self.item.pk}'
        self.read = f'/inbox/{self.item.pk}/read/'
        self.client.force_login(self.owner)

    def test_thread_privacy(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code,404)
        self.assertEqual(self.client.post(self.read,{'through':0}).status_code,404)
        self.assertEqual(self.client.get('/updates/').json()['pending'],[])
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code,302)

    def test_message_cursor(self):
        self.assertEqual(self.client.get(self.url).json()['pending'],[self.item.pk])
        self.client.post(self.read,{'through':0})
        self.assertEqual(self.client.get(self.url).json()['pending'],[])
        first = Reply.objects.create(enquiry=self.item,author=self.owner,body='One')
        Reply.objects.create(enquiry=self.item,author=self.owner,body='Two')
        self.client.force_login(self.customer)
        self.client.post(self.read,{'through':first.pk})
        data = self.client.get(self.url+f'&after={first.pk}').json()
        self.assertEqual([r['body'] for r in data['replies']],['Two'])
        self.assertEqual(data['pending'],[self.item.pk])
        self.client.post(self.read,{'through':data['replies'][0]['id']})
        self.assertEqual(self.client.get(self.url).json()['pending'],[])
        self.assertEqual(self.client.get(self.url+'&after=bad').status_code,400)
