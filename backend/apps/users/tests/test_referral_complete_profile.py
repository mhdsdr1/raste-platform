"""
تست اعمال کد معرف در complete_profile
"""
import pytest
from datetime import timedelta
from django.utils import timezone
from rest_framework.test import APIClient
from apps.users.models import User, Person, OTPCode, Referral


def _verify_new_user(phone):
    """OTP رو تأیید کن و signup_token بگیر"""
    OTPCode.objects.create(
        phone=phone, code='123456', purpose='login',
        expires_at=timezone.now() + timedelta(minutes=5),
    )
    client = APIClient()
    resp = client.post('/api/v1/users/auth/verify-otp/', {
        'phone': phone, 'code': '123456',
        'purpose': 'login', 'user_type': 'buyer',
    })
    return resp.json().get('signup_token')


@pytest.mark.django_db
def test_complete_profile_with_referral(user_factory):
    """کاربر جدید با کد معرف → referred_by + Referral ساخته می‌شه"""
    # معرف با referral_code فعال
    referrer = user_factory()
    referrer.referral_code = '1199665541'
    referrer.save()

    phone = '09129999911'
    signup_token = _verify_new_user(phone)

    client = APIClient()
    response = client.post(
        '/api/v1/users/auth/complete-profile/',
        {
            'national_id': '0012345679',
            'first_name': 'علی',
            'last_name': 'رضایی',
            'referral_code': '1199665541',
        },
        format='json',
        HTTP_AUTHORIZATION=f'Bearer {signup_token}',
    )
    assert response.status_code == 201, response.json()

    user = User.objects.get(phone=phone)
    assert user.referred_by == referrer
    assert user.has_used_referral is True
    assert Referral.objects.filter(
        referrer=referrer, referred=user,
        referred_national_id='0012345679',
        is_paid=False,
    ).exists()


@pytest.mark.django_db
def test_complete_profile_without_referral(user_factory, owner_factory):
    """کاربر جدید بدون کد معرف → referred_by = owner"""
    owner = owner_factory()
    phone = '09129999912'
    signup_token = _verify_new_user(phone)

    client = APIClient()
    response = client.post(
        '/api/v1/users/auth/complete-profile/',
        {
            'national_id': '0012345679',
            'first_name': 'علی',
            'last_name': 'رضایی',
        },
        format='json',
        HTTP_AUTHORIZATION=f'Bearer {signup_token}',
    )
    assert response.status_code == 201

    user = User.objects.get(phone=phone)
    assert user.referred_by == owner
    assert user.has_used_referral is False
    assert Referral.objects.filter(referrer=owner, referred=user).exists()


@pytest.mark.django_db
def test_complete_profile_invalid_referral(user_factory, owner_factory):
    """کد معرف نامعتبر → به owner وصل می‌شه"""
    owner = owner_factory()
    phone = '09129999913'
    signup_token = _verify_new_user(phone)

    client = APIClient()
    response = client.post(
        '/api/v1/users/auth/complete-profile/',
        {
            'national_id': '0012345679',
            'first_name': 'علی',
            'last_name': 'رضایی',
            'referral_code': '9999999999',  # نامعتبر
        },
        format='json',
        HTTP_AUTHORIZATION=f'Bearer {signup_token}',
    )
    assert response.status_code == 201

    user = User.objects.get(phone=phone)
    assert user.referred_by == owner
    assert user.has_used_referral is False
    assert Referral.objects.filter(referrer=owner, referred=user).exists()
