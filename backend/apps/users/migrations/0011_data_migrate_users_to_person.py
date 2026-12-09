"""
Data migration: ساخت Person برای Userهای موجود که national_id دارن.
Userهای بدون national_id رد می‌شن (بعداً موقع ورود پر می‌شن).
"""
from django.db import migrations


def create_persons_for_users(apps, schema_editor):
    User = apps.get_model('users', 'User')
    Person = apps.get_model('users', 'Person')

    created = 0
    for user in User.objects.exclude(national_id__isnull=True).exclude(national_id=''):
        # اگه قبلاً Person با این کد ملی هست، وصل کن
        person = Person.objects.filter(national_id=user.national_id).first()
        if person is None:
            # اگه phone تکراری باشه، Person ساخته نمی‌شه (unique constraint)
            if Person.objects.filter(phone=user.phone).exists():
                continue
            person = Person.objects.create(
                national_id=user.national_id,
                first_name=user.first_name or '',
                last_name=user.last_name or '',
                phone=user.phone,
                birth_date=user.birthday,
                is_active=not user.is_blocked,
            )
            created += 1
        user.person = person
        user.save(update_fields=['person'])

    print(f'\n  Person ساخته‌شده: {created}')


def reverse_migration(apps, schema_editor):
    """برگشت: فقط User.person رو null کن (Personها رو حذف نکن)"""
    User = apps.get_model('users', 'User')
    User.objects.update(person=None)


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0010_person_user_person'),
    ]

    operations = [
        migrations.RunPython(create_persons_for_users, reverse_migration),
    ]
