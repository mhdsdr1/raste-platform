"""
تست refresh token و logout (httpOnly cookie)
"""
import pytest
from datetime import timedelta
from django.utils import timezone
from rest_framework.test import APIClient
from apps.users.models import OTPCode, User


def _login_user(user):
    """کمکی: لاگین و برگرداندن client با cookie"""
    OTPCode.objects.create(
        phone=user.phone, code='111111', purpose='login',
        expires_at=timezone.now() + timedelta(minutes=5),
    )
    client = APIClient()
    response = client.post('/api/v1/users/auth/verify-otp/', {
        'phone': user.phone, 'code': '111111',
        'purpose': 'login', 'user_type': 'buyer',
    })
    return client, response


@pytest.mark.django_db
def test_login_sets_refresh_cookie(user_factory):
    """verify-otp باید refresh_token رو توی httpOnly cookie ست کنه"""
    user = user_factory()
    client, response = _login_user(user)

    assert response.status_code == 200
    assert 'refresh_token' in response.cookies
    cookie = response.cookies['refresh_token']
    assert cookie['httponly'] is True
    assert cookie['samesite'] == 'Lax'
    # max_age = 3 روز
    assert cookie['max-age'] == 3 * 24 * 60 * 60


@pytest.mark.django_db
def test_refresh_requires_cookie():
    """بدون cookie → 401"""
    client = APIClient()
    response = client.post('/api/v1/users/auth/refresh/')
    assert response.status_code == 401


@pytest.mark.django_db
def test_refresh_returns_new_access(user_factory):
    """refresh با cookie → access جدید"""
    user = user_factory()
    client, login_resp = _login_user(user)
    client.cookies['refresh_token'] = login_resp.cookies['refresh_token'].value

    response = client.post('/api/v1/users/auth/refresh/')
    assert response.status_code == 200
    assert 'access_token' in response.json()
    # cookie جدید هم ست شده (rotation)
    assert 'refresh_token' in response.cookies


@pytest.mark.django_db
def test_refresh_banned_user(user_factory):
    """کاربر بن‌شده → refresh رد می‌شه"""
    user = user_factory()
    client, login_resp = _login_user(user)
    client.cookies['refresh_token'] = login_resp.cookies['refresh_token'].value

    # بن کن
    user.banned_until = timezone.now() + timedelta(days=7)
    user.save()

    response = client.post('/api/v1/users/auth/refresh/')
    assert response.status_code == 403


@pytest.mark.django_db
def test_logout_clears_cookie(user_factory):
    """logout → cookie پاک می‌شه"""
    user = user_factory()
    client, login_resp = _login_user(user)
    client.cookies['refresh_token'] = login_resp.cookies['refresh_token'].value

    response = client.post('/api/v1/users/auth/logout/')
    assert response.status_code == 200
    # cookie پاک شده (max-age=0 یا expires گذشته)
    cookie = response.cookies.get('refresh_token')
    assert cookie is not None
    assert cookie['max-age'] == 0 or 'expires' in cookie


@pytest.mark.django_db
def test_logout_blacklists_token(user_factory):
    """logout توکن رو blacklist می‌کنه → refresh بعدی 401"""
    from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
    user = user_factory()
    client, login_resp = _login_user(user)
    raw = login_resp.cookies['refresh_token'].value
    client.cookies['refresh_token'] = raw

    client.post('/api/v1/users/auth/logout/')

    # حالا refresh باید 401 بده
    client2 = APIClient()
    client2.cookies['refresh_token'] = raw
    response = client2.post('/api/v1/users/auth/refresh/')
    assert response.status_code == 401
