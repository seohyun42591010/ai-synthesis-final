"""Replay B-1 evidence only. No environment lookup or model imports."""
import csv
from io import StringIO
import json

from .condition_input import validate_step
from .contracts import Condition, ModelResult, Status, split_reaction
from .input_validation import canonical

PREFIX = "data/vortioxetine/conditions/"
SLOTS = ("catalyst1", "solvent1", "solvent2", "reagent1", "reagent2")
COMMON = {"capture.json", "reaction.json", "review.json", "literature.json"}
FILES = {
    "askcos": {"askcos/input.json", "askcos/fp.json", "askcos/execution.json",
               "askcos_serving/execution.json", "askcos_serving/output.json"},
    "parrot": {"parrot/input.txt", "parrot/parrot.yaml", "parrot/execution.json", "parrot/output.csv"}
}


def parse_askcos(raw, step):
    rows = json.loads(raw)
    if not isinstance(rows, list):
        raise ValueError("ASKCOS 응답 목록 누락")
    for rank, row in enumerate(rows[:3], 1):
        agents = row["agents"]
        reactants = [a["smi_or_name"] for a in agents if a.get("role") == "REACTANT"]
        if sorted(map(canonical, reactants)) != sorted(map(canonical, step.reactants)):
            raise ValueError("ASKCOS 반응물 불일치")
        k = row["temperature"]
        yield dict(rank=rank, raw_agents=agents, raw_locator=f"/{rank-1}",
                   assigned_roles={a["smi_or_name"]: a.get("role") for a in agents},
                   temperature_kelvin=k, temperature_celsius=None if k is None else round(k-273.15, 6),
                   source_score=row["score"], score_definition="ASKCOS reagent score product")


def parse_parrot(raw, step):
    rows = list(csv.DictReader(StringIO(raw.decode("utf-8-sig"))))
    if not rows or any(row["rxn_smiles"] for row in rows[1:]):
        raise ValueError("단일 Parrot 반응 필요")
    left, right = split_reaction(rows[0]["rxn_smiles"])
    if (sorted(map(canonical, left)) != sorted(map(canonical, step.reactants))
            or list(map(canonical, right)) != [canonical(step.product_smiles)]):
        raise ValueError("Parrot 반응 불일치")
    for rank, row in enumerate(rows[:3], 1):
        if row["top-k"] != f"top-{rank}":
            raise ValueError("Parrot 순위 불일치")
        slots = {name: row[name] for name in SLOTS}
        roles = {v: k for k, v in slots.items() if v and v not in {"[EOS]", "[PAD]", "[BOS]", "[MASK]"}}
        yield dict(rank=rank, raw_agents=slots, assigned_roles=roles,
                   raw_locator=f"CSV row {rank+1}", source_score=float(row["scores"]),
                   score_definition="Parrot beam search ranking score")


def replay(mid, repo, data, manifest, route, original, sha):
    """Verify a model independently so a broken CSV cannot invalidate the FP output."""
    try:
        if not route:
            raise ValueError("선택된 검증 경로 없음")
        step, = route.steps
        pin = json.loads(manifest)
        if pin["schema_version"] != 1 or pin["step_id"] != step.step_id:
            raise ValueError("조건 근거 형식 또는 단계 불일치")
        files, hashes = {}, {}
        for name in sorted(COMMON | FILES[mid]):
            path = data / "conditions" / name
            if not path.is_file() or not path.resolve().is_relative_to(data.resolve()):
                raise ValueError(f"조건 원본 누락 {name}")
            buf = path.read_bytes()
            if sha(buf) != pin["files"][name]:
                raise ValueError(f"조건 SHA-256 불일치 {name}")
            files[name] = buf
            hashes[PREFIX + name] = sha(buf)
        captured = json.loads(files["capture.json"])
        evidence = json.loads(files["reaction.json"])
        current = validate_step(route, original)
        if (captured["source_sha256"] != sha(original)
                or captured["reaction_sha256"] != sha(files["reaction.json"])
                or any(evidence[k] != v for k, v in current.items() if k != "rdkit")):
            raise ValueError("조건 입력과 AiZynthFinder 원본 불일치")
        execution = files[mid + "/execution.json"]
        meta = json.loads(execution)
        if (sha(execution) != captured["executions"][mid]
                or any(sha(files[mid + "/" + n]) != h for n, h in meta["files"].items())):
            raise ValueError("수집 시점 파일 해시 불일치")
        review = json.loads(files["review.json"])
        if review["scope"] != step.step_id or review["reference"] != json.loads(files["literature.json"])["id"]:
            raise ValueError("검토 출처 불일치")
        settings = dict(meta["settings"], code_sha256=meta["code_sha256"],
                        local_log_sha256=meta["local_log_sha256"])
        if mid == "askcos":
            source = "askcos_serving/output.json"
            runtime = json.loads(files["askcos_serving/execution.json"])
            raw_input = files["askcos/input.json"]
            cfg = files["askcos/fp.json"]
            if (json.loads(raw_input) != dict(smiles=step.reaction_smiles_forward, reagents=[], n_conditions=3)
                    or runtime["predict_calls"] != 1 or runtime["stage"] != "output"
                    or sha(files[source]) != runtime["output_sha256"]):
                raise ValueError("ASKCOS 입력 또는 호환 실행 검증 실패")
            settings.update(serving=runtime, initial_load_error=meta["error"],
                            initial_load_returncode=meta["returncode"])
            warnings = ["첫 로딩 실패 후 동일 가중치의 serving_default 사용", meta["error"],
                        "role이 없는 성분은 미지정. amt 단위 미확인"]
            parser = parse_askcos
        else:
            runtime = meta
            source = "parrot/output.csv"
            raw_input = files["parrot/input.txt"]
            cfg = files["parrot/parrot.yaml"]
            if meta["returncode"] != 0 or raw_input.decode().strip() != step.reaction_smiles_forward:
                raise ValueError("Parrot 종료 코드 또는 입력 불일치")
            warnings = ["온도·시간 미제공. [EOS]는 성분에서 제외. Cl의 형태·농도 미확인"]
            parser = parse_parrot
        items = []
        for parsed in parser(files[source], step):
            key = f"{mid}-{parsed['rank']}"
            items.append(Condition(**parsed, step_id=step.step_id, source_model=mid,
                         reaction_smiles_input=step.reaction_smiles_forward,
                         compatibility_flags=review["candidates"][key]["flags"],
                         review_id=key, raw_file=PREFIX+source, raw_sha256=sha(files[source])))
        if not items:
            raise ValueError("조건 후보 없음")
        result = ModelResult(model_id=mid, repo_url=repo, verified=True, condition_count=len(items),
                 status=Status.SUCCESS if len(items) == 3 else Status.PARTIAL,
                 input_hash=sha(raw_input), config_hash=sha(cfg), checkpoint_id=meta["checkpoint"],
                 checkpoint_sha256=meta["checkpoint_sha256"], commit_or_version=meta["revision"],
                 environment=meta["environment"], run_timestamp=runtime["started"],
                 elapsed_seconds=runtime["elapsed_seconds"], settings=settings, warnings=warnings,
                 source_execution_id=mid+"-"+sha(files[source])[:16],
                 file_hashes=hashes, raw_output_paths=list(hashes))
        return result, items, files
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, csv.Error) as exc:
        return ModelResult(model_id=mid, repo_url=repo, status=Status.FAILED,
                           error_stage="source_validation", error_type="unverified_source",
                           error_message=str(exc) or type(exc).__name__), [], {}
