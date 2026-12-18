"""Offline, version-pinned literature comparison for the selected vortioxetine step."""
from datetime import date
from hashlib import sha256
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import Field, ValidationError, model_validator

from .contracts import Record

FILENAME = "literature_yields.json"
EVIDENCE_PATH = f"evidence/{FILENAME}"
EVIDENCE_ID = "literature-yields"
EXPECTED_SHA256 = "16bb8d91ad7661f4e091b2c51b47380ad21f08d82adabcf64e0e066cd024f376"

Text = Annotated[str, Field(pattern=r"\S")]


class Patent(Record):
    kind: Literal["primary_patent"]
    title: Text
    patent_number: Text
    url: Text


class Review(Record):
    kind: Literal["review_article"]
    title: Text
    doi: Text
    citation: Text
    url: Text


class ReferenceStep(Record):
    route_id: Literal["az-1"]
    step_id: Literal["az-1-s1"]
    reaction_smiles_forward: Text
    criterion: Text
    existing_literature_record: Literal["example9.json"]


class Product(Record):
    name: Text
    form: Literal["nitro_intermediate", "neutral_aniline_intermediate", "sulfoxide_intermediate",
                  "hydrochloride", "hydrobromide", "fumarate", "free_base"]


class Comparison(Record):
    same_reaction: bool
    reason: Text


class LiteratureYield(Record):
    id: Text
    source_id: Text
    locator: str = Field(pattern=r"^(Reference )?Example [1-9][0-9]* · \S")
    reactants: list[Text] = Field(min_length=1)
    product: Product
    reaction_type: Text
    yield_percent: int = Field(ge=0, le=100)
    yield_scope: Literal["single_step", "multistep_overall", "salt_conversion"]
    yield_basis: Literal["isolated_product", "recovered_oil_after_evaporation"]
    reported_product_mass_g: float = Field(gt=0)
    reported_conditions: list[Text] = Field(min_length=1)
    source_observation: Text
    az_1: Comparison
    verification_status: Literal["verified_primary"]


class ReviewCheck(Record):
    review_source_id: Text
    locator: Text
    record_ids: list[Text] = Field(min_length=1)
    finding: Text


class LiteratureDataset(Record):
    schema_version: Literal[1]
    dataset_version: Literal["1.0.0"]
    kind: Literal["literature_yields"]
    target: Literal["vortioxetine"]
    verified_on: date
    comparison_reference: ReferenceStep
    sources: dict[str, Patent | Review]
    records: list[LiteratureYield] = Field(min_length=9, max_length=9)
    review_checks: list[ReviewCheck]

    @model_validator(mode="after")
    def check_references(self) -> Self:
        ids = {row.id for row in self.records}
        if len(ids) != len(self.records):
            raise ValueError("문헌 수율 레코드 ID 중복")
        for row in self.records:
            patent = self.sources.get(row.source_id)
            if (not isinstance(patent, Patent) or patent.patent_number != row.source_id
                    or patent.url != f"https://patents.google.com/patent/{row.source_id}/en"):
                raise ValueError(f"{row.id} 특허 번호 또는 원문 링크 불일치")
            example = row.locator.split(" · ")[0]
            suffix = example.replace("Reference ", "ref-").replace("Example ", "ex")
            key = f"{row.source_id}-{suffix}"
            if row.id != key and not row.id.startswith(key + "-"):
                raise ValueError(f"{row.id} 실시예 불일치")
            if row.az_1.same_reaction:
                raise ValueError(f"{row.id} az-1과의 비교 판정 불일치")
        for check in self.review_checks:
            if (not isinstance(self.sources.get(check.review_source_id), Review)
                    or not ids.issuperset(check.record_ids)):
                raise ValueError("종설과 1차 문헌 연결 오류")
        return self


def load_literature(directory: Path) -> bytes:
    path = directory / FILENAME
    if not path.is_file() or not path.resolve().is_relative_to(directory.resolve()):
        raise ValueError(f"필수 문헌 수율 파일 누락 또는 경로 오류 {path}")
    payload = path.read_bytes()
    digest = sha256(payload).hexdigest()
    try:
        LiteratureDataset.model_validate_json(payload)
    except ValidationError as exc:
        error = exc.errors(include_input=False)[0]
        location = ".".join(map(str, error["loc"])) or "root"
        mismatch = " (SHA-256 불일치)" if digest != EXPECTED_SHA256 else ""
        raise ValueError(f"{FILENAME} 버전 또는 스키마 오류 {location} {error['msg']}{mismatch}") from exc
    if digest != EXPECTED_SHA256:
        raise ValueError(f"{FILENAME} SHA-256 불일치 v1.0.0")
    return payload
