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
    seen = models.BooleanField(default=False)
    studio = models.ForeignKey(Studio, on_delete=models.CASCADE)
    customer = models.ForeignKey(User, on_delete=models.CASCADE)
    email = models.EmailField(verbose_name='Reply email')
    message = models.TextField(max_length=2000)
    created = models.DateTimeField(auto_now_add=True)

class Reply(models.Model):
    seen = models.BooleanField(default=False)
    enquiry = models.ForeignKey(Enquiry, on_delete=models.CASCADE)
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    body = models.TextField(max_length=2000)
    created = models.DateTimeField(auto_now_add=True)


class Consultation(models.Model):
    enquiry = models.ForeignKey(Enquiry, on_delete=models.CASCADE)
    studio = models.ForeignKey(Studio, on_delete=models.CASCADE)
    customer = models.ForeignKey(User, on_delete=models.CASCADE)
    start = models.DateTimeField()
    status = models.CharField(max_length=12, default='requested')

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=[party, 'start'], condition=models.Q(status='confirmed'),
                                    name='confirmed_slot_' + party)
            for party in ('studio','customer')
        ] + [
            models.UniqueConstraint(fields=['enquiry'], condition=models.Q(status__in=['requested','confirmed']),
                                    name='one_active_consultation')
        ]


class Review(models.Model):
    studio = models.ForeignKey(Studio, on_delete=models.CASCADE)
    customer = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField(choices=[(n,str(n)) for n in range(1,6)])
    comment = models.TextField(max_length=800)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['studio','customer'], name='one_review_per_studio_customer')]
