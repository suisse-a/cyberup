from django.contrib import admin
from django.http import HttpRequest

from .models import Framework, Requirement


class RequirementInline(admin.TabularInline):
    model = Requirement
    extra = 0
    fields = ["ref", "section", "text", "answer_type", "weight"]
    readonly_fields = ["ref", "section", "text", "answer_type", "weight"]

    def has_add_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False


@admin.register(Framework)
class FrameworkAdmin(admin.ModelAdmin):
    list_display = ["name", "version", "kind", "is_published"]
    readonly_fields = ["code", "version", "name", "kind", "content_hash", "source", "license"]
    inlines = [RequirementInline]

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False  # chargement uniquement via load_frameworks
