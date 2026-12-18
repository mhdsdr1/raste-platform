"""
تست panel_credit_info و featured_until
"""
import pytest
from datetime import timedelta
from django.utils import timezone
from rest_framework.test import APIClient
from apps.users.models import User, Wallet


@pytest.mark.django_db
def test_panel_credit_info_regular(user_factory):
    """کاربر عادی: سقف ۳۰۰,۰۰۰"""
    user = user_factory()
    wallet = Wallet.objects.create(user=user, panel_credit=200000)
    client = APIClient()
    client.force_authenticate(user=user)
    resp = client.get('/api/v1/users/panel-credit/')
    assert resp.status_code == 200
    data = resp.json()
    assert data['panel_credit'] == 200000
    assert data['monthly_cap'] == 300000
    assert data['available_this_month'] == 200000  # min(200k, 300k)
    assert data['surplus'] == 0


@pytest.mark.django_db
def test_panel_credit_surplus(user_factory):
    """مازاد: ۶۰۰,۰۰۰ با سقف ۳۰۰,۰۰۰ → مازاد ۳۰۰,۰۰۰"""
    user = user_factory()
    Wallet.objects.create(user=user, panel_credit=600000)
    client = APIClient()
    client.force_authenticate(user=user)
    resp = client.get('/api/v1/users/panel-credit/')
    data = resp.json()
    assert data['panel_credit'] == 600000
    assert data['available_this_month'] == 300000
    assert data['surplus'] == 300000


@pytest.mark.django_db
def test_panel_credit_featured_first_month(user_factory):
    """کاربر ویژه (اولین ماه): سقف ۵۰۰,۰۰۰"""
    user = user_factory()
    user.is_featured_referrer = True
    user.featured_until = timezone.now() + timedelta(days=10)
    user.save()
    Wallet.objects.create(user=user, panel_credit=600000)
    client = APIClient()
    client.force_authenticate(user=user)
    resp = client.get('/api/v1/users/panel-credit/')
    data = resp.json()
    assert data['is_featured'] is True
    assert data['monthly_cap'] == 500000
    assert data['available_this_month'] == 500000
    assert data['surplus'] == 100000


@pytest.mark.django_db
def test_panel_credit_featured_later_month(user_factory):
    """کاربر ویژه (ماه‌های بعد): سقف ۳۰۰,۰۰۰"""
    user = user_factory()
    user.is_featured_referrer = True
    user.featured_until = timezone.now() - timedelta(days=5)  # گذشته
    user.save()
    Wallet.objects.create(user=user, panel_credit=600000)
    client = APIClient()
    client.force_authenticate(user=user)
    resp = client.get('/api/v1/users/panel-credit/')
    data = resp.json()
    assert data['monthly_cap'] == 300000
    assert data['available_this_month'] == 300000
    assert data['surplus'] == 300000
