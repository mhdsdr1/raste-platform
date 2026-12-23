"""
تست مدل‌های PlanConfig و UserSubscription
"""
import pytest
from datetime import timedelta
from django.utils import timezone
from apps.users.models import User, PlanConfig, UserSubscription


@pytest.mark.django_db
def test_plan_config_singleton():
    """PlanConfig تک‌رکورد با مقادیر پیش‌فرض"""
    config = PlanConfig.get_config()
    assert config.pk == 1
    assert config.trial_shop_days == 1  # ۲۴ ساعت
    assert config.trial_shop_products == 3
    assert config.max_shops == 5
    assert config.price_per_shop == 500000
    assert config.min_products == 10
    assert config.max_products == 100
    assert config.product_step == 10
    assert config.price_per_10_products == 150000
    assert len(config.financial_features) == 3


@pytest.mark.django_db
def test_plan_config_get_same():
    """get_config همیشه همون رکورد رو برمی‌گردونه"""
    c1 = PlanConfig.get_config()
    c2 = PlanConfig.get_config()
    assert c1.pk == c2.pk


@pytest.mark.django_db
def test_subscription_creation(user_factory):
    """ساخت اشتراک"""
    user = user_factory()
    sub = UserSubscription.objects.create(
        user=user,
        num_shops=2,
        num_products=30,
        selected_features=['expenses', 'debts'],
        total_price=1452000,
        final_price=1452000,
    )
    assert sub.total_price == 1452000
    assert sub.is_active is False
    assert sub.is_expired is False


@pytest.mark.django_db
def test_subscription_is_expired(user_factory):
    """اشتراک منقضی‌شده"""
    user = user_factory()
    sub = UserSubscription.objects.create(
        user=user,
        is_active=True,
        expires_at=timezone.now() - timedelta(days=1),
    )
    assert sub.is_expired is True
    assert sub.is_currently_active is False


@pytest.mark.django_db
def test_subscription_is_currently_active(user_factory):
    """اشتراک فعال و منقضی‌نشده"""
    user = user_factory()
    sub = UserSubscription.objects.create(
        user=user,
        is_active=True,
        expires_at=timezone.now() + timedelta(days=10),
    )
    assert sub.is_expired is False
    assert sub.is_currently_active is True


@pytest.mark.django_db
def test_user_has_used_trial_default(user_factory):
    """has_used_trial پیش‌فرض False"""
    user = user_factory()
    assert user.has_used_trial is False
