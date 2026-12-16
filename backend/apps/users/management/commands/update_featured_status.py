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
                    user.save(update_fields=['is_featured_referrer'])
                    featured += 1
            elif user.is_featured_referrer and count == 0:
                user.is_featured_referrer = False
                user.save(update_fields=['is_featured_referrer'])
                normal += 1

        self.stdout.write(self.style.SUCCESS(
            f'ویژه شد: {featured} | عادی شد: {normal}'
        ))
