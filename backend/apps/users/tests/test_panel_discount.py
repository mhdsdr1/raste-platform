"""
تست calculate_panel_discount
"""
import pytest
from datetime import timedelta
from django.utils import timezone
from apps.users.models import User, Wallet
from apps.users.views import calculate_panel_discount


@pytest.mark.django_db
def test_first_purchase_discount(user_factory):
    """کاربر با کد معرف → ۱۰٪ اولین خرید"""
    user = user_factory()
    referrer = user_factory()
    user.referred_by = referrer
    user.has_used_first_discount = False
    user.save()

    result = calculate_panel_discount(user, panel_price=1000000)
    assert result['type'] == 'first_purchase'
    assert result['percent'] == 10
    assert result['amount'] == 100000
    assert result['final_price'] == 900000


@pytest.mark.django_db
def test_first_purchase_already_used(user_factory):
    """بعد از استفاده ۱۰٪ → دیگه نیست"""
    user = user_factory()
    referrer = user_factory()
    user.referred_by = referrer
    user.has_used_first_discount = True  # استفاده کرده
    user.save()
    Wallet.objects.create(user=user, panel_credit=200000)

    result = calculate_panel_discount(user, panel_price=1000000)
    assert result['type'] == 'credit'
    assert result['amount'] == 200000
    assert result['final_price'] == 800000


@pytest.mark.django_db
def test_credit_discount_regular(user_factory):
    """کاربر عادی با اعتبار → تا سقف ۳۰۰k"""
    user = user_factory()
    Wallet.objects.create(user=user, panel_credit=500000)

    result = calculate_panel_discount(user, panel_price=1000000)
    assert result['type'] == 'credit'
    assert result['amount'] == 300000  # سقف عادی
    assert result['final_price'] == 700000


@pytest.mark.django_db
def test_credit_discount_featured_first_month(user_factory):
    """کاربر ویژه (اولین ماه) → تا سقف ۵۰۰k"""
    user = user_factory()
    user.is_featured_referrer = True
    user.featured_until = timezone.now() + timedelta(days=10)
    user.save()
    Wallet.objects.create(user=user, panel_credit=700000)

    result = calculate_panel_discount(user, panel_price=1000000)
    assert result['type'] == 'credit'
    assert result['amount'] == 500000
    assert result['final_price'] == 500000


@pytest.mark.django_db
def test_credit_discount_featured_later(user_factory):
    """کاربر ویژه (ماه‌های بعد) → سقف ۳۰۰k"""
    user = user_factory()
    user.is_featured_referrer = True
    user.featured_until = timezone.now() - timedelta(days=5)  # گذشته
    user.save()
    Wallet.objects.create(user=user, panel_credit=500000)

    result = calculate_panel_discount(user, panel_price=1000000)
    assert result['type'] == 'credit'
    assert result['amount'] == 300000
    assert result['final_price'] == 700000


@pytest.mark.django_db
def test_no_discount(user_factory):
    """بدون کد معرف و بدون اعتبار → بدون تخفیف"""
    user = user_factory()
    result = calculate_panel_discount(user, panel_price=1000000)
    assert result['type'] == 'none'
    assert result['amount'] == 0
    assert result['final_price'] == 1000000


@pytest.mark.django_db
def test_credit_less_than_price(user_factory):
    """اعتبار کمتر از قیمت پنل → فقط به اندازه اعتبار تخفیف"""
    user = user_factory()
    Wallet.objects.create(user=user, panel_credit=150000)

    result = calculate_panel_discount(user, panel_price=1000000)
    assert result['type'] == 'credit'
    assert result['amount'] == 150000
    assert result['final_price'] == 850000
