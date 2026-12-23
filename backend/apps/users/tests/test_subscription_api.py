"""
تست endpointهای plan-config + subscription
"""
import pytest
from rest_framework.test import APIClient
from apps.users.models import User, PlanConfig, UserSubscription


@pytest.fixture
def owner_client(owner_factory):
    owner = owner_factory()
    client = APIClient()
    client.force_authenticate(user=owner)
    return client, owner


@pytest.fixture
def user_client(user_factory):
    user = user_factory()
    client = APIClient()
    client.force_authenticate(user=user)
    return client, user


# ========== plan-config ==========

@pytest.mark.django_db
def test_plan_config_get_public():
    """GET plan-config — همه می‌تونن"""
    client = APIClient()
    resp = client.get('/api/v1/users/plan-config/')
    assert resp.status_code == 200
    data = resp.json()
    assert data['price_per_shop'] == 500000
    assert data['price_per_10_products'] == 150000
    assert data['trial_shop_days'] == 1  # ۲۴ ساعت
    assert len(data['financial_features']) == 3


@pytest.mark.django_db
def test_plan_config_update_requires_owner(user_client):
    """PUT plan-config — کاربر عادی → 403"""
    client, user = user_client
    resp = client.put('/api/v1/users/plan-config/update/', {
        'price_per_shop': 600000,
    }, format='json')
    assert resp.status_code == 403


@pytest.mark.django_db
def test_plan_config_update_owner(owner_client):
    """PUT plan-config — owner موفق"""
    client, owner = owner_client
    resp = client.put('/api/v1/users/plan-config/update/', {
        'price_per_shop': 600000,
    }, format='json')
    assert resp.status_code == 200
    data = resp.json()
    assert data['price_per_shop'] == 600000


# ========== subscription calculate ==========

@pytest.mark.django_db
def test_calculate_basic(user_client):
    """محاسبه: ۱ فروشگاه + ۱۰ محصول = ۵۰۰k + ۱۵۰k = ۶۵۰k"""
    client, user = user_client
    resp = client.post('/api/v1/users/subscription/calculate/', {
        'num_shops': 1,
        'num_products': 10,
        'selected_features': [],
    }, format='json')
    assert resp.status_code == 200
    data = resp.json()
    assert data['total_price'] == 650000
    assert data['final_price'] == 650000


@pytest.mark.django_db
def test_calculate_with_features(user_client):
    """محاسبه: ۲ فروشگاه + ۳۰ محصول + ۲ قابلیت"""
    client, user = user_client
    resp = client.post('/api/v1/users/subscription/calculate/', {
        'num_shops': 2,
        'num_products': 30,
        'selected_features': ['expenses', 'debts'],
    }, format='json')
    assert resp.status_code == 200
    data = resp.json()
    # 2×500k + 3×150k + 2×1k = 1000k + 450k + 2k = 1452k
    assert data['total_price'] == 1452000


@pytest.mark.django_db
def test_calculate_rounding_products(user_client):
    """محصول ۱۵ → گرد به ۲۰"""
    client, user = user_client
    resp = client.post('/api/v1/users/subscription/calculate/', {
        'num_shops': 1,
        'num_products': 15,
        'selected_features': [],
    }, format='json')
    data = resp.json()
    # 500k + 2×150k = 800k
    assert data['total_price'] == 800000


@pytest.mark.django_db
def test_calculate_trial(user_client):
    """فروشگاه تستی → قیمت ۰"""
    client, user = user_client
    resp = client.post('/api/v1/users/subscription/calculate/', {
        'is_trial': True,
    }, format='json')
    assert resp.status_code == 200
    data = resp.json()
    assert data['is_trial'] is True
    assert data['total_price'] == 0
    assert data['final_price'] == 0
    assert data['num_products'] == 3


@pytest.mark.django_db
def test_calculate_trial_already_used(user_client):
    """فروشگاه تستی دوباره → 400"""
    client, user = user_client
    user.has_used_trial = True
    user.save()
    resp = client.post('/api/v1/users/subscription/calculate/', {
        'is_trial': True,
    }, format='json')
    assert resp.status_code == 400
    assert 'تست' in resp.json().get('error', '')


# ========== subscription purchase ==========

@pytest.mark.django_db
def test_purchase_requires_terms(user_client):
    """بدون terms_accepted → 400"""
    client, user = user_client
    resp = client.post('/api/v1/users/subscription/purchase/', {
        'num_shops': 1,
        'num_products': 10,
    }, format='json')
    assert resp.status_code == 400


@pytest.mark.django_db
def test_purchase_trial_free(user_client):
    """خرید تستی (رایگان) → فعال می‌شه + has_used_trial"""
    client, user = user_client
    resp = client.post('/api/v1/users/subscription/purchase/', {
        'is_trial': True,
        'terms_accepted': True,
    }, format='json')
    assert resp.status_code == 201
    data = resp.json()
    assert data['subscription']['is_active'] is True
    assert data['subscription']['is_trial'] is True

    user.refresh_from_db()
    assert user.has_used_trial is True


@pytest.mark.django_db
def test_purchase_paid_requires_payment(user_client):
    """خرید پولی (قیمت > ۰) → requires_payment=True"""
    client, user = user_client
    resp = client.post('/api/v1/users/subscription/purchase/', {
        'num_shops': 1,
        'num_products': 10,
        'terms_accepted': True,
    }, format='json')
    assert resp.status_code == 201
    data = resp.json()
    assert data['requires_payment'] is True
    assert data['final_price'] == 650000


# ========== subscription me ==========

@pytest.mark.django_db
def test_subscription_me_no_sub(user_client):
    """بدون اشتراک"""
    client, user = user_client
    resp = client.get('/api/v1/users/subscription/me/')
    assert resp.status_code == 200
    assert resp.json()['has_subscription'] is False


@pytest.mark.django_db
def test_subscription_me_with_sub(user_client):
    """با اشتراک"""
    client, user = user_client
    UserSubscription.objects.create(
        user=user, num_shops=1, num_products=10,
        total_price=650000, final_price=650000,
    )
    resp = client.get('/api/v1/users/subscription/me/')
    assert resp.status_code == 200
    assert resp.json()['has_subscription'] is True
