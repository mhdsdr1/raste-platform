"""
تست مدل‌های سیستم معرفی
"""
import pytest
from django.db import IntegrityError
from apps.users.models import User, Person, Wallet, Referral


@pytest.fixture
def referrer(user_factory):
    """معرف با پنل خریداری‌شده"""
    user = user_factory()
    user.referral_code = '0012345679'
    user.save()
    return user


@pytest.mark.django_db
def test_referral_code_field(user_factory):
    """فیلد referral_code پیش‌فرض خالی"""
    user = user_factory()
    assert user.referral_code == ''
    assert user.is_featured_referrer is False
    assert user.has_used_referral is False
    assert user.referred_by is None
    assert user.has_used_first_discount is False


@pytest.mark.django_db
def test_wallet_panel_credit(user_factory):
    """فیلد panel_credit روی Wallet"""
    user = user_factory()
    wallet = Wallet.objects.create(user=user)
    assert wallet.panel_credit == 0

    wallet.panel_credit = 500000
    wallet.save()
    wallet.refresh_from_db()
    assert wallet.panel_credit == 500000


@pytest.mark.django_db
def test_referral_creation(referrer, user_factory):
    """ساخت رکورد Referral"""
    referred = user_factory()
    referral = Referral.objects.create(
        referrer=referrer,
        referred=referred,
        referred_national_id='1111111111',
        is_paid=False,
    )
    assert referral.referrer == referrer
    assert referral.referred == referred
    assert referral.is_paid is False
    assert referral.reward_amount == 0


@pytest.mark.django_db
def test_referral_unique_national_id(referrer, user_factory):
    """کد ملی کاربر معرفی‌شده یکتاست"""
    referred1 = user_factory()
    Referral.objects.create(
        referrer=referrer, referred=referred1,
        referred_national_id='1111111111',
    )
    referred2 = user_factory()
    with pytest.raises(IntegrityError):
        Referral.objects.create(
            referrer=referrer, referred=referred2,
            referred_national_id='1111111111',
        )


@pytest.mark.django_db
def test_referral_one_to_one(referrer, user_factory):
    """هر کاربر فقط یک بار می‌تونه معرفی بشه"""
    referred = user_factory()
    Referral.objects.create(
        referrer=referrer, referred=referred,
        referred_national_id='1111111111',
    )
    # تلاش دوم با همون referred → خطا
    with pytest.raises(IntegrityError):
        Referral.objects.create(
            referrer=referrer, referred=referred,
            referred_national_id='2222222222',
        )


@pytest.mark.django_db
def test_referred_by_relation(referrer, user_factory):
    """رابطه referred_by و referrals"""
    referred = user_factory()
    referred.referred_by = referrer
    referred.has_used_referral = True
    referred.save()

    assert referred.referred_by == referrer
    assert referrer.referrals.count() == 1
    assert referred in referrer.referrals.all()


@pytest.mark.django_db
def test_referral_is_paid_update(referrer, user_factory):
    """آپدیت پاداش بعد از خرید"""
    from django.utils import timezone
    referred = user_factory()
    referral = Referral.objects.create(
        referrer=referrer, referred=referred,
        referred_national_id='1111111111',
    )
    referral.is_paid = True
    referral.paid_at = timezone.now()
    referral.reward_amount = 100000
    referral.reward_month = '1403-08'
    referral.save()

    referral.refresh_from_db()
    assert referral.is_paid is True
    assert referral.reward_amount == 100000
    assert referral.reward_month == '1403-08'
