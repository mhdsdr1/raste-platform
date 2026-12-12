"""
تست APIهای users
"""
import pytest
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APIClient


@pytest.fixture
def auth_client(user_factory):
    """کلاینت احراز هویت‌شده"""
    user = user_factory()
    client = APIClient()
    client.force_authenticate(user=user)
    return client, user


@pytest.mark.django_db
def test_me_requires_auth():
    """دسترسی بدون احراز هویت رد می‌شه"""
    client = APIClient()
    response = client.get('/api/v1/users/me/')
    assert response.status_code in (401, 403)


@pytest.mark.django_db
def test_me_returns_user_data(auth_client):
    """endpoint me داده‌های کاربر رو برمی‌گردونه"""
    client, user = auth_client
    response = client.get('/api/v1/users/me/')
    assert response.status_code == 200
    data = response.json()
    assert data['phone'] == user.phone
    assert 'role' in data
    assert 'admin_permissions' in data
    assert 'can_access_control' in data


@pytest.mark.django_db
def test_verify_otp_banned_user(user_factory):
    """کاربر بن‌شده نمی‌تونه وارد بشه"""
    from apps.users.models import OTPCode

    user = user_factory()
    user.banned_until = timezone.now() + timedelta(days=7)
    user.ban_reason = 'تست بن'
    user.save()

    OTPCode.objects.create(
        phone=user.phone,
        code='123456',
        purpose='login',
        expires_at=timezone.now() + timedelta(minutes=5),
    )

    client = APIClient()
    response = client.post('/api/v1/users/auth/verify-otp/', {
        'phone': user.phone,
        'code': '123456',
        'purpose': 'login',
        'user_type': 'buyer',
    })
    assert response.status_code == 403
    data = response.json()
    assert 'مسدود' in data.get('error', '') or 'بن' in data.get('error', '')


@pytest.mark.django_db
def test_verify_otp_normal_user(user_factory):
    """کاربر عادی می‌تونه وارد بشه"""
    from apps.users.models import OTPCode

    user = user_factory()
    OTPCode.objects.create(
        phone=user.phone,
        code='654321',
        purpose='login',
        expires_at=timezone.now() + timedelta(minutes=5),
    )

    client = APIClient()
    response = client.post('/api/v1/users/auth/verify-otp/', {
        'phone': user.phone,
        'code': '654321',
        'purpose': 'login',
        'user_type': 'buyer',
    })
    assert response.status_code == 200
    data = response.json()
    assert 'access_token' in data
    # refresh_token الان توی httpOnly cookie هست، نه body
    assert 'refresh_token' not in data
    assert 'refresh_token' in response.cookies


@pytest.mark.django_db
def test_set_admin_permissions_requires_owner(user_factory, admin_factory):
    """فقط owner می‌تونه دسترسی ادمین تنظیم کنه"""
    admin = admin_factory()
    target = user_factory()

    client = APIClient()
    client.force_authenticate(user=admin)
    response = client.post(
        f'/api/v1/users/users/{target.id}/set-admin-permissions/',
        {'can_hide_product': True},
        format='json',
    )
    # ادمین (نه owner) نباید بتونه → 403
    assert response.status_code == 403
