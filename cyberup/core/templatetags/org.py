from typing import Any

from django import template

from cyberup.core.permissions import Perm, has_perm

register = template.Library()


@register.filter
def can(membership: Any, perm: str) -> bool:
    """Usage : {% if request.membership|can:"edit_records" %}"""
    return has_perm(membership, Perm(perm))
