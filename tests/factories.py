from datetime import date
from decimal import Decimal

import factory

from apps.accounts.models import User
from apps.companies.models import Company, EconomicGroup, State
from apps.customers.models import Customer
from apps.receivables.models import Receivable


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    username = factory.Sequence(lambda number: f"operator{number}")
    role = User.Role.OPERATOR


class StateFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = State

    code = factory.Sequence(lambda number: ["CE", "BA", "PE"][number % 3])
    name = factory.LazyAttribute(lambda state: state.code)


class CompanyFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Company

    name = factory.Sequence(lambda number: f"Empresa {number}")
    state = factory.SubFactory(StateFactory)


class EconomicGroupFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = EconomicGroup

    name = factory.Sequence(lambda number: f"Grupo {number}")


class CustomerFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Customer

    identifier = factory.Sequence(lambda number: f"customer-{number}")
    name = factory.Sequence(lambda number: f"Cliente {number}")
    economic_group = factory.SubFactory(EconomicGroupFactory)


class ReceivableFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Receivable

    company = factory.SubFactory(CompanyFactory)
    customer = factory.SubFactory(CustomerFactory)
    title_number = factory.Sequence(lambda number: f"title-{number}")
    installment = "1"
    original_amount = Decimal("100.00")
    outstanding_amount = Decimal("100.00")
    due_date = date(2026, 1, 1)
