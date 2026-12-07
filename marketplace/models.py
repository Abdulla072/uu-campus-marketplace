from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models

CATEGORIES = ['Books', 'Calculators', 'Electronics', 'Bags', 'Clothing', 'Stationery', 'Accessories']
DEPARTMENTS = ['CSE', 'EEE', 'BBA', 'English', 'Textile Engineering', 'Law']
CONDITIONS = ['Like new', 'Good', 'Fair']
def choices(values):
    return [(v, v) for v in values]

class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    department = models.CharField(max_length=40, choices=choices(DEPARTMENTS))

class Product(models.Model):
    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=90)
    description = models.TextField(max_length=1000)
    price = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(1000000)])
    category = models.CharField(max_length=30, choices=choices(CATEGORIES))
    condition = models.CharField(max_length=20, choices=choices(CONDITIONS))
    department = models.CharField(max_length=40, choices=choices(DEPARTMENTS))
    status = models.CharField(max_length=20, choices=choices(['Available', 'Sold']), default='Available')
    approved = models.BooleanField(default=False)
    image = models.BinaryField(blank=True, default=bytes, editable=False)
    created = models.DateTimeField(auto_now_add=True)

class Wishlist(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['user', 'product'], name='unique_saved_product')]

class PurchaseRequest(models.Model):
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=choices(['Pending', 'Accepted', 'Declined', 'Cancelled']), default='Pending')
    created = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['buyer', 'product'], name='unique_purchase_request')]

class Report(models.Model):
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    reason = models.CharField(max_length=40, choices=choices(['Prohibited item', 'Misleading listing', 'Harassment', 'Other']))
    details = models.TextField(max_length=1000)
    created = models.DateTimeField(auto_now_add=True)

class DemoMessage(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    text = models.CharField(max_length=100, choices=choices(['Is this item available?', 'What is the condition?', 'Thank you!']))
    created = models.DateTimeField(auto_now_add=True)
