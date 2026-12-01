import pytest
from django.db import ProgrammingError, connection, transaction

from cyberup.audit.models import AuditLog
from cyberup.audit.services import log


@pytest.mark.django_db
def test_journal_enregistre_une_action(user) -> None:  # type: ignore[no-untyped-def]
    entry = log("test.action", actor=user, cle="valeur")
    assert entry.actor_email == user.email
    assert entry.details == {"cle": "valeur"}


@pytest.mark.django_db
def test_modification_interdite_cote_python(user) -> None:  # type: ignore[no-untyped-def]
    entry = log("test.action", actor=user)
    entry.action = "falsifie"
    with pytest.raises(RuntimeError):
        entry.save()
    with pytest.raises(RuntimeError):
        entry.delete()


@pytest.mark.django_db
@pytest.mark.parametrize(
    "sql", ["UPDATE audit_auditlog SET action = 'x'", "DELETE FROM audit_auditlog"]
)
def test_modification_interdite_cote_base(user, sql: str) -> None:  # type: ignore[no-untyped-def]
    log("test.action", actor=user)
    with pytest.raises(ProgrammingError), transaction.atomic(), connection.cursor() as cursor:
        cursor.execute(sql)
    assert AuditLog.objects.count() == 1


@pytest.mark.django_db
def test_ip_derriere_proxy(rf, settings, user) -> None:  # type: ignore[no-untyped-def]
    settings.AUDIT_TRUST_X_FORWARDED_FOR = True
    request = rf.get("/", HTTP_X_FORWARDED_FOR="1.2.3.4, 10.0.0.1", REMOTE_ADDR="10.0.0.2")
    request.user = user
    assert log("test.ip", request=request).ip_address == "10.0.0.1"
