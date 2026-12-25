"""
داده‌ی اولیه: قابلیت‌های پنل (درختی)
"""
from django.db import migrations


def create_features(apps, schema_editor):
    PanelFeature = apps.get_model('users', 'PanelFeature')

    # ۱. داشبورد مالی (والد) + زیرشاخه‌ها
    financial = PanelFeature.objects.create(
        key='financial_dashboard',
        label='داشبورد مالی',
        price=0,
        is_visible=True,
        order=1,
        icon='BarChart3',
    )

    PanelFeature.objects.create(
        key='expenses', label='هزینه‌ها', price=100000,
        is_visible=True, parent=financial, order=1, icon='Receipt',
    )
    PanelFeature.objects.create(
        key='debts', label='بدهکاران و بستانکاران', price=100000,
        is_visible=True, parent=financial, order=2, icon='Users',
    )
    PanelFeature.objects.create(
        key='installments', label='خرید اقساطی', price=100000,
        is_visible=True, parent=financial, order=3, icon='CreditCard',
    )

    # ۲. هم‌خرید
    PanelFeature.objects.create(
        key='hamkharid', label='هم‌خرید', price=200000,
        is_visible=True, order=2, icon='Package',
    )

    # ۳. پیک
    PanelFeature.objects.create(
        key='courier', label='پیک', price=150000,
        is_visible=False, order=3, icon='Truck',
    )

    # ۴. فروشگاه تستی (فقط قیمت — رایگان)
    PanelFeature.objects.create(
        key='trial_shop', label='فروشگاه تستی', price=0,
        is_visible=True, order=0, icon='Store',
    )

    print('  PanelFeature created: 7')


def reverse_migration(apps, schema_editor):
    PanelFeature = apps.get_model('users', 'PanelFeature')
    PanelFeature.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0018_remove_planconfig_financial_features_and_more'),
    ]

    operations = [
        migrations.RunPython(create_features, reverse_migration),
    ]
