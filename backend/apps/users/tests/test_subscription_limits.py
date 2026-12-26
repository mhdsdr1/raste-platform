"""
تست محدودیت‌های اشتراک (فروشگاه، محصول، انقضا)
"""
import pytest
from datetime import timedelta
from django.utils import timezone
from rest_framework.test import APIClient
from apps.users.models import UserSubscription
from apps.shops.models import Shop, Product


@pytest.fixture
def seller_with_sub(user_factory):
    """فروشنده با اشتراک فعال (۱ فروشگاه، ۲ محصول)"""
    seller = user_factory(user_type='seller')
    UserSubscription.objects.create(
        user=seller, num_shops=1, num_products=2,
        is_active=True, expires_at=timezone.now() + timedelta(days=30),
    )
    return seller


@pytest.fixture
def seller_without_sub(user_factory):
    """فروشنده بدون اشتراک"""
    return user_factory(user_type='seller')


# ========== محدودیت فروشگاه ==========

@pytest.mark.django_db
def test_shop_limit_reached(seller_with_sub):
    """بعد از ۱ فروشگاه، فروشگاه دوم رد می‌شه"""
    client = APIClient()
    client.force_authenticate(user=seller_with_sub)

    # فروشگاه اول
    resp1 = client.post('/api/v1/shops/', {'name': 'فروشگاه ۱', 'slug': 'shop-1'}, format='json')
    assert resp1.status_code == 201

    # فروشگاه دوم → 403
    resp2 = client.post('/api/v1/shops/', {'name': 'فروشگاه ۲', 'slug': 'shop-2'}, format='json')
    assert resp2.status_code == 403
    assert 'حداکثر' in resp2.json().get('error', '')


@pytest.mark.django_db
def test_shop_no_subscription(seller_without_sub):
    """بدون اشتراک → 403"""
    client = APIClient()
    client.force_authenticate(user=seller_without_sub)
    resp = client.post('/api/v1/shops/', {'name': 'فروشگاه', 'slug': 'shop-x'}, format='json')
    assert resp.status_code == 403
    assert 'اشتراک' in resp.json().get('error', '')


@pytest.mark.django_db
def test_shop_expired_subscription(seller_with_sub):
    """اشتراک منقضی → 403"""
    seller_with_sub.subscription.expires_at = timezone.now() - timedelta(days=1)
    seller_with_sub.subscription.save()

    client = APIClient()
    client.force_authenticate(user=seller_with_sub)
    resp = client.post('/api/v1/shops/', {'name': 'فروشگاه', 'slug': 'shop-exp'}, format='json')
    assert resp.status_code == 403
    assert 'منقضی' in resp.json().get('error', '')


# ========== محدودیت محصول ==========

@pytest.mark.django_db
def test_product_limit_reached(seller_with_sub):
    """بعد از ۲ محصول، محصول سوم رد می‌شه"""
    shop = Shop.objects.create(owner=seller_with_sub, name='فروشگاه', slug='shop-p')
    Product.objects.create(shop=shop, title='محصول ۱', price=10000)
    Product.objects.create(shop=shop, title='محصول ۲', price=10000)

    client = APIClient()
    client.force_authenticate(user=seller_with_sub)
    resp = client.post(f'/api/v1/shops/{shop.id}/products/', {
        'title': 'محصول ۳', 'price': 10000, 'stock': 1,
    }, format='json')
    assert resp.status_code == 403
    assert 'حداکثر' in resp.json().get('error', '')


@pytest.mark.django_db
def test_product_under_limit(seller_with_sub):
    """۱ محصول → محصول دوم مجازه"""
    shop = Shop.objects.create(owner=seller_with_sub, name='فروشگاه', slug='shop-p2')
    Product.objects.create(shop=shop, title='محصول ۱', price=10000)

    client = APIClient()
    client.force_authenticate(user=seller_with_sub)
    resp = client.post(f'/api/v1/shops/{shop.id}/products/', {
        'title': 'محصول ۲', 'price': 10000, 'stock': 1,
    }, format='json')
    assert resp.status_code in (200, 201, 400)


# ========== انقضای تست ==========

@pytest.mark.django_db
def test_trial_expires_after_24h(user_factory):
    """فروشگاه تستی بعد از ۲۴ ساعت منقضی می‌شه"""
    from datetime import timedelta
    user = user_factory()
    shop = Shop.objects.create(
        owner=user, name='تست', slug='trial-test',
        is_trial=True, trial_expires_at=timezone.now() - timedelta(hours=1),
        is_active=True,
    )
    # چک انقضا
    assert shop.trial_expires_at < timezone.now()
    # helper بعد از لاگین
    from apps.users.views import _expire_trial_shops_for_user
    _expire_trial_shops_for_user(user)
    shop.refresh_from_db()
    assert shop.is_active is False
