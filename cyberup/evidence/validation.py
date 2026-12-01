"""Contrôle des fichiers déposés : taille, extension et signature (octets magiques)."""

from pathlib import PurePath

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from django.utils.translation import gettext as _

ZIP = b"PK\x03\x04"
# extension -> (type MIME servi, signatures acceptées ; None = texte UTF-8)
ALLOWED: dict[str, tuple[str, tuple[bytes, ...] | None]] = {
    ".pdf": ("application/pdf", (b"%PDF-",)),
    ".png": ("image/png", (b"\x89PNG\r\n\x1a\n",)),
    ".jpg": ("image/jpeg", (b"\xff\xd8\xff",)),
    ".jpeg": ("image/jpeg", (b"\xff\xd8\xff",)),
    ".docx": (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        (ZIP,),
    ),
    ".xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", (ZIP,)),
    ".pptx": (
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        (ZIP,),
    ),
    ".odt": ("application/vnd.oasis.opendocument.text", (ZIP,)),
    ".ods": ("application/vnd.oasis.opendocument.spreadsheet", (ZIP,)),
    ".txt": ("text/plain", None),
    ".csv": ("text/csv", None),
}


def validate_upload(upload: UploadedFile) -> str:
    """Retourne le type MIME retenu, ou lève ValidationError."""
    if upload.size is None or upload.size > settings.EVIDENCE_MAX_SIZE:
        raise ValidationError(
            _("Fichier trop volumineux (maximum %(n)d Mo).")
            % {"n": settings.EVIDENCE_MAX_SIZE // (1024 * 1024)}
        )
    ext = PurePath(upload.name or "").suffix.lower()
    if ext not in ALLOWED:
        raise ValidationError(
            _("Type de fichier non accepté. Formats : %(f)s.") % {"f": ", ".join(sorted(ALLOWED))}
        )
    content_type, signatures = ALLOWED[ext]
    upload.seek(0)
    head = upload.read(2048)
    upload.seek(0)
    if signatures is None:
        try:
            head.decode("utf-8")
        except UnicodeDecodeError as error:
            # Un découpage au milieu d'un caractère multi-octets reste acceptable.
            if error.start < len(head) - 4:
                raise ValidationError(_("Le fichier texte doit être en UTF-8.")) from error
    elif not head.startswith(signatures):
        raise ValidationError(_("Le contenu du fichier ne correspond pas à son extension."))
    return content_type
