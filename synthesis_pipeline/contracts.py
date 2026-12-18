"""Version 1. Strict archived evidence and normalized records."""
from enum import StrEnum
from typing import Annotated, Literal, Protocol, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

Hash = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
ModelID = Literal["aizynthfinder", "synthex", "askcos", "parrot", "yieldbert", "drfp_regression"]


class Status(StrEnum):
    SUCCESS = "success"
    PARTIAL = "partial"
    NO_ROUTE = "no_route"
    NOT_APPLICABLE = "not_applicable"
    SKIPPED = "skipped"
    FAILED = "failed"


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Evidence(Record):
    source: str
    sha256: Hash
    excerpt: bool = False


class Archive(Record):
    files: dict[str, Evidence]
    local_only: dict[str, Hash]
    source_execution_id: str
    status: Status
    python: str
    environment_source: str


class Sources(Record):
    schema_version: Literal[1]
    models: dict[Literal["aizynthfinder", "synthex"], Archive]


class Classification(Record):
    label: str
    evidence: str
    confidence: Literal["unknown", "supported"]


def split_reaction(rxn):
    # Adapted from the course example, collect_results.py (split_reaction).
    left, right = rxn.split(">>")
    return left.split("."), right.split(".")


class Step(Record):
    step_id: str
    reaction_smiles_forward: str
    reactants: list[str] = Field(min_length=1)
    product_smiles: str
    reaction_class: Classification
    atom_balance_check: Literal["not_checked"] = "not_checked"
    provenance_raw_path: str
    json_pointer: str
    policy: str
    template_hash: Hash

    @model_validator(mode="after")
    def direction(self) -> Self:
        if split_reaction(self.reaction_smiles_forward) != (self.reactants, [self.product_smiles]):
            raise ValueError("정방향 반응식 불일치")
        return self


class Precursor(Record):
    smiles: str
    in_stock: bool


class Route(Record):
    route_id: str
    source_model: Literal["aizynthfinder", "synthex"]
    is_solved: bool
    rank_within_model: int = Field(gt=0)
    route_score: float | None
    score_definition: str
    stock_id: str
    starting_materials: list[Precursor] = Field(min_length=1)
    steps: list[Step] = Field(min_length=1)

    @model_validator(mode="after")
    def stock(self) -> Self:
        if self.is_solved != all(p.in_stock for p in self.starting_materials):
            raise ValueError("경로 해결 여부와 말단 재고 불일치")
        return self


class ModelResult(Record):
    model_id: ModelID
    repo_url: str = Field(pattern=r"^https://(github|gitlab)\.com/")
    commit_or_version: str | None = None
    checkpoint_id: str | None = None
    checkpoint_sha256: dict[str, Hash] | None = None
    config_hash: Hash | None = None
    input_hash: Hash | None = None
    run_timestamp: str | None = None
    run_mode: Literal["report_reproduce"] = "report_reproduce"
    source_execution_id: str | None = None
    status: Status
    verified: bool = False
    elapsed_seconds: float | None = Field(None, ge=0)
    warnings: list[str] = Field(default_factory=list)
    error_stage: str | None = None
    error_message: str | None = None
    error_type: str | None = None
    raw_output_paths: list[str] = Field(default_factory=list)
    file_hashes: dict[str, Hash] = Field(default_factory=dict)
    settings: dict = Field(default_factory=dict)
    environment: dict = Field(default_factory=dict)
    route_count: int | None = Field(None, ge=0)
    solved_count: int | None = Field(None, ge=0)
    condition_count: int | None = Field(None, ge=0, le=3)

    @model_validator(mode="after")
    def consistency(self) -> Self:
        if self.model_id in ("yieldbert", "drfp_regression") and self.status == Status.NOT_APPLICABLE:
            if self.verified or self.error_stage or self.error_message or self.error_type or self.raw_output_paths:
                raise ValueError("미적용 모델에 추론 결과나 실패 기록을 연결할 수 없음")
        if self.verified and (not self.file_hashes or set(self.file_hashes) != set(self.raw_output_paths)
                              or not self.source_execution_id or not self.input_hash or not self.config_hash):
            raise ValueError("원본 근거 부족")
        if self.status in (Status.SUCCESS, Status.NO_ROUTE, Status.PARTIAL) and not self.verified:
            raise ValueError("검증되지 않은 결과")
        if self.status == Status.FAILED and not (self.error_stage and self.error_message and self.error_type):
            raise ValueError("실패 정보 부족")
        if self.status == Status.SKIPPED and (self.verified or self.route_count is not None):
            raise ValueError("미실행 결과에 산출값이 있음")
        if self.route_count is not None and (self.solved_count is None or self.solved_count > self.route_count):
            raise ValueError("경로 수 불일치")
        if self.model_id in ("askcos", "parrot"):
            if self.route_count is not None or self.solved_count is not None:
                raise ValueError("조건 모델에 경로 통계가 있음")
            if self.status == Status.SUCCESS and self.condition_count != 3:
                raise ValueError("상위 3개 조건 누락")
            if self.status == Status.PARTIAL and self.condition_count not in (1, 2):
                raise ValueError("부분 후보 수 불일치")
            if self.status not in (Status.SUCCESS, Status.PARTIAL) and self.condition_count:
                raise ValueError("검증 실패한 조건 후보")
        elif self.status == Status.SUCCESS and not self.solved_count:
            raise ValueError("해결 경로 없음")
        if self.status == Status.NO_ROUTE and self.solved_count != 0:
            raise ValueError("미해결 상태 불일치")
        return self


class Run(Record):
    schema_version: Literal[1] = 1
    run_id: str = Field(pattern=r"^[a-zA-Z0-9_-]+$")
    run_mode: Literal["report_reproduce"] = "report_reproduce"
    phase: Literal["A", "B-1", "B-2"] = "A"
    assessment_manifest_sha256: Hash | None = None
    condition_manifest_sha256: Hash | None = None
    created_at: str
    input_hash: Hash
    source_manifest_sha256: Hash
    source_execution_ids: list[str]
    models: list[ModelResult]
    selected_route_id: str | None
    artifacts: dict[str, Hash]
    inference_performed: Literal[False] = False
    solar_report_written: Literal[False] = False

    @model_validator(mode="after")
    def check_models(self) -> Self:
        if len(self.models) != 6 or len({m.model_id for m in self.models}) != 6:
            raise ValueError("모델 목록 중복 또는 누락")
        return self


class YieldRecord(Record):
    """B-2 scope decision for this C–S step only. No model inference performed."""
    status: Literal["not_applicable"] = "not_applicable"
    inference_performed: Literal[False] = False
    evidence_id: str | None = None
    step_id: str
    model_id: Literal["yieldbert", "drfp_regression"]
    reaction_smiles_input: str
    reaction_class: str | None
    conditions_present: bool | None
    in_training_reaction_class: bool | None
    domain_confidence: str | None
    applicable_as_yield_prediction: Literal[False] = False
    raw_model_output_percent: None = None
    reportable_yield_percent: None = None
    applicability_reason: str
    checkpoint_info: dict | None = None
    heldout_metrics: dict | None = None

    @model_validator(mode="after")
    def domain(self) -> Self:
        if self.in_training_reaction_class is True or not self.applicability_reason.strip():
            raise ValueError("학습 범위 밖 판정의 근거 불일치")
        return self


class Condition(Record):
    step_id: str
    source_model: Literal["askcos", "parrot"]
    rank: int = Field(ge=1, le=3)
    reaction_smiles_input: str
    raw_agents: list[dict] | dict[str, str]
    assigned_roles: dict[str, str | None]
    temperature_kelvin: float | None = Field(None, ge=0)
    temperature_celsius: float | None = None
    time_hours: None = None
    source_score: float
    score_definition: str
    compatibility_flags: list[str]
    review_id: str
    raw_file: str
    raw_sha256: Hash
    raw_locator: str

    @model_validator(mode="after")
    def units(self) -> Self:
        k = self.temperature_kelvin
        if self.source_model == "parrot" and k is not None:
            raise ValueError("USPTO Parrot 온도 미제공")
        if self.temperature_celsius != (None if k is None else round(k - 273.15, 6)):
            raise ValueError("온도 환산 불일치")
        return self


class ConditionAdapter(Protocol):
    def predict(self, step: Step, *, top_k: int = 3) -> list[Condition]: ...


class YieldAdapter(Protocol):
    def predict(self, step: Step, conditions: dict | None) -> YieldRecord: ...
