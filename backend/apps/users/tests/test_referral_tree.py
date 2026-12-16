"""
تست چارت درختی معرفی (فقط owner)
"""
import pytest
from rest_framework.test import APIClient
from apps.users.models import User, Referral


@pytest.mark.django_db
def test_referral_tree_requires_owner(user_factory, admin_factory):
    """کاربر عادی و ادمین → 403"""
    user = user_factory()
    admin = admin_factory()

    for u in [user, admin]:
        client = APIClient()
        client.force_authenticate(user=u)
        response = client.get('/api/v1/users/referral-tree/')
        assert response.status_code == 403


@pytest.mark.django_db
def test_referral_tree_works_for_owner(owner_factory, user_factory):
    """owner چارت رو می‌بینه"""
    owner = owner_factory()
    referrer = user_factory()
    referrer.referral_code = '1199665541'
    referrer.save()

    referred = user_factory()
    Referral.objects.create(
        referrer=referrer, referred=referred,
        referred_national_id='0012345679',
        is_paid=False,
    )

    client = APIClient()
    client.force_authenticate(user=owner)
    response = client.get('/api/v1/users/referral-tree/')

    assert response.status_code == 200
    data = response.json()
    assert 'roots' in data
    # referrer باید توی ریشه‌ها باشه
    roots = data['roots']
    assert any(r['referral_code'] == '1199665541' for r in roots)
    # زیرمجموعه‌ها
    referrer_node = next(r for r in roots if r['referral_code'] == '1199665541')
    assert referrer_node['total_referrals'] == 1
    assert len(referrer_node['children']) == 1


@pytest.mark.django_db
def test_referral_tree_empty(owner_factory):
    """چارت خالی"""
    owner = owner_factory()
    client = APIClient()
    client.force_authenticate(user=owner)
    response = client.get('/api/v1/users/referral-tree/')
    assert response.status_code == 200
    data = response.json()
    assert data['roots'] == []
