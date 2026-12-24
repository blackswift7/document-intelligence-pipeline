"""Normalize the five CUAD reference fields for evaluation."""

import re
from datetime import datetime

FIELDS = {
    "document_name": "Document Name",
    "parties": "Parties",
    "agreement_date": "Agreement Date",
    "governing_law": "Governing Law",
    "renewal_notice_period": "Notice Period To Terminate Renewal",
}


def normalize(field: str, raw: str):
    """Return a JSON-compatible value or raise for unsupported formats."""
    value = " ".join(raw.split())
    if not value:
        return None
    if field == "parties":
        return [party.strip() for party in value.split(";") if party.strip()]
    if field == "agreement_date":
        for pattern in ("%m/%d/%Y", "%m/%d/%y"):
            try:
                return datetime.strptime(value, pattern).date().isoformat()
            except ValueError:
                continue
        raise ValueError(f"Unsupported agreement date: {value}")
    if field == "renewal_notice_period":
        durations = set()
        for part in value.split(";"):
            match = re.fullmatch(
                r"(?:([0-9]+)|\(([0-9]+)\))\s*(day|week|month|year)s?",
                part.strip(), re.I,
            )
            if match is None or int(match[1] or match[2]) < 1:
                raise ValueError(f"Unsupported notice period: {value}")
            durations.add((int(match[1] or match[2]), match[3].lower() + "s"))
        if len(durations) != 1:
            raise ValueError(f"Multiple notice periods: {value}")
        quantity, unit = durations.pop()
        return {"value": quantity, "unit": unit}
    return value


def reference_fields(row: dict[str, str]) -> dict:
    """Preserve the raw annotation and distinguish missing and unsupported values."""
    fields = {}
    for field, column in FIELDS.items():
        suffix = "- Answer" if field == "renewal_notice_period" else "-Answer"
        raw = row[f"{column}{suffix}"].strip()
        try:
            value = normalize(field, raw)
            status = "missing" if value is None else "present"
        except ValueError:
            value, status = None, "unsupported"
        fields[field] = {
            "value": value,
            "status": status,
            "raw": raw or None,
            "evidence": row[column].strip() or None,
        }
    return fields
