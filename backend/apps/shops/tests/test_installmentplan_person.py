"""
تست اتصال InstallmentPlan به Person
"""
import pytest
from apps.users.models import Person
from apps.shops.models import Shop, InstallmentPlan


@pytest.fixture
def seller_shop(user_factory):
    seller = user_factory(user_type='seller')
    shop = Shop.objects.create(owner=seller, name='فروشگاه', slug='shop-plan-test')
    return seller, shop


@pytest.mark.django_db
def test_installmentplan_with_person(seller_shop):
    """InstallmentPlan با Person وصل می‌شه"""
    seller, shop = seller_shop
    person = Person.objects.create(
        national_id='2222222222', first_name='رضا', last_name='احمدی', phone='09122222222'
    )
    plan = InstallmentPlan.objects.create(
        seller=seller, shop=shop, person=person,
        person_name='رضا احمدی', person_phone='09122222222',
        person_national_id='2222222222',
        total_amount=1000000, installment_count=4,
    )
    assert plan.person == person
    assert plan.person.national_id == '2222222222'


@pytest.mark.django_db
def test_person_installment_plans_relation(seller_shop):
    """رابطه معکوس Person.installment_plans"""
    seller, shop = seller_shop
    person = Person.objects.create(
        national_id='2222222222', first_name='رضا', last_name='احمدی', phone='09122222222'
    )
    InstallmentPlan.objects.create(
        seller=seller, shop=shop, person=person,
        person_name='رضا احمدی', person_phone='09122222222',
        total_amount=500000, installment_count=2,
    )
    assert person.installment_plans.count() == 1
