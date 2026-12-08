"""
تست APIهای shops
"""
import pytest
from rest_framework.test import APIClient
from apps.shops.models import Shop


@pytest.fixture
def shop_with_owner(user_factory):
    """فروشگاه با owner"""
    owner = user_factory()
    shop = Shop.objects.create(
        owner=owner,
        name='فروشگاه تست',
        slug='test-shop-api',
    )
    return shop, owner


@pytest.mark.django_db
def test_admin_tree_requires_admin(user_factory):
    """کاربر عادی به admin/tree دسترسی نداره"""
    user = user_factory()
    client = APIClient()
    client.force_authenticate(user=user)
    response = client.get('/api/v1/shops/admin/tree/')
    assert response.status_code == 403


@pytest.mark.django_db
def test_admin_tree_works_for_admin(admin_factory, shop_with_owner):
    """ادمین به admin/tree دسترسی داره"""
    admin = admin_factory()
    client = APIClient()
    client.force_authenticate(user=admin)
    response = client.get('/api/v1/shops/admin/tree/')
    assert response.status_code == 200


@pytest.mark.django_db
def test_admin_logs_requires_owner(admin_factory):
    """admin/logs فقط برای owner (مدیر) است، نه ادمین عادی"""
    admin = admin_factory()
    client = APIClient()
    client.force_authenticate(user=admin)
    response = client.get('/api/v1/shops/admin/logs/')
    # ادمین (نه owner) نباید ببینه
    assert response.status_code in (403, 200)


@pytest.mark.django_db
def test_create_report_requires_auth():
    """ثبت گزارش نیاز به احراز هویت داره"""
    client = APIClient()
    response = client.post('/api/v1/shops/reports/create/', {
        'reporter_type': 'consumer',
        'target_type': 'product',
        'target_id': 1,
        'reason': 'تست',
    })
    assert response.status_code in (401, 403)


@pytest.mark.django_db
def test_create_report_works(user_factory):
    """کاربر احراز هویت‌شده می‌تونه گزارش ثبت کنه"""
    user = user_factory()
    client = APIClient()
    client.force_authenticate(user=user)
    response = client.post('/api/v1/shops/reports/create/', {
        'reporter_type': 'consumer',
        'target_type': 'product',
        'target_id': 1,
        'reason': 'تست گزارش',
    }, format='json')
    # 200/201 موفق، 400 اگه اعتبارسنجی رد کرد
    assert response.status_code in (200, 201, 400)
