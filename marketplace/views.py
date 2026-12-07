import json
from django.conf import settings
import base64
import binascii
from io import BytesIO
from PIL import Image, ImageOps, UnidentifiedImageError
from functools import wraps
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from .models import Product, Profile, Wishlist, PurchaseRequest, Report, DemoMessage, DEPARTMENTS

def error(message, status=400):
    return JsonResponse({'error': message}, status=status)

def endpoint(*methods, auth=False):
    def decorate(fn):
        @wraps(fn)
        def wrapper(request, *args, **kwargs):
            if request.method not in methods:
                return error('Method not allowed', 405)
            if auth and not request.user.is_authenticated:
                return error('Login required', 401)
            try:
                data = json.loads(request.body or b'{}') if request.method in ('POST', 'PATCH', 'DELETE') else {}
                if not isinstance(data, dict):
                    return error('Expected JSON object')
                return fn(request, data, *args, **kwargs)
            except (ValueError, TypeError, UnicodeError):
                return error('Invalid input')
            except ValidationError as exc:
                return JsonResponse({'error': exc.messages}, status=400)
            except IntegrityError:
                return error('Duplicate or conflicting record', 409)
        return wrapper
    return decorate

def serialize(p, user):
    return {'id': p.pk, 'title': p.title, 'price': p.price, 'description': p.description, 'category': p.category, 'condition': p.condition, 'department': p.department, 'status': p.status, 'approved': p.approved, 'seller': p.seller.first_name or p.seller.username, 'owner': p.seller_id == user.pk, 'created': p.created.isoformat(), 'image': f'/api/products/{p.pk}/image/' if p.image else None}

def normalize_image(value):
    if value is None:
        return b''
    if not isinstance(value, str) or len(value) > 1333400:
        raise ValidationError('Image must be under 1 MB.')
    headers = {'data:image/png;base64': 'PNG', 'data:image/jpeg;base64': 'JPEG', 'data:image/webp;base64': 'WEBP'}
    header, sep, encoded = value.partition(',')
    if not sep or header not in headers:
        raise ValidationError('Choose a PNG, JPEG or WebP image.')
    try:
        raw = base64.b64decode(encoded, validate=True)
        if len(raw) > 1000000:
            raise ValueError
        with Image.open(BytesIO(raw)) as image:
            if image.format != headers[header] or image.width * image.height > 16000000 or getattr(image, 'n_frames', 1) != 1:
                raise ValueError
            image = ImageOps.exif_transpose(image).convert('RGB')
            image.thumbnail((1000, 1000))
            output = BytesIO()
            clean = Image.new('RGB', image.size)
            clean.paste(image)
            clean.save(output, format='JPEG', quality=85)
            return output.getvalue()
    except (ValueError, OSError, binascii.Error, UnidentifiedImageError, Image.DecompressionBombError):
        raise ValidationError('Invalid or unsupported image.')

@endpoint('GET')
def product_image(request, data, pk):
    p = Product.objects.filter(pk=pk).first()
    if not p or not p.image or (not p.approved and p.seller_id != request.user.pk and not request.user.has_perm('marketplace.change_product')):
        return error('Image not found', 404)
    response = HttpResponse(bytes(p.image), content_type='image/jpeg')
    response['Cache-Control'] = 'private, no-store'
    response['X-Content-Type-Options'] = 'nosniff'
    return response

@ensure_csrf_cookie
@endpoint('GET')
def session(request, data):
    u = request.user
    return JsonResponse({'authenticated': u.is_authenticated, 'user': {'username': u.username, 'name': u.first_name, 'department': getattr(getattr(u, 'profile', None), 'department', '')} if u.is_authenticated else None})

@endpoint('POST')
def register(request, data):
    if not settings.PUBLIC_REGISTRATION:
        return error('Public signup is disabled for this academic demo. Ask the administrator for a fictional demonstration account.', 403)
    username = data.get('username', '')
    name = data.get('name', '')
    password = data.get('password', '')
    department = data.get('department', '')
    if not all(isinstance(x, str) for x in (username, name, password, department)) or not name.strip() or len(name) > 40 or department not in DEPARTMENTS:
        return error('Invalid registration details')
    User = get_user_model()
    u = User(username=username, first_name=name)
    u.full_clean(exclude=['password'])
    validate_password(password, u)
    u.set_password(password)
    with transaction.atomic():
        u.save()
        Profile.objects.create(user=u, department=department)
    login(request, u)
    return JsonResponse({'id': u.pk}, status=201)

@endpoint('POST')
def sign_in(request, data):
    u = authenticate(request, username=data.get('username'), password=data.get('password'))
    if u is None:
        return error('Invalid credentials', 401)
    login(request, u)
    return JsonResponse({'authenticated': True})

@endpoint('POST', auth=True)
def sign_out(request, data):
    logout(request)
    return JsonResponse({'authenticated': False})

@endpoint('GET', 'POST')
def products(request, data):
    if request.method == 'POST':
        if not request.user.is_authenticated:
            return error('Login required', 401)
        p = Product(seller=request.user)
        for key in ('title', 'description', 'price', 'category', 'condition', 'department'):
            if key in data:
                setattr(p, key, data[key])
        p.full_clean()
        if 'image' in data:
            p.image = normalize_image(data['image'])
        p.save()
        return JsonResponse(serialize(p, request.user), status=201)
    qs = Product.objects.filter(approved=True).select_related('seller')
    if request.GET.get('mine') == '1':
        if not request.user.is_authenticated:
            return error('Login required', 401)
        qs = Product.objects.filter(seller=request.user)
    q = request.GET.get('q')
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
    for key in ('category', 'condition', 'department', 'status'):
        if request.GET.get(key):
            qs = qs.filter(**{key: request.GET[key]})
    for key, lookup in [('min', 'price__gte'), ('max', 'price__lte')]:
        if request.GET.get(key):
            qs = qs.filter(**{lookup: int(request.GET[key])})
    order = {'Price: low to high': 'price', 'Price: high to low': '-price'}.get(request.GET.get('sort'), '-created')
    page = max(1, int(request.GET.get('page', '1')))
    return JsonResponse({'count': qs.count(), 'results': [serialize(p, request.user) for p in qs.order_by(order, 'pk')[(page-1)*24:page*24]]})

@endpoint('GET', 'PATCH', 'DELETE')
def product(request, data, pk):
    p = Product.objects.filter(pk=pk).first()
    if not p or (not p.approved and p.seller_id != request.user.pk):
        return error('Listing not found', 404)
    if request.method == 'GET':
        return JsonResponse(serialize(p, request.user))
    if not request.user.is_authenticated or p.seller_id != request.user.pk:
        return error('Not permitted', 403)
    if request.method == 'DELETE':
        p.delete()
        return JsonResponse({'deleted': True})
    for key in ('title', 'description', 'price', 'category', 'condition', 'department', 'status'):
        if key in data:
            setattr(p, key, data[key])
    p.approved = False
    p.full_clean()
    if 'image' in data:
        p.image = normalize_image(data['image'])
    p.save()
    return JsonResponse(serialize(p, request.user))

@endpoint('GET', 'POST', auth=True)
def wishlist(request, data):
    if request.method == 'GET':
        return JsonResponse({'results': [serialize(w.product, request.user) for w in Wishlist.objects.filter(user=request.user, product__approved=True).select_related('product__seller')]})
    p = Product.objects.filter(pk=data.get('product'), approved=True).first()
    if not p:
        return error('Listing not found', 404)
    w, created = Wishlist.objects.get_or_create(user=request.user, product=p)
    if not created:
        w.delete()
    return JsonResponse({'saved': created})

@endpoint('GET', 'POST', auth=True)
def requests(request, data):
    if request.method == 'GET':
        qs = PurchaseRequest.objects.filter(Q(buyer=request.user) | Q(product__seller=request.user))
        return JsonResponse({'results': list(qs.values('id', 'product_id', 'status', 'buyer_id'))})
    p = Product.objects.filter(pk=data.get('product'), approved=True, status='Available').exclude(seller=request.user).first()
    if not p:
        return error('Listing unavailable', 404)
    r, created = PurchaseRequest.objects.get_or_create(buyer=request.user, product=p)
    return JsonResponse({'id': r.pk, 'status': r.status}, status=201 if created else 200)

@endpoint('POST', auth=True)
def report(request, data):
    p = Product.objects.filter(pk=data.get('product'), approved=True).first()
    if not p:
        return error('Listing not found', 404)
    r = Report(reporter=request.user, product=p, reason=data.get('reason', ''), details=data.get('details', ''))
    r.full_clean()
    r.save()
    return JsonResponse({'id': r.pk}, status=201)

@endpoint('GET', 'PATCH', auth=True)
def profile(request, data):
    u = request.user
    p, _ = Profile.objects.get_or_create(user=u, defaults={'department': 'CSE'})
    if request.method == 'PATCH':
        name = data.get('name', u.first_name or u.username)
        department = data.get('department', p.department)
        if not isinstance(name, str) or not name.strip() or len(name) > 40 or department not in DEPARTMENTS:
            return error('Invalid profile details')
        with transaction.atomic():
            u.first_name = name.strip()
            u.save(update_fields=['first_name'])
            p.department = department
            p.save(update_fields=['department'])
    return JsonResponse({'name': u.first_name or u.username, 'username': u.username, 'department': p.department})

@endpoint('PATCH', auth=True)
def request_status(request, data, pk):
    r = PurchaseRequest.objects.filter(pk=pk).filter(Q(buyer=request.user) | Q(product__seller=request.user)).select_related('product').first()
    if not r:
        return error('Request not found', 404)
    target = data.get('status')
    allowed = ['Cancelled'] if r.buyer_id == request.user.pk else ['Accepted', 'Declined']
    if r.status != 'Pending' or target not in allowed:
        return error('Invalid status transition', 409)
    if target == 'Accepted' and (not r.product.approved or r.product.status != 'Available'):
        return error('Listing unavailable', 409)
    changed = PurchaseRequest.objects.filter(pk=pk, status='Pending').update(status=target)
    if not changed:
        return error('Request was already updated', 409)
    return JsonResponse({'id': r.pk, 'status': target})

@endpoint('GET', 'POST', auth=True)
def demo_messages(request, data, pk):
    p = Product.objects.filter(pk=pk, approved=True).first()
    if not p:
        return error('Listing not found', 404)
    qs = DemoMessage.objects.filter(user=request.user, product=p)
    if request.method == 'POST':
        m = DemoMessage(user=request.user, product=p, text=data.get('text', ''))
        m.full_clean()
        m.save()
        return JsonResponse({'id': m.pk, 'text': m.text, 'demo': True}, status=201)
    return JsonResponse({'demo': True, 'results': list(qs.order_by('created').values('id', 'text', 'created'))})
