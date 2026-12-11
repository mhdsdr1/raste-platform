"""
تست roles چندمقداری
"""
import pytest
from apps.users.models import User


@pytest.mark.django_db
def test_default_roles_buyer(user_factory):
    """کاربر جدید پیش‌فرض buyer"""
    user = user_factory()
    user.roles = ['buyer']
    user.save()
    assert user.is_buyer is True
    assert user.is_seller is False
    assert user.is_courier is False
    assert user.is_service_provider is False


@pytest.mark.django_db
def test_seller_is_also_buyer(user_factory):
    """فروشنده هم خریداره"""
    user = user_factory(user_type='seller')
    user.roles = ['buyer', 'seller']
    user.save()
    assert user.is_buyer is True
    assert user.is_seller is True


@pytest.mark.django_db
def test_courier_roles(user_factory):
    """پیک + خریدار"""
    user = user_factory(user_type='courier')
    user.roles = ['buyer', 'courier']
    user.save()
    assert user.is_buyer is True
    assert user.is_courier is True
    assert user.is_seller is False


@pytest.mark.django_db
def test_service_provider_roles(user_factory):
    """سرویس‌دهنده + خریدار"""
    user = user_factory(user_type='service_provider')
    user.roles = ['buyer', 'service_provider']
    user.save()
    assert user.is_buyer is True
    assert user.is_service_provider is True


@pytest.mark.django_db
def test_multiple_roles(user_factory):
    """همه نقش‌ها با هم"""
    user = user_factory()
    user.roles = ['buyer', 'seller', 'courier', 'service_provider']
    user.save()
    assert user.is_buyer is True
    assert user.is_seller is True
    assert user.is_courier is True
    assert user.is_service_provider is True


@pytest.mark.django_db
def test_backward_compat_user_type(user_factory):
    """سازگاری با user_type قدیمی (بدون roles)"""
    user = user_factory(user_type='seller')
    user.roles = []  # roles خالی
    user.save()
    # propertyها از user_type هم می‌خونن
    assert user.is_seller is True
