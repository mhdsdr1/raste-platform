"""
تست اتصال SellerDebt به Person
"""
import pytest
from apps.users.models import Person
from apps.shops.models import Shop, SellerDebt


@pytest.fixture
def seller_shop(user_factory):
    seller = user_factory(user_type='seller')
    shop = Shop.objects.create(owner=seller, name='فروشگاه', slug='shop-debt-test')
    return seller, shop


@pytest.mark.django_db
def test_sellerdebt_with_person(seller_shop):
    """SellerDebt با Person وصل می‌شه"""
    seller, shop = seller_shop
    person = Person.objects.create(
        national_id='1111111111', first_name='علی', last_name='رضایی', phone='09121111111'
    )
    debt = SellerDebt.objects.create(
        seller=seller, shop=shop, debt_type='debtor',
        person=person,
        person_name='علی رضایی', person_phone='09121111111',
        person_national_id='1111111111',
        amount=100000, transaction_date='2026-01-01',
    )
    assert debt.person == person
    assert debt.person.national_id == '1111111111'


@pytest.mark.django_db
def test_sellerdebt_without_person(seller_shop):
    """SellerDebt می‌تونه بدون Person باشه"""
    seller, shop = seller_shop
    debt = SellerDebt.objects.create(
        seller=seller, shop=shop, debt_type='debtor',
        person_name='ناشناس', person_phone='09122222222',
        amount=50000, transaction_date='2026-01-01',
    )
    assert debt.person is None


@pytest.mark.django_db
def test_person_debts_relation(seller_shop):
    """رابطه معکوس Person.debts"""
    seller, shop = seller_shop
    person = Person.objects.create(
        national_id='1111111111', first_name='علی', last_name='رضایی', phone='09121111111'
    )
    SellerDebt.objects.create(
        seller=seller, shop=shop, debt_type='debtor', person=person,
        person_name='علی رضایی', person_phone='09121111111',
        amount=100000, transaction_date='2026-01-01',
    )
    SellerDebt.objects.create(
        seller=seller, shop=shop, debt_type='creditor', person=person,
        person_name='علی رضایی', person_phone='09121111111',
        amount=50000, transaction_date='2026-01-02',
    )
    assert person.debts.count() == 2
