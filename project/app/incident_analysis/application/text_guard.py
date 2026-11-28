from app.incident_analysis.domain.errors import IncidentError

ROLE_MARKERS = ("saldırgan", "mağdur", "suçlu", "kavgayı başlatan")


def reject_role_language(text: str) -> str:
    folded = text.casefold()
    for marker in ROLE_MARKERS:
        if marker in folded:
            raise IncidentError("Otomatik kayıt rol veya kusur etiketi içeremez.")
    return text
