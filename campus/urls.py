from django.contrib import admin
from django.urls import include, path
from django.shortcuts import render
from django.http import Http404
from django.views.decorators.csrf import ensure_csrf_cookie
from django.conf import settings

PAGES = {'index', 'marketplace', 'product_details', 'login', 'register', 'sell_product', 'edit_product', 'dashboard', 'my_products', 'requests', 'messages', 'profile', 'wishlist', 'reviews', 'report', '404', '500'}

@ensure_csrf_cookie
def frontend(request, page='index'):
    if page not in PAGES:
        raise Http404
    return render(request, 'marketplace/app.html', {'page': page, 'public_registration': settings.PUBLIC_REGISTRATION})

urlpatterns = [path('admin/', admin.site.urls), path('api/', include('marketplace.urls')), path('', frontend), path('<str:page>.html', frontend)]
