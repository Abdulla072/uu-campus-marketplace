import json
import base64
from io import BytesIO
from PIL import Image
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from .models import Product

class ApiTests(TestCase):
    def setUp(self):
        self.seller = get_user_model().objects.create_user(username='seller', password='DemoPass123!')
        self.buyer = get_user_model().objects.create_user(username='buyer', password='DemoPass123!')
        self.payload = dict(title='Math book', description='Used book', price=300, category='Books', condition='Good', department='CSE')
        self.item = Product.objects.create(seller=self.seller, approved=True, **self.payload)

    def send(self, url, data, method='post'):
        return getattr(self.client, method)(url, json.dumps(data), content_type='application/json')

    def test_public_list(self):
        self.assertEqual(self.client.get('/api/products/?category=Books').json()['count'], 1)
        self.assertEqual(self.client.get('/api/products/?min=400').json()['count'], 0)

    def test_create_requires_login(self):
        self.assertEqual(self.send('/api/products/', self.payload).status_code, 401)

    def test_create_and_validation(self):
        self.client.force_login(self.seller)
        self.assertEqual(self.send('/api/products/', self.payload).status_code, 201)
        self.assertEqual(self.send('/api/products/', {**self.payload, 'price': -1}).status_code, 400)
        self.assertEqual(self.client.get('/api/products/').json()['count'], 1)

    def test_owner_only(self):
        self.client.force_login(self.buyer)
        self.assertEqual(self.send(f'/api/products/{self.item.pk}/', {'price': 3}, 'patch').status_code, 403)

    def test_wishlist(self):
        self.client.force_login(self.buyer)
        self.assertTrue(self.send('/api/wishlist/', {'product': self.item.pk}).json()['saved'])
        self.assertFalse(self.send('/api/wishlist/', {'product': self.item.pk}).json()['saved'])

    def test_request_deduplication(self):
        self.client.force_login(self.buyer)
        self.assertEqual(self.send('/api/requests/', {'product': self.item.pk}).status_code, 201)
        self.assertEqual(self.send('/api/requests/', {'product': self.item.pk}).status_code, 200)

    def test_register_and_session(self):
        response = self.send('/api/register/', {'username': 'fictionalstudent', 'name': 'Demo', 'department': 'CSE', 'password': 'A-safe-demo-password-123!'})
        self.assertEqual(response.status_code, 201)
        self.assertTrue(self.client.get('/api/session/').json()['authenticated'])

    def test_csrf_required(self):
        c = Client(enforce_csrf_checks=True)
        self.assertEqual(c.post('/api/register/', '{}', content_type='application/json').status_code, 403)

    def test_report(self):
        self.client.force_login(self.buyer)
        self.assertEqual(self.send('/api/reports/', {'product': self.item.pk, 'reason': 'Other', 'details': 'Demo concern'}).status_code, 201)

    def test_invalid_json(self):
        self.assertEqual(self.client.post('/api/login/', '[1]', content_type='application/json').status_code, 400)

    def test_profile_update(self):
        self.client.force_login(self.buyer)
        self.assertEqual(self.send('/api/profile/', {'name': 'Demo Buyer', 'department': 'EEE'}, 'patch').status_code, 200)
        self.assertEqual(self.client.get('/api/profile/').json()['department'], 'EEE')

    def test_request_transition(self):
        self.client.force_login(self.buyer)
        pk = self.send('/api/requests/', {'product': self.item.pk}).json()['id']
        self.client.force_login(self.seller)
        self.assertEqual(self.send(f'/api/requests/{pk}/', {'status': 'Accepted'}, 'patch').status_code, 200)

    def test_demo_message_roundtrip(self):
        self.client.force_login(self.buyer)
        url = f'/api/demo-messages/{self.item.pk}/'
        self.assertEqual(self.send(url, {'text': 'Thank you!'}).status_code, 201)
        self.assertEqual(len(self.client.get(url).json()['results']), 1)
        self.client.force_login(self.seller)
        self.assertEqual(self.client.get(url).json()['results'], [])

    def test_frontend_routes(self):
        for page in ['', 'marketplace.html', 'login.html', 'register.html', 'dashboard.html', 'product_details.html', 'messages.html']:
            response = self.client.get('/' + page)
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, '/static/js/integration.js')
            self.assertIn('csrftoken', response.cookies)

    def test_image_create_replace_remove(self):
        self.client.force_login(self.seller)
        stream = BytesIO()
        Image.new('RGB', (120, 80), 'blue').save(stream, format='PNG')
        image = 'data:image/png;base64,' + base64.b64encode(stream.getvalue()).decode()
        result = self.send('/api/products/', {**self.payload, 'image': image})
        self.assertEqual(result.status_code, 201)
        url = result.json()['image']
        self.assertEqual(self.client.get(url).headers['Content-Type'], 'image/jpeg')
        pk = result.json()['id']
        self.assertEqual(self.send(f'/api/products/{pk}/', {'image': image}, 'patch').status_code, 200)
        self.assertEqual(self.send(f'/api/products/{pk}/', {'image': None}, 'patch').json()['image'], None)

    def test_image_invalid_format(self):
        self.client.force_login(self.seller)
        self.assertEqual(self.send('/api/products/', {**self.payload, 'image': 'not an image'}).status_code, 400)
