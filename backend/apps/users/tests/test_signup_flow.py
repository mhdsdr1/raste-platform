"""
تست جریان ثبت‌نام خودکار (verify_otp + complete-profile)
"""
import pytest
from datetime import timedelta
from django.utils import timezone
from rest_framework.test import APIClient
from apps.users.models import User, Person, OTPCode


def _request_otp(phone='09129999999'):
    client = APIClient()
    return client.post('/api/v1/users/auth/request-otp/', {
        'phone': phone, 'purpose': 'login',
    })


def _verify_otp(phone, code='123456'):
    OTPCode.objects.create(
        phone=phone, code=code, purpose='login',
        expires_at=timezone.now() + timedelta(minutes=5),
    )
    client = APIClient()
    return client.post('/api/v1/users/auth/verify-otp/', {
        'phone': phone, 'code': code,
        'purpose': 'login', 'user_type': 'buyer',
    })


@pytest.mark.django_db
def test_new_user_gets_signup_token():
    """کاربر جدید → is_new_user=True + signup_token (User ساخته نمی‌شه)"""
    phone = '09129999999'
    response = _verify_otp(phone)

    assert response.status_code == 200
    data = response.json()
    assert data['is_new_user'] is True
    assert 'signup_token' in data
    # User ساخته نشده
    assert User.objects.filter(phone=phone).count() == 0


@pytest.mark.django_db
def test_existing_user_gets_login(user_factory):
    """کاربر موجود → is_new_user نیست + access_token"""
    user = user_factory(phone='09129999998')
    response = _verify_otp(user.phone)

    assert response.status_code == 200
    data = response.json()
    assert data.get('is_new_user') is not True
    assert 'access_token' in data
    assert 'refresh_token' in response.cookies


@pytest.mark.django_db
def test_complete_profile_creates_person_and_user():
    """complete-profile: Person + User ساخته می‌شه"""
    phone = '09129999997'
    # مرحله ۱: verify
    verify_resp = _verify_otp(phone)
    signup_token = verify_resp.json()['signup_token']

    # مرحله ۲: complete-profile
    client = APIClient()
    response = client.post(
        '/api/v1/users/auth/complete-profile/',
        {
            'national_id': '0012345679',  # کد ملی معتبر
            'first_name': 'علی',
            'last_name': 'رضایی',
        },
        format='json',
        HTTP_AUTHORIZATION=f'Bearer {signup_token}',
    )

    assert response.status_code == 201, response.json()
    data = response.json()
    assert 'علی' in data['message']
    assert 'access_token' in data
    assert 'refresh_token' in response.cookies

    # Person + User ساخته شدن
    assert Person.objects.filter(national_id='0012345679').exists()
    user = User.objects.get(phone=phone)
    assert user.person is not None
    assert user.person.first_name == 'علی'
    assert user.is_buyer is True
    assert user.roles == ['buyer']


@pytest.mark.django_db
def test_complete_profile_without_token():
    """بدون signup_token → 401"""
    client = APIClient()
    response = client.post('/api/v1/users/auth/complete-profile/', {
        'national_id': '0012345679',
        'first_name': 'علی',
        'last_name': 'رضایی',
    }, format='json')
    assert response.status_code == 401


@pytest.mark.django_db
def test_complete_profile_invalid_national_id():
    """کد ملی نامعتبر → 400"""
    phone = '09129999996'
    verify_resp = _verify_otp(phone)
    signup_token = verify_resp.json()['signup_token']

    client = APIClient()
    response = client.post(
        '/api/v1/users/auth/complete-profile/',
        {'national_id': '1234567890', 'first_name': 'علی', 'last_name': 'رضایی'},
        format='json',
        HTTP_AUTHORIZATION=f'Bearer {signup_token}',
    )
    # 1234567890 چک‌سام نامعتبره
    assert response.status_code == 400


@pytest.mark.django_db
def test_complete_profile_duplicate_national_id(user_factory):
    """کد ملی تکراری → 409"""
    person = Person.objects.create(
        national_id='0012345679', first_name='مریم', last_name='احمدی', phone='09121111111'
    )
    phone = '09129999995'
    verify_resp = _verify_otp(phone)
    signup_token = verify_resp.json()['signup_token']

    client = APIClient()
    response = client.post(
        '/api/v1/users/auth/complete-profile/',
        {'national_id': '0012345679', 'first_name': 'علی', 'last_name': 'رضایی'},
        format='json',
        HTTP_AUTHORIZATION=f'Bearer {signup_token}',
    )
    assert response.status_code == 409


@pytest.mark.django_db
def test_complete_profile_duplicate_phone(user_factory):
    """شماره تکراری → 409 (دو بار submit)"""
    phone = '09129999994'
    verify_resp = _verify_otp(phone)
    signup_token = verify_resp.json()['signup_token']

    client = APIClient()
    body = {'national_id': '0012345679', 'first_name': 'علی', 'last_name': 'رضایی'}
    r1 = client.post('/api/v1/users/auth/complete-profile/', body,
                     format='json', HTTP_AUTHORIZATION=f'Bearer {signup_token}')
    assert r1.status_code == 201

    # بار دوم با همون توکن
    r2 = client.post('/api/v1/users/auth/complete-profile/', body,
                     format='json', HTTP_AUTHORIZATION=f'Bearer {signup_token}')
    assert r2.status_code == 409
