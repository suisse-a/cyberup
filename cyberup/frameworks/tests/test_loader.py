from pathlib import Path

import pytest
from django.conf import settings

from cyberup.frameworks.loader import FrameworkError, load_directory, load_file
from cyberup.frameworks.models import Framework

CONTENT = Path(settings.BASE_DIR) / "content" / "frameworks"


@pytest.mark.django_db
def test_les_referentiels_livres_se_chargent() -> None:
    results = load_directory(CONTENT)
    codes = {f.code for f, _ in results}
    assert {"maturite-cyberup", "nis2-essentiel"} <= codes
    assert Framework.objects.get(code="maturite-cyberup").requirements.count() >= 30


@pytest.mark.django_db
def test_chargement_idempotent() -> None:
    load_directory(CONTENT)
    assert all(not created for _, created in load_directory(CONTENT))


@pytest.mark.django_db
def test_une_version_publiee_est_immuable(tmp_path) -> None:  # type: ignore[no-untyped-def]
    path = tmp_path / "x" / "v1.yaml"
    path.parent.mkdir()
    body = "code: x\nversion: '1'\nname: X\nkind: maturity\nanswer_type: yes_no\nsections:\n"
    path.write_text(body + "  - name: S\n    requirements:\n      - {ref: A, text: t}\n")
    load_file(path)
    path.write_text(body + "  - name: S\n    requirements:\n      - {ref: A, text: modifié}\n")
    with pytest.raises(FrameworkError):
        load_file(path)


@pytest.mark.django_db
def test_reference_en_double_refusee(tmp_path) -> None:  # type: ignore[no-untyped-def]
    path = tmp_path / "v1.yaml"
    path.write_text(
        "code: x\nversion: '1'\nname: X\nkind: maturity\nanswer_type: yes_no\nsections:\n"
        "  - name: S\n    requirements:\n      - {ref: A, text: t}\n      - {ref: A, text: u}\n"
    )
    with pytest.raises(FrameworkError):
        load_file(path)
