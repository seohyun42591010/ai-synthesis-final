"""Support the archived failed run. Do not promote strategies to routes."""
import hashlib
import json
from datetime import datetime
from pathlib import Path

from ..contracts import Status
from ..input_validation import validate_input

ID = "synthex"
REQUIRED = {"manifest.json", "execution_summary.json", "input_validation.json",
            "strategies.json", "errors.txt"}


def connection(root: Path, executable: Path, smiles: str, output: Path):
    validate_input(smiles=smiles)
    config = root / "configs/synthex.solar.yml"
    return root, [str(executable.resolve()), "plan", smiles, "--target-id", "vortioxetine-fixed",
                  "--config", str(config.resolve()), "--output", str(output.resolve())]


def digest(value):
    # SynTHeX src/synthex/artifacts.py canonical_json
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                      ensure_ascii=False).encode()).hexdigest()


def load(files, hashes, raw_dir):
    m = json.loads(files["manifest.json"])
    parsed = json.loads(files["input_validation.json"])
    execution = json.loads(files["execution_summary.json"])
    target = validate_input(smiles=m["target"])
    if (parsed["smiles"] != m["target"] or parsed["canonical_smiles"] != target["canonical_smiles"]
            or parsed["rdkit_valid"] is not True or execution["rdkit_valid"] is not True
            or execution["command_shell"] is not False):
        raise ValueError("SynTHeX 입력 검증 기록 불일치")
    payload = {k: m[k] for k in ("target", "target_id", "constraint")}
    if (m["config_sha256"] != digest(m["config"]) or m["input_sha256"] != digest(payload)
            or m["run_id"] != digest({"input": payload, "config": m["config"]})[:16]):
        raise ValueError("SynTHeX 설정 또는 입력 해시 불일치")
    if (m["artifacts"]["strategies"]["sha256"] != hashes["strategies.json"]
            or not json.loads(files["strategies.json"])["strategies"]
            or m["completed_stages"] != ["strategies"] or set(m["artifacts"]) != {"strategies"}):
        raise ValueError("전략 산출물 검증 실패")
    if (m["status"] != "failed" or m["current_stage"] != "routes"
            or m["failure"]["stage"] != "routes" or execution["returncode"] == 0):
        raise ValueError("보존된 경로 생성 실패 형식과 다름")
    message = m["failure"]["message"]
    log = files["errors.txt"].decode()
    if not message or message not in log:
        raise ValueError("오류 발췌와 manifest 불일치")
    elapsed = datetime.fromisoformat(m["updated_at"]) - datetime.fromisoformat(m["created_at"])
    return dict(status=Status.FAILED, error_stage="routes", error_type="route_generation_failed",
                error_message=message, commit_or_version=m["code_revision"],
                checkpoint_id=m["model"], config_hash=m["config_sha256"],
                input_hash=m["input_sha256"], run_timestamp=m["created_at"],
                elapsed_seconds=elapsed.total_seconds(),
                settings={"config": m["config"], "completed_stages": m["completed_stages"],
                          "returncode": execution["returncode"], "category": m["failure"]["category"],
                          "dependencies": m["dependency_versions"]},
                warnings=[line for line in log.splitlines() if line.startswith("[")] +
                         ["오류 로그는 개인 경로를 제외한 발췌. 전략 문장은 경로 근거로 사용하지 않음."]), []
