"""
تست وضعیت ویژه (Cron + بعد از لاگین)
"""
import pytest
from datetime import timedelta
from django.utils import timezone
from apps.users.models import User, Referral
import jdatetime


def _last_month_str():
    today = timezone.now().date()
    j = jdatetime.date.fromgregorian(date=today)
    y, m = j.year, j.month
    if m == 1:
        y -= 1
        m = 12
    else:
        m -= 1
    return f'{y:04d}-{m:02d}'


@pytest.fixture
def referrer(user_factory):
    u = user_factory()
    u.referral_code = '1199665541'
    u.save()
    return u


@pytest.mark.django_db
def test_featured_after_5_referrals(referrer, user_factory):
    """۵ نفر در ماه قبل → ویژه می‌شه"""
    from django.core.management import call_command
    last_month = _last_month_str()
    for i in range(5):
        referred = user_factory()
        Referral.objects.create(
            referrer=referrer, referred=referred,
            referred_national_id=f'00000000{i:02d}',
            reward_month=last_month,
        )
    call_command('update_featured_status')
    referrer.refresh_from_db()
    assert referrer.is_featured_referrer is True


@pytest.mark.django_db
def test_not_featured_with_4_referrals(referrer, user_factory):
    """۴ نفر → ویژه نمی‌شه"""
    from django.core.management import call_command
    last_month = _last_month_str()
    for i in range(4):
        referred = user_factory()
        Referral.objects.create(
            referrer=referrer, referred=referred,
            referred_national_id=f'00000001{i:02d}',
            reward_month=last_month,
        )
    call_command('update_featured_status')
    referrer.refresh_from_db()
    assert referrer.is_featured_referrer is False


@pytest.mark.django_db
def test_featured_stays_with_1_referral(referrer, user_factory):
    """ویژه + ۱ نفر → ویژه می‌مونه"""
    from django.core.management import call_command
    referrer.is_featured_referrer = True
    referrer.save()
    last_month = _last_month_str()
    referred = user_factory()
    Referral.objects.create(
        referrer=referrer, referred=referred,
        referred_national_id='0000000299',
        reward_month=last_month,
    )
    call_command('update_featured_status')
    referrer.refresh_from_db()
    assert referrer.is_featured_referrer is True


@pytest.mark.django_db
def test_featured_lost_with_0_referrals(referrer):
    """ویژه + ۰ نفر → عادی می‌شه"""
    from django.core.management import call_command
    referrer.is_featured_referrer = True
    referrer.save()
    call_command('update_featured_status')
    referrer.refresh_from_db()
    assert referrer.is_featured_referrer is False


@pytest.mark.django_db
def test_helper_after_login(referrer, user_factory):
    """helper بعد از لاگین: ۵ نفر → ویژه"""
    from apps.users.views import _update_user_featured_status
    last_month = _last_month_str()
    for i in range(5):
        referred = user_factory()
        Referral.objects.create(
            referrer=referrer, referred=referred,
            referred_national_id=f'00000003{i:02d}',
            reward_month=last_month,
        )
    _update_user_featured_status(referrer)
    referrer.refresh_from_db()
    assert referrer.is_featured_referrer is True
