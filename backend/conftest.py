"""
تنظیمات مشترک pytest برای پروژه raste-platform
"""
import pytest
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    """کلاینت API برای تست endpointها"""
    return APIClient()


@pytest.fixture
def user_factory(db):
    """ساخت User با شماره تلفن یکتا"""
    from apps.users.models import User
    from itertools import count
    counter = count(1)

    def create_user(**kwargs):
        n = next(counter)
        defaults = {
            'phone': f'0912000{n:04d}',
            'username': f'0912000{n:04d}',
        }
        defaults.update(kwargs)
        return User.objects.create_user(**defaults)

    return create_user


@pytest.fixture
def admin_factory(user_factory):
    """ساخت ادمین با دسترسی کامل (شامل can_access_control)"""
    def create_admin(**kwargs):
        defaults = {
            'role': 'admin',
            'admin_permissions': {
                'can_access_control': True,
                'can_hide_product': True,
                'can_delete_product': True,
                'can_restore_product': True,
                'can_hide_shop': True,
                'can_restore_shop': True,
                'can_warn_user': True,
                'can_ban_user': True,
                'can_unban_user': True,
                'can_give_score': True,
                'can_review_reports': True,
                'can_view_logs': True,
                'can_set_admin': False,
            },
        }
        defaults.update(kwargs)
        return user_factory(**defaults)

    return create_admin


@pytest.fixture
def owner_factory(user_factory):
    """ساخت owner (مدیر کل)"""
    def create_owner(**kwargs):
        defaults = {'role': 'owner'}
        defaults.update(kwargs)
        return user_factory(**defaults)

    return create_owner
