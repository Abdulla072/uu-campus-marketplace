from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from marketplace.models import Product

class Command(BaseCommand):
    help = 'Add fictional, approved demo listings; no real sellers or transactions.'

    def handle(self, *args, **options):
        user, created = get_user_model().objects.get_or_create(username='sample_catalog', defaults={'first_name': 'Sample catalog'})
        if created:
            user.set_unusable_password()
            user.save(update_fields=['password'])
        for title, price, category in [('Algorithms textbook', 850, 'Books'), ('Scientific calculator', 1250, 'Calculators'), ('USB keyboard', 700, 'Electronics'), ('Campus backpack', 900, 'Bags'), ('Black hoodie', 450, 'Clothing'), ('Drawing kit', 350, 'Stationery'), ('Digital watch', 550, 'Accessories')]:
            Product.objects.get_or_create(seller=user, title=title, defaults=dict(price=price, category=category, condition='Good', department='CSE', description='Fictional example for the academic demo.', approved=True))
        self.stdout.write(self.style.SUCCESS('Sample catalog ready.'))
