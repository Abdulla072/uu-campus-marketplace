import json
import base64
from io import BytesIO
from http.cookiejar import CookieJar
from urllib.request import build_opener, HTTPCookieProcessor, Request
from PIL import Image
from django.contrib.staticfiles.testing import StaticLiveServerTestCase


class HttpFlowTests(StaticLiveServerTestCase):
    def test_http_flow(self):
        jar = CookieJar()
        opener = build_opener(HTTPCookieProcessor(jar))
        def call(path, method='GET', data=None):
            token = next((c.value for c in jar if c.name == 'csrftoken'), '')
            req = Request(self.live_server_url + path, method=method, data=json.dumps(data).encode() if data is not None else None, headers={'Content-Type':'application/json', 'X-CSRFToken': token})
            with opener.open(req, timeout=10) as response:
                return response.status, response.read(), response.headers.get_content_type()
        self.assertEqual(call('/')[0], 200)
        self.assertEqual(call('/static/js/integration.js')[0], 200)
        self.assertEqual(call('/api/register/', 'POST', {'name':'Demo Student', 'username':'demo_http', 'department':'CSE', 'password':'Fictional-Http-Demo-123!'})[0], 201)
        self.assertTrue(json.loads(call('/api/session/')[1])['authenticated'])
        stream = BytesIO()
        Image.new('RGB', (80, 80), 'green').save(stream, 'PNG')
        image = 'data:image/png;base64,' + base64.b64encode(stream.getvalue()).decode()
        product = {'title':'Demo textbook','description':'Fictional listing','price':250,'category':'Books','condition':'Good','department':'CSE','image':image}
        response = call('/api/products/', 'POST', product)
        self.assertEqual(response[0], 201)
        listing = json.loads(response[1])
        self.assertEqual(call(listing['image'])[2], 'image/jpeg')
        self.assertEqual(json.loads(call('/api/products/?mine=1')[1])['count'], 1)
        self.assertEqual(call(f"/api/products/{listing['id']}/", 'PATCH', {'image':None})[0], 200)
        self.assertEqual(call('/api/profile/', 'PATCH', {'name':'Updated Demo'})[0], 200)
        self.assertEqual(call('/api/logout/', 'POST', {})[0], 200)
        self.assertFalse(json.loads(call('/api/session/')[1])['authenticated'])
