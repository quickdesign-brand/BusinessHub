from django.db import models
from django.contrib.auth.models import User

AREAS = ['Jubilee Hills','Banjara Hills','Madhapur','Gachibowli','Kondapur','Manikonda','Hyderabad']
STYLES = ['Contemporary','Minimalist','Modern','Traditional','Luxury','Scandinavian']


class Studio(models.Model):
    owner = models.OneToOneField(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=48)
    area = models.CharField(max_length=40, choices=[(x,x) for x in AREAS])
    style = models.CharField(max_length=40, choices=[(x,x) for x in STYLES])
    budget = models.DecimalField(max_digits=7, decimal_places=2, verbose_name='Starting budget (₹ lakh)')
    bio = models.TextField(max_length=1500)


class Photo(models.Model):
    studio = models.ForeignKey(Studio, on_delete=models.CASCADE)
    jpeg = models.BinaryField()


class Enquiry(models.Model):
    studio = models.ForeignKey(Studio, on_delete=models.CASCADE)
    customer = models.ForeignKey(User, on_delete=models.CASCADE)
    email = models.EmailField(verbose_name='Reply email')
    message = models.TextField(max_length=2000)
    created = models.DateTimeField(auto_now_add=True)
