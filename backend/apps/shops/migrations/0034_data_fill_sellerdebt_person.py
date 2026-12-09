"""
Data migration: پر کردن SellerDebt.person از روی person_national_id.
اگه Person با اون کد ملی نبود و phone هم تکراری نبود → بساز.
اگه phone تکراری بود → person رو None بذار (بعداً دستی اصلاح می‌شه).
"""
from django.db import migrations


def fill_sellerdebt_person(apps, schema_editor):
    SellerDebt = apps.get_model('shops', 'SellerDebt')
    Person = apps.get_model('users', 'Person')

    linked = 0
    created = 0
    skipped = 0

    for debt in SellerDebt.objects.exclude(person_national_id='').exclude(person_national_id__isnull=True):
        nid = debt.person_national_id.strip()
        if not nid:
            continue

        person = Person.objects.filter(national_id=nid).first()

        if person is None:
            # چک کن phone تکراری نباشه
            phone = (debt.person_phone or '').strip()
            if not phone:
                skipped += 1
                continue
            if Person.objects.filter(phone=phone).exists():
                skipped += 1
                continue

            # تلاش برای جدا کردن نام و نام خانوادگی
            name_parts = (debt.person_name or '').strip().split(maxsplit=1)
            first_name = name_parts[0] if name_parts else ''
            last_name = name_parts[1] if len(name_parts) > 1 else ''

            person = Person.objects.create(
                national_id=nid,
                first_name=first_name,
                last_name=last_name,
                phone=phone,
            )
            created += 1

        debt.person = person
        debt.save(update_fields=['person'])
        linked += 1

    print(f'\n  SellerDebt → Person: linked={linked}, created={created}, skipped={skipped}')


def reverse_migration(apps, schema_editor):
    SellerDebt = apps.get_model('shops', 'SellerDebt')
    SellerDebt.objects.update(person=None)


class Migration(migrations.Migration):

    dependencies = [
        ('shops', '0033_sellerdebt_person'),
        ('users', '0011_data_migrate_users_to_person'),
    ]

    operations = [
        migrations.RunPython(fill_sellerdebt_person, reverse_migration),
    ]
