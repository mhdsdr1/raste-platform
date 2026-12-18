"""
Cron job: آپدیت وضعیت ویژه کاربران بر اساس معرفی‌های ماه قبل.
اجرا هر شب ساعت ۰: python manage.py update_featured_status
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.users.models import User, Referral
import jdatetime


def get_last_month_str():
    """ماه شمسی قبل (مثل '1403-07')"""
    today = timezone.now().date()
    j_today = jdatetime.date.fromgregorian(date=today)
    year, month = j_today.year, j_today.month
    if month == 1:
        year -= 1
        month = 12
    else:
        month -= 1
    return f'{year:04d}-{month:02d}'




def get_end_of_current_month():
    """آخرین روز ماه شمسی جاری (ساعت 23:59:59)"""
    today = timezone.now().date()
    j_today = jdatetime.date.fromgregorian(date=today)
    # تعداد روزهای ماه شمسی
    if j_today.month <= 6:
        days = 31
    else:
        days = 30
    # سال کبیسه (اسفند ۲۹ یا ۳۰) — ساده: ۳۰
    if j_today.month == 12:
        days = 29  # یا 30
    end_date = jdatetime.date(j_today.year, j_today.month, days).togregorian()
    # ساعت 23:59:59
    from datetime import datetime, time
    end_dt = datetime.combine(end_date, time(23, 59, 59))
    return timezone.make_aware(end_dt)


class Command(BaseCommand):
    help = 'آپدیت وضعیت ویژه کاربران بر اساس معرفی‌های ماه قبل'

    def handle(self, *args, **options):
        last_month = get_last_month_str()
        self.stdout.write(f'ماه قبل: {last_month}')

        featured = 0
        normal = 0

        # کاربرانی که referral_code دارن (فعال)
        users_with_code = User.objects.exclude(referral_code='').exclude(referral_code__isnull=True)

        for user in users_with_code:
            count = Referral.objects.filter(
                referrer=user,
                reward_month=last_month,
            ).count()

            if count >= 5:
                if not user.is_featured_referrer:
                    user.is_featured_referrer = True
                    # اولین ماه ویژه: featured_until = now + 30 روز
                    user.featured_until = get_end_of_current_month()
                    user.save(update_fields=['is_featured_referrer', 'featured_until'])
                    featured += 1
            elif user.is_featured_referrer and count == 0:
                user.is_featured_referrer = False
                user.featured_until = None
                user.save(update_fields=['is_featured_referrer', 'featured_until'])
                normal += 1

        self.stdout.write(self.style.SUCCESS(
            f'ویژه شد: {featured} | عادی شد: {normal}'
        ))
