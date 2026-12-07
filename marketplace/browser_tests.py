import os
from io import BytesIO
from PIL import Image
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.contrib.auth import get_user_model
from .models import Product


class BrowserFlowTests(StaticLiveServerTestCase):
    def test_marketplace_flow(self):
        from playwright.sync_api import sync_playwright
        seller = get_user_model().objects.create_user(username='sample_seller', first_name='Sample catalog')
        p = Product.objects.create(seller=seller, title='Demo book', description='For class', price=300, category='Books', condition='Good', department='CSE', approved=True)
        image = BytesIO()
        Image.new('RGB', (100, 60), 'navy').save(image, format='PNG')
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None, headless=True)
            page = browser.new_page(viewport={'width': 1280, 'height': 800})
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(self.live_server_url + '/register.html')
            page.locator('[name=name]').fill('Fictional Student')
            page.locator('[name=username]').fill('fictional_demo')
            page.locator('[name=password]').fill('FictionalDemoPass123!')
            page.locator('#authForm button').click()
            page.wait_for_url('**/dashboard.html')
            page.locator('.sidebar').wait_for()
            page.goto(self.live_server_url + '/marketplace.html')
            page.locator('.card').wait_for()
            page.locator('[data-save]').click()
            page.locator('[data-save][aria-pressed=true]').wait_for()
            page.goto(self.live_server_url + f'/product_details.html?id={p.pk}')
            page.locator('[data-request]').click()
            page.locator('.toast').wait_for()
            page.goto(self.live_server_url + '/requests.html')
            page.locator('[data-transition=Cancelled]').click()
            page.get_by_text('Cancelled', exact=True).wait_for()
            page.goto(self.live_server_url + '/sell_product.html')
            page.locator('[name=title]').fill('Demo calculator')
            page.locator('[name=price]').fill('500')
            page.locator('[name=description]').fill('Fictional listing')
            page.locator('[name=image]').set_input_files({'name':'demo.png','mimeType':'image/png','buffer':image.getvalue()})
            page.locator('#preview').wait_for(state='visible')
            page.locator('#listingForm button[type=submit], #listingForm button:not([type])').click()
            page.wait_for_url('**/my_products.html')
            page.get_by_text('Demo calculator', exact=True).wait_for()
            page.locator('.list-item img').evaluate('(image) => image.decode()')
            page.get_by_role('link', name='Edit').click()
            page.locator('#removeImage').click()
            page.locator('#listingForm button[type=submit], #listingForm button:not([type])').click()
            page.wait_for_url('**/my_products.html')
            page.get_by_text('Demo calculator', exact=True).wait_for()
            page.set_viewport_size({'width':390,'height':844})
            page.goto(self.live_server_url + '/index.html')
            page.locator('.hero').wait_for()
            self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'),390)
            self.assertEqual(errors, [])
            browser.close()
