from io import BytesIO
from PIL import Image
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, Client
from .models import Studio, Enquiry


class Journey(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user('designer')
        self.buyer = User.objects.create_user('buyer')
        self.client.force_login(self.owner)
        self.data = dict(name='Studio A',area='Madhapur',style='Modern',budget='2',bio='Kitchens')
        file = BytesIO()
        Image.new('RGB',(5,5)).save(file,'PNG')
        response = self.client.post('/studio/',dict(self.data,photos=SimpleUploadedFile('1.png',file.getvalue())))
        self.assertEqual(response.status_code,302)
        self.studio = Studio.objects.get()

    def test_public_portfolio(self):
        visitor = Client()
        self.assertContains(visitor.get('/'),'Studio A')
        image = visitor.get('/photos/1/')
        self.assertEqual(image['Content-Type'],'image/jpeg')
        Image.open(BytesIO(image.content)).verify()
        self.assertEqual(visitor.get('/studio/').status_code,302)
        self.assertEqual(visitor.get('/inbox/').status_code,302)
        self.assertEqual(visitor.get('/contact/1/').status_code,302)

    def test_private_enquiries(self):
        data = dict(email='customer@example.org',message='Kitchen enquiry')
        self.assertEqual(self.client.post('/contact/1/',data).status_code,403)
        self.client.force_login(self.buyer)
        self.assertRedirects(self.client.post('/contact/1/',data),'/inbox/')
        self.assertContains(self.client.get('/inbox/'),data['message'])
        self.client.force_login(User.objects.create_user('other'))
        self.assertNotContains(self.client.get('/inbox/'),data['message'])
        self.client.force_login(self.owner)
        self.assertContains(self.client.get('/inbox/'),data['message'])
        self.assertEqual(Enquiry.objects.count(),1)

    def test_ownership(self):
        self.client.force_login(self.buyer)
        self.client.post('/studio/',dict(self.data,name='Other',owner=self.owner.id))
        self.assertEqual(Studio.objects.get().name,'Studio A')
        self.client.force_login(self.owner)
        self.client.post('/studio/',dict(self.data,name='Updated'))
        self.assertEqual(Studio.objects.get().name,'Updated')

    def test_bad_media(self):
        response=self.client.post('/studio/',dict(self.data,photos=SimpleUploadedFile('x.png',b'bad')))
        self.assertContains(response,'Choose valid')
        self.assertEqual(self.studio.photo_set.count(),1)

    def test_signup(self):
        client=Client()
        self.assertContains(client.get('/login/'),'Sign in')
        self.assertContains(client.get('/register/'),'Create account')
        from django.utils.crypto import get_random_string
        password=get_random_string(24)
        response=client.post('/register/',dict(username='newuser',password1=password,password2=password))
        self.assertRedirects(response,'/')
        self.assertEqual(client.get('/studio/').status_code,200)
        client.post('/logout/')
        self.assertEqual(client.get('/studio/').status_code,302)
