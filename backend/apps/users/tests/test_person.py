"""
تست مدل Person و اتصال به User
"""
import pytest
from django.db import IntegrityError
from apps.users.models import User, Person


@pytest.mark.django_db
def test_person_creation():
    """ساخت Person با فیلدهای اجباری"""
    person = Person.objects.create(
        national_id='1234567890',
        first_name='علی',
        last_name='رضایی',
        phone='09120000001',
    )
    assert person.national_id == '1234567890'
    assert person.full_name == 'علی رضایی'
    assert person.has_user is False
    assert person.is_active is True
    assert str(person) == 'علی رضایی (1234567890)'


@pytest.mark.django_db
def test_person_unique_national_id():
    """کد ملی یکتا"""
    Person.objects.create(
        national_id='1234567890', first_name='علی', last_name='رضایی', phone='09120000001'
    )
    with pytest.raises(IntegrityError):
        Person.objects.create(
            national_id='1234567890', first_name='رضا', last_name='احمدی', phone='09120000002'
        )


@pytest.mark.django_db
def test_person_unique_phone():
    """شماره همراه یکتا — هیچ دو نفری یه شماره ندارن"""
    Person.objects.create(
        national_id='1234567890', first_name='علی', last_name='رضایی', phone='09120000001'
    )
    with pytest.raises(IntegrityError):
        Person.objects.create(
            national_id='1234567891', first_name='رضا', last_name='احمدی', phone='09120000001'
        )


@pytest.mark.django_db
def test_person_with_user():
    """Person وصل‌شده به User"""
    person = Person.objects.create(
        national_id='1234567890', first_name='علی', last_name='رضایی', phone='09120000001'
    )
    user = User.objects.create_user(
        username='09120000001', phone='09120000001', person=person
    )
    assert user.person == person
    assert person.has_user is True
    assert person.user == user


@pytest.mark.django_db
def test_person_soft_delete():
    """حذف نرم Person"""
    from django.utils import timezone
    person = Person.objects.create(
        national_id='1234567890', first_name='علی', last_name='رضایی', phone='09120000001'
    )
    person.is_active = False
    person.deleted_at = timezone.now()
    person.save()
    person.refresh_from_db()
    assert person.is_active is False
    assert person.deleted_at is not None


@pytest.mark.django_db
def test_user_without_person(user_factory):
    """User می‌تونه بدون Person باشه (سازگاری با کاربران قدیمی)"""
    user = user_factory()
    assert user.person is None


@pytest.mark.django_db
def test_person_gender_marital_optional():
    """جنسیت و وضعیت تاهل اختیاری"""
    person = Person.objects.create(
        national_id='1234567890', first_name='علی', last_name='رضایی', phone='09120000001'
    )
    assert person.gender == ''
    assert person.marital_status == ''

    person.gender = 'male'
    person.marital_status = 'married'
    person.save()
    person.refresh_from_db()
    assert person.gender == 'male'
    assert person.marital_status == 'married'
