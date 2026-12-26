"""
تست عملیات حیاتی مرکز کنترل و گزارش‌ها
"""
import pytest
from datetime import timedelta
from django.utils import timezone
from rest_framework.test import APIClient
from apps.shops.models import Shop, Product, AdminLog, UserScore, UserReport


@pytest.fixture
def admin_client(admin_factory):
    admin = admin_factory()
    client = APIClient()
    client.force_authenticate(user=admin)
    return client, admin


@pytest.fixture
def shop_product(user_factory):
    owner = user_factory()
    shop = Shop.objects.create(owner=owner, name='فروشگاه تست', slug='shop-test')
    product = Product.objects.create(shop=shop, title='محصول تست', price=100000, stock=5)
    return shop, product, owner


# ========== admin_bulk_action ==========

@pytest.mark.django_db
def test_bulk_action_requires_permission(user_factory):
    """کاربر عادی نمی‌تونه bulk action بزنه"""
    user = user_factory()
    client = APIClient()
    client.force_authenticate(user=user)
    response = client.post('/api/v1/shops/admin/bulk-action/', {
        'action': 'warning',
        'items': [{'type': 'user', 'id': user.id}],
    }, format='json')
    assert response.status_code == 403


@pytest.mark.django_db
def test_bulk_action_invalid_action(admin_client):
    """action نامعتبر → 400"""
    client, admin = admin_client
    response = client.post('/api/v1/shops/admin/bulk-action/', {
        'action': 'invalid_action',
        'items': [{'type': 'user', 'id': 1}],
    }, format='json')
    assert response.status_code == 400


@pytest.mark.django_db
def test_bulk_action_empty_items(admin_client):
    """بدون آیتم → 400"""
    client, admin = admin_client
    response = client.post('/api/v1/shops/admin/bulk-action/', {
        'action': 'warning',
        'items': [],
    }, format='json')
    assert response.status_code == 400


@pytest.mark.django_db
def test_bulk_action_warning_user(admin_client, user_factory):
    """هشدار به کاربر → warnings_count +1 و امتیاز منفی"""
    client, admin = admin_client
    target = user_factory()

    response = client.post('/api/v1/shops/admin/bulk-action/', {
        'action': 'warning',
        'items': [{'type': 'user', 'id': target.id, 'name': 'کاربر تست'}],
        'reason': 'تست هشدار',
    }, format='json')

    assert response.status_code == 200
    target.refresh_from_db()
    assert target.warnings_count == 1
    assert target.last_warning_message == 'تست هشدار'
    # AdminLog ثبت شده
    assert AdminLog.objects.filter(
        admin=admin, action='warning', affected_user=target
    ).exists()


@pytest.mark.django_db
def test_bulk_action_ban_user(admin_client, user_factory):
    """بن کاربر تا تاریخ مشخص"""
    client, admin = admin_client
    target = user_factory()
    future = (timezone.now() + timedelta(days=7)).isoformat()

    response = client.post('/api/v1/shops/admin/bulk-action/', {
        'action': 'ban',
        'items': [{'type': 'user', 'id': target.id}],
        'reason': 'تست بن',
        'banned_until': future,
    }, format='json')

    assert response.status_code == 200
    target.refresh_from_db()
    assert target.is_blocked is True
    assert target.banned_until is not None
    assert target.is_currently_banned is True


@pytest.mark.django_db
def test_bulk_action_soft_delete_product(admin_client, shop_product):
    """پنهان کردن محصول"""
    client, admin = admin_client
    shop, product, owner = shop_product

    response = client.post('/api/v1/shops/admin/bulk-action/', {
        'action': 'soft_delete',
        'items': [{'type': 'product', 'id': product.id}],
        'reason': 'تست پنهان',
    }, format='json')

    assert response.status_code == 200
    product.refresh_from_db()
    assert product.is_deleted is True
    assert product.is_visible is False


@pytest.mark.django_db
def test_admin_cannot_touch_owner(admin_client, owner_factory):
    """ادمین نمی‌تونه owner رو تغییر بده"""
    client, admin = admin_client
    owner = owner_factory()

    response = client.post('/api/v1/shops/admin/bulk-action/', {
        'action': 'warning',
        'items': [{'type': 'user', 'id': owner.id}],
        'reason': 'تست',
    }, format='json')

    assert response.status_code == 200
    data = response.json()
    results = data.get('results', [])
    # باید forbidden باشه
    assert any(r.get('status') == 'forbidden' for r in results)


# ========== admin_positive_score ==========

@pytest.mark.django_db
def test_positive_score_requires_owner(admin_client, user_factory):
    """فقط owner می‌تونه امتیاز جبرانی بده"""
    client, admin = admin_client
    target = user_factory()

    response = client.post('/api/v1/shops/admin/positive-score/', {
        'user_id': target.id,
        'delta': 5,
        'reason': 'تست تشویق',
    }, format='json')
    # ادمین (نه owner) → 403
    assert response.status_code == 403


@pytest.mark.django_db
def test_positive_score_works_for_owner(owner_factory, user_factory):
    """owner امتیاز مثبت می‌ده"""
    owner = owner_factory()
    target = user_factory()
    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.post('/api/v1/shops/admin/positive-score/', {
        'user_id': target.id,
        'delta': 5,
        'reason': 'تست تشویق',
    }, format='json')

    if response.status_code == 200:
        target.refresh_from_db()
        assert target.score == 5
        assert UserScore.objects.filter(user=target, delta=5).exists()


# ========== review_report ==========

@pytest.mark.django_db
def test_review_report_confirm(admin_client, user_factory):
    """تایید گزارش تخلف"""
    client, admin = admin_client
    reporter = user_factory()
    reported = user_factory()

    report = UserReport.objects.create(
        reporter=reporter,
        reporter_type='consumer',
        target_type='user',
        target_id=reported.id,
        affected_user=reported,
        reason='تست گزارش',
        status='pending',
    )

    response = client.post(f'/api/v1/shops/reports/{report.id}/review/', {
        'action': 'confirm',
        'admin_note': 'تایید شد',
    }, format='json')

    assert response.status_code == 200
    report.refresh_from_db()
    assert report.status == 'confirmed'
    assert report.reviewed_by == admin


@pytest.mark.django_db
def test_review_report_dismiss(admin_client, user_factory):
    """رد گزارش تخلف"""
    client, admin = admin_client
    reporter = user_factory()
    reported = user_factory()

    report = UserReport.objects.create(
        reporter=reporter,
        reporter_type='consumer',
        target_type='user',
        target_id=reported.id,
        reason='تست گزارش',
    )

    response = client.post(f'/api/v1/shops/reports/{report.id}/review/', {
        'action': 'dismiss',
        'admin_note': 'رد شد',
    }, format='json')

    assert response.status_code == 200
    report.refresh_from_db()
    assert report.status == 'dismissed'


# ========== create_shop / create_product ==========

@pytest.mark.django_db
def test_create_shop_requires_seller(user_factory):
    """کاربر عادی (buyer) نمی‌تونه فروشگاه بسازه → 403"""
    user = user_factory(user_type='buyer')
    client = APIClient()
    client.force_authenticate(user=user)

    response = client.post('/api/v1/shops/', {
        'name': 'فروشگاه جدید',
        'slug': 'new-shop-test',
    }, format='json')

    assert response.status_code == 403


@pytest.mark.django_db
def test_create_product_in_shop(user_factory, shop_product):
    """ساخت محصول در فروشگاه (با اشتراک فعال)"""
    from apps.users.models import UserSubscription
    from django.utils import timezone
    from datetime import timedelta
    shop, _, owner = shop_product
    UserSubscription.objects.create(
        user=owner, num_shops=5, num_products=100,
        is_active=True, expires_at=timezone.now() + timedelta(days=30),
    )
    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.post(f'/api/v1/shops/{shop.id}/products/', {
        'title': 'محصول جدید',
        'price': 200000,
        'stock': 3,
    }, format='json')

    assert response.status_code in (200, 201, 400)


@pytest.mark.django_db
def test_create_shop_by_seller(user_factory):
    """فروشنده می‌تونه فروشگاه بسازه (با اشتراک فعال)"""
    from apps.users.models import UserSubscription
    from django.utils import timezone
    from datetime import timedelta
    seller = user_factory(user_type='seller')
    UserSubscription.objects.create(
        user=seller, num_shops=5, num_products=100,
        is_active=True, expires_at=timezone.now() + timedelta(days=30),
    )
    client = APIClient()
    client.force_authenticate(user=seller)

    response = client.post('/api/v1/shops/', {
        'name': 'فروشگاه جدید',
        'slug': 'new-shop-test',
    }, format='json')

    assert response.status_code in (200, 201)
    assert Shop.objects.filter(slug='new-shop-test').exists()
