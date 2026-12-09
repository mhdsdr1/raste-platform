"""
Data migration: پر کردن InstallmentPlan.person از روی person_national_id.
مشابه SellerDebt.
"""
from django.db import migrations


def fill_installmentplan_person(apps, schema_editor):
    InstallmentPlan = apps.get_model('shops', 'InstallmentPlan')
    Person = apps.get_model('users', 'Person')

    linked = 0
    created = 0
    skipped = 0

    for plan in InstallmentPlan.objects.exclude(person_national_id='').exclude(person_national_id__isnull=True):
        nid = plan.person_national_id.strip()
        if not nid:
            continue

        person = Person.objects.filter(national_id=nid).first()

        if person is None:
            phone = (plan.person_phone or '').strip()
            if not phone:
                skipped += 1
                continue
            if Person.objects.filter(phone=phone).exists():
                skipped += 1
                continue

            name_parts = (plan.person_name or '').strip().split(maxsplit=1)
            first_name = name_parts[0] if name_parts else ''
            last_name = name_parts[1] if len(name_parts) > 1 else ''

            person = Person.objects.create(
                national_id=nid,
                first_name=first_name,
                last_name=last_name,
                phone=phone,
            )
            created += 1

        plan.person = person
        plan.save(update_fields=['person'])
        linked += 1

    print(f'\n  InstallmentPlan → Person: linked={linked}, created={created}, skipped={skipped}')


def reverse_migration(apps, schema_editor):
    InstallmentPlan = apps.get_model('shops', 'InstallmentPlan')
    InstallmentPlan.objects.update(person=None)


class Migration(migrations.Migration):

    dependencies = [
        ('shops', '0035_installmentplan_person'),
        ('users', '0011_data_migrate_users_to_person'),
    ]

    operations = [
        migrations.RunPython(fill_installmentplan_person, reverse_migration),
    ]
