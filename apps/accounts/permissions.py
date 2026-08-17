from __future__ import annotations

from typing import Any


def can_access_all_states(user: Any) -> bool:
    return user.is_superuser or user.role in {"administrator", "manager", "auditor"}


def filter_by_state_scope(queryset, user: Any, field: str = "company__state"):
    if can_access_all_states(user):
        return queryset
    return queryset.filter(**{f"{field}__in": user.authorized_states.all()})
