"""Scope decisions for the audited step only. No predictors are imported."""
import json
from hashlib import sha256

from .contracts import ModelResult, Status, YieldRecord

REASONS = {
    "yieldbert": "FullCV_01은 아릴 할라이드와 p-톨루이딘의 C–N 반응군. 현재 C–S 변환과 Pd·리간드·염기·첨가제 입력 규약이 일치하지 않음.",
    "drfp_regression": "DRFP 지문을 받는 보존 XGBoost는 C–N 반응군. 별도 AZ 회귀의 용매·염기 규약과 학습된 RF 파일 및 해당 C–S 검증 근거 미확인."
}


def load_assessment(data):
    manifest = (data / "assessment_manifest.json").read_bytes()
    pins = json.loads(manifest)
    files = {}
    for name in ("yield_scope.json", "example9.json"):
        raw = (data / name).read_bytes()
        if sha256(raw).hexdigest() != pins[name]:
            raise ValueError(f"수율 검토 근거 해시 불일치 {name}")
        files[name] = raw
    return files, sha256(manifest).hexdigest()


def assess(models, step, reaction, audit):
    if (step.step_id != "az-1-s1" or step.reaction_smiles_forward != reaction["forward"]
            or reaction["added_cs"] != [6, 7] or reaction["removed_cn"] != [7, 22]):
        raise ValueError("검토된 C–S 순변환과 불일치")
    records, revised = [], []
    for m in models:
        mid = m.model_id
        if mid not in REASONS:
            revised.append(m)
            continue
        profile = audit[mid]
        if profile["training"]["family"] != "Buchwald–Hartwig C–N":
            raise ValueError("학습 범위 검토 갱신 필요")
        ck = profile["checkpoint"]
        ck_hash = profile["sha256"][ck]
        revised.append(ModelResult(model_id=mid, repo_url=m.repo_url,
                        status=Status.NOT_APPLICABLE, warnings=[REASONS[mid]],
                        environment=profile["environment"], settings=profile["settings"],
                        checkpoint_id=ck, checkpoint_sha256={ck: ck_hash},
                        commit_or_version=profile["environment"].get("drfp")))
        records.append(YieldRecord(
            evidence_id="scope-"+mid, step_id=step.step_id, model_id=mid,
            reaction_smiles_input=step.reaction_smiles_forward,
            reaction_class="aryl C–S formation (net change)", conditions_present=False,
            in_training_reaction_class=False, domain_confidence="out_of_domain",
            applicability_reason=REASONS[mid], checkpoint_info={"path": ck, "sha256": ck_hash},
            heldout_metrics=None).model_dump(mode="json"))
    return revised, records
