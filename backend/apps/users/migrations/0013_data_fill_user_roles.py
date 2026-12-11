"""
Data migration: پر کردن User.roles از روی user_type.
- همه: ['buyer'] (چون همه خریدارن)
- seller → ['buyer', 'seller']
- courier → ['buyer', 'courier']
- service_provider → ['buyer', 'service_provider']
- hybrid → ['buyer', 'seller']
"""
from django.db import migrations


def fill_roles(apps, schema_editor):
    User = apps.get_model('users', 'User')

    updated = 0
    for user in User.objects.all():
        ut = user.user_type or 'buyer'

        # همه خریدارن
        roles = ['buyer']

        if ut == 'seller':
            roles.append('seller')
        elif ut == 'courier':
            roles.append('courier')
        elif ut == 'service_provider':
            roles.append('service_provider')
        elif ut == 'hybrid':
            roles.append('seller')

        user.roles = roles
        user.save(update_fields=['roles'])
        updated += 1

    print(f'\n  User.roles پر شد: {updated} کاربر')


def reverse_migration(apps, schema_editor):
    User = apps.get_model('users', 'User')
    User.objects.update(roles=[])


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0012_user_roles'),
    ]

    operations = [
        migrations.RunPython(fill_roles, reverse_migration),
    ]
