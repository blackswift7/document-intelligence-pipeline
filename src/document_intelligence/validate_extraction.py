"""Audit extracted contract fields with strict types and page witnesses."""

import argparse
import json
import re
from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from pydantic import (
    AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, JsonValue,
    StringConstraints, TypeAdapter, ValidationError,
)

from document_intelligence.cuad_fields import FIELDS
from document_intelligence.page_evidence import compact, page_witnesses
from document_intelligence.pdf_extraction import ExtractedPage, extract_pdf

NonBlank = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def parse_iso_date(value: object) -> date:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("Expected a date in YYYY-MM-DD format")
    return date.fromisoformat(value)


def distinct_parties(values: list[str]) -> list[str]:
    if len({compact(name).casefold() for name in values}) != len(values):
        raise ValueError("Party names must be distinct")
    return values


class NoticePeriod(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    value: Annotated[int, Field(gt=0)]
    unit: Literal["days", "weeks", "months", "years"]


class PageEvidence(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    page: Annotated[int, Field(gt=0)]
    quote: NonBlank


class FieldAudit(BaseModel):
    status: Literal["verified", "missing", "invalid", "unsupported"]
    value: JsonValue = None
    candidate: JsonValue = None
    evidence: PageEvidence | None = None
    reason: str | None = None


class ValidationReport(BaseModel):
    accepted: dict[str, JsonValue]
    fields: dict[str, FieldAudit]
    unexpected_fields: list[str]


FIELD_ADAPTERS = {
    "document_name": TypeAdapter(NonBlank),
    "parties": TypeAdapter(Annotated[list[NonBlank], Field(min_length=2), AfterValidator(distinct_parties)]),
    "agreement_date": TypeAdapter(Annotated[date, BeforeValidator(parse_iso_date)]),
    "governing_law": TypeAdapter(NonBlank),
    "renewal_notice_period": TypeAdapter(NoticePeriod),
}


def verify_support(field: str, value, pages: Mapping[int, ExtractedPage], claim: object = None):
    if claim is not None:
        try:
            cited = PageEvidence.model_validate(claim)
        except ValidationError:
            return None, "invalid_citation"
        page = pages.get(cited.page)
        if page is None:
            return None, "unknown_page"
        quote = compact(cited.quote)
        if quote not in compact(page.text):
            return None, "quote_not_on_page"
        if not any(span in quote for span in page_witnesses(field, value, page)):
            return None, "quote_does_not_support_field"
        return PageEvidence(page=cited.page, quote=quote), None

    for page in pages.values():
        quote = next(page_witnesses(field, value, page), None)
        if quote is not None:
            return PageEvidence(page=page.page, quote=quote), None
    return None, "no_supported_page_witness"


def audit_prediction(
    prediction: Mapping[str, JsonValue], pages: Sequence[ExtractedPage],
    citations: Mapping[str, object] | None = None,
) -> ValidationReport:
    """Validate fields independently and withhold values without page support."""
    indexed = {page.page: page for page in pages}
    if len(indexed) != len(pages) or any(number < 1 for number in indexed):
        raise ValueError("Source pages must use unique positive page numbers")
    indexed = dict(sorted(indexed.items()))
    citations = citations or {}
    fields = {}
    for name in FIELDS:
        raw = prediction.get(name)
        if raw is None:
            reason = "explicit_null" if name in prediction else "absent_key"
            fields[name] = FieldAudit(status="missing", reason=reason)
            continue
        adapter = FIELD_ADAPTERS[name]
        try:
            typed = adapter.validate_python(raw, strict=True)
        except ValidationError as error:
            fields[name] = FieldAudit(status="invalid", candidate=raw, reason=error.errors()[0]["type"])
            continue
        candidate = adapter.dump_python(typed, mode="json")
        evidence, reason = verify_support(name, typed, indexed, citations.get(name))
        fields[name] = FieldAudit(
            status="verified" if evidence is not None else "unsupported",
            value=candidate if evidence is not None else None,
            candidate=candidate, evidence=evidence, reason=reason,
        )
    unexpected = (set(prediction) | set(citations)) - FIELDS.keys()
    return ValidationReport(
        accepted={name: audit.value for name, audit in fields.items()},
        fields=fields, unexpected_fields=sorted(unexpected),
    )


def read_object(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("prediction", type=Path)
    parser.add_argument("--citations", type=Path)
    parser.add_argument("--method", choices=("native", "ocr"), default="native")
    args = parser.parse_args()
    try:
        prediction = read_object(args.prediction)
        citations = read_object(args.citations) if args.citations else None
        pages = extract_pdf(args.pdf, args.method)
        report = audit_prediction(prediction, pages, citations)
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"Audit failed: {error}\n")
    print(report.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
