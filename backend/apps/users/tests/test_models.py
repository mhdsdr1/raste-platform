"""
تست مدل User
"""
import pytest
from apps.users.models import User


@pytest.mark.django_db
def test_user_creation(user_factory):
    """ایجاد کاربر با شماره تلفن"""
    user = user_factory()
    assert user.phone.startswith('0912')
    assert user.role == 'user'
    assert user.score == 0
    assert user.is_currently_banned is False


@pytest.mark.django_db
def test_admin_permissions(admin_factory):
    """ادمین با دسترسی کامل"""
    admin = admin_factory()
    assert admin.role == 'admin'
    assert admin.can_hide_product is True
    assert admin.can_delete_product is True


@pytest.mark.django_db
def test_user_default_permissions(user_factory):
    """کاربر عادی هیچ دسترسی ادمینی نداره"""
    user = user_factory()
    assert user.can_hide_product is False
    assert user.can_ban_user is False
