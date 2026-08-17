from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse

from apps.companies.models import State
from tests.factories import CompanyFactory, CustomerFactory, ReceivableFactory, UserFactory


@pytest.mark.django_db
def test_operator_sees_only_authorized_state(client) -> None:
    user = UserFactory()
    allowed = State.objects.create(code="CE", name="Ceara")
    forbidden = State.objects.create(code="BA", name="Bahia")
    user.authorized_states.add(allowed)
    allowed_company = CompanyFactory(state=allowed)
    forbidden_company = CompanyFactory(state=forbidden)
    customer = CustomerFactory()
    ReceivableFactory(company=allowed_company, customer=customer, title_number="ALLOWED")
    ReceivableFactory(company=forbidden_company, customer=customer, title_number="FORBIDDEN")
    client.force_login(user)
    response = client.get(reverse("receivable-list"))
    assert response.status_code == 200
    assert b"ALLOWED" in response.content
    assert b"FORBIDDEN" not in response.content


@pytest.mark.django_db
def test_home_renders_empty_state_for_authenticated_user(client) -> None:
    user = UserFactory()
    client.force_login(user)
    response = client.get(reverse("home"))
    assert response.status_code == 200
    assert "Nenhum dado disponivel." in response.content.decode()
