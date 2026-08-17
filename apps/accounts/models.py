from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMINISTRATOR = "administrator", "Administrador"
        MANAGER = "manager", "Gestor"
        SUPERVISOR = "supervisor", "Supervisor"
        OPERATOR = "operator", "Operador"
        AUDITOR = "auditor", "Auditoria"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.OPERATOR)
    authorized_states = models.ManyToManyField(
        "companies.State",
        blank=True,
        related_name="authorized_users",
    )
