"""
تست مدل‌های shops: Shop, Product, AdminLog, UserScore, UserReport, SystemSettings
"""
import pytest
from django.utils import timezone
from datetime import timedelta
from apps.shops.models import (
    Shop, Product, AdminLog, UserScore, UserReport, SystemSettings
)


# ========== Shop ==========

@pytest.mark.django_db
def test_shop_creation(user_factory):
    """ایجاد فروشگاه با owner"""
    owner = user_factory()
    shop = Shop.objects.create(
        owner=owner,
        name='فروشگاه تست',
        slug='test-shop',
        is_active=True,
    )
    assert shop.owner == owner
    assert shop.is_active is True
    assert str(shop) == 'فروشگاه تست'


# ========== Product ==========

@pytest.mark.django_db
def test_product_creation(user_factory):
    """ایجاد محصول در فروشگاه"""
    owner = user_factory()
    shop = Shop.objects.create(owner=owner, name='فروشگاه تست', slug='test-shop')
    product = Product.objects.create(
        shop=shop,
        title='محصول تست',
        price=100000,
        stock=5,
    )
    assert product.shop == shop
    assert product.is_deleted is False
    assert product.is_visible is True
    assert product.price == 100000


@pytest.mark.django_db
def test_product_soft_delete(user_factory):
    """پنهان کردن محصول (soft delete)"""
    owner = user_factory()
    shop = Shop.objects.create(owner=owner, name='فروشگاه', slug='shop-1')
    product = Product.objects.create(shop=shop, title='محصول', price=50000)

    product.is_deleted = True
    product.deleted_at = timezone.now()
    product.delete_reason = 'تست حذف نرم'
    product.save()

    product.refresh_from_db()
    assert product.is_deleted is True
    assert product.delete_reason == 'تست حذف نرم'


# ========== AdminLog ==========

@pytest.mark.django_db
def test_admin_log_creation(user_factory, admin_factory):
    """ثبت سابقه ادمین"""
    admin = admin_factory()
    target_user = user_factory()

    log = AdminLog.objects.create(
        admin=admin,
        action='warning',
        target_type='user',
        target_id=target_user.id,
        target_name='کاربر تست',
        affected_user=target_user,
        reason='تست هشدار',
        score_delta=-3,
    )
    assert log.admin == admin
    assert log.action == 'warning'
    assert log.score_delta == -3
    assert log.affected_user == target_user


# ========== UserScore ==========

@pytest.mark.django_db
def test_user_score_creation(user_factory):
    """ثبت تاریخچه امتیاز"""
    user = user_factory()
    score = UserScore.objects.create(
        user=user,
        delta=-5,
        reason='تست تغییر امتیاز',
    )
    assert score.user == user
    assert score.delta == -5
    assert score.reason == 'تست تغییر امتیاز'


# ========== UserReport ==========

@pytest.mark.django_db
def test_user_report_creation(user_factory):
    """ثبت گزارش تخلف"""
    reporter = user_factory()
    reported = user_factory()

    report = UserReport.objects.create(
        reporter=reporter,
        reporter_type='nazer',
        target_type='user',
        target_id=reported.id,
        target_name='کاربر گزارش‌شده',
        affected_user=reported,
        reason='تست گزارش تخلف',
        status='pending',
    )
    assert report.reporter == reporter
    assert report.status == 'pending'
    assert report.reporter_type == 'nazer'


@pytest.mark.django_db
def test_user_report_review(user_factory, admin_factory):
    """بررسی گزارش توسط ادمین"""
    reporter = user_factory()
    admin = admin_factory()
    reported = user_factory()

    report = UserReport.objects.create(
        reporter=reporter,
        reporter_type='consumer',
        target_type='product',
        target_id=999,
        reason='گزارش تست',
    )

    report.status = 'confirmed'
    report.reviewed_by = admin
    report.reviewed_at = timezone.now()
    report.admin_note = 'تایید شد'
    report.save()

    report.refresh_from_db()
    assert report.status == 'confirmed'
    assert report.reviewed_by == admin


# ========== SystemSettings ==========

@pytest.mark.django_db
def test_system_settings_defaults():
    """تنظیمات پیش‌فرض سیستم"""
    settings = SystemSettings.objects.create()
    assert settings.warning_threshold == -20
    assert settings.blacklist_threshold == -25
    assert settings.auto_ban_threshold == -20


# ========== User ban state ==========

@pytest.mark.django_db
def test_user_banned_until(user_factory):
    """کاربر بن‌شده تا تاریخ آینده"""
    user = user_factory()
    user.banned_until = timezone.now() + timedelta(days=30)
    user.ban_reason = 'تست بن'
    user.save()

    assert user.is_currently_banned is True


@pytest.mark.django_db
def test_user_ban_expired(user_factory):
    """بن منقضی شده"""
    user = user_factory()
    user.banned_until = timezone.now() - timedelta(days=1)
    user.save()

    assert user.is_currently_banned is False
