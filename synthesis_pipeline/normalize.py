"""Offline only. The source manifest pins all portable evidence by SHA-256."""
import hashlib
import json
from datetime import datetime, timezone
from uuid import uuid4

import yaml

from .adapters import aizynthfinder, synthex
from .conditions import FILES, replay
from .contracts import ModelResult, Run, Sources, Status
from .domain_checks import assess, load_assessment
from .input_validation import ROOT, validate_input
from . import bonus_analyses, literature_yields

DATA = ROOT / "data/vortioxetine"
ADAPTERS = {a.ID: a for a in (aizynthfinder, synthex)}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, value):
    data = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
    path.write_bytes(data)
    return sha(data)


def load_model(adapter, archive, repo, data):
    mid = adapter.ID
    prefix = f"data/vortioxetine/raw/{mid}"
    info = dict(model_id=mid, repo_url=repo, source_execution_id=archive.source_execution_id,
                environment={"python": archive.python, "source": archive.environment_source,
                             "runtime": "aizynth-course" if mid == "aizynthfinder" else "synthex/.venv"})
    files, hashes = {}, {}
    try:
        if set(archive.files) != adapter.REQUIRED:
            raise ValueError("원본 목록 누락 또는 미지원 파일")
        for name, item in archive.files.items():
            path = data / "raw" / mid / name
            if not path.is_file() or not path.resolve().is_relative_to(data.resolve()):
                raise ValueError(f"원본 없음 또는 범위 밖 경로 {name}")
            buf = path.read_bytes()
            if not buf or sha(buf) != item.sha256:
                raise ValueError(f"원본 SHA-256 불일치 {name}")
            files[name], hashes[name] = buf, item.sha256
        attrs, routes = adapter.load(files, hashes, prefix)
        if archive.status != attrs["status"]:
            raise ValueError("보관 상태와 파싱 결과 불일치")
        if mid == "synthex" and json.loads(files["manifest.json"])["run_id"] != archive.source_execution_id:
            raise ValueError("SynTHeX 실행 식별자 불일치")
        paths = {f"{prefix}/{name}": h for name, h in hashes.items()}
        result = ModelResult(**info, **attrs, verified=True, raw_output_paths=list(paths),
                             file_hashes=paths, route_count=len(routes),
                             solved_count=sum(r.is_solved for r in routes))
        return result, routes, files
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, yaml.YAMLError) as exc:
        return ModelResult(**info, status=Status.FAILED, error_stage="source_validation",
                           error_type="unverified_source", error_message=str(exc) or type(exc).__name__,
                           raw_output_paths=[f"{prefix}/{n}" for n in sorted(adapter.REQUIRED)]), [], {}


def select(routes):
    solved = [r for r in routes if r.is_solved and all(p.in_stock for p in r.starting_materials)]
    best = min(solved, key=lambda r: (len(r.steps), r.rank_within_model, r.route_id), default=None)
    return best.route_id if best else None


def prepare(*, data=DATA, results=ROOT / "results", build_context=False, **request):
    target = validate_input(**request)
    literature = literature_yields.load_literature(data) if build_context else None
    bonus = bonus_analyses.load_bonus(data / "bonus", target) if build_context else None
    raw_manifest = (data / "source_manifest.json").read_bytes()
    sources = Sources.model_validate_json(raw_manifest)
    if set(sources.models) != set(ADAPTERS):
        raise ValueError("보관 모델 식별자 불일치")
    configs = yaml.safe_load((ROOT / "config/models.example.yaml").read_text("utf-8"))
    now = datetime.now(timezone.utc)
    run_id = now.strftime("%Y%m%dT%H%M%SZ_") + uuid4().hex[:12]
    out = results / run_id
    out.mkdir(parents=True, exist_ok=False)
    models, routes, files = [], [], {}
    condition_path = data / "condition_manifest.json"
    condition_manifest = condition_path.read_bytes() if condition_path.is_file() else b""
    conditions, shared = [], {}
    az_raw = None
    for mid, cfg in configs.items():
        if mid in ADAPTERS:
            result, items, originals = load_model(ADAPTERS[mid], sources.models[mid], cfg["repo_url"], data)
            routes.extend(items)
            if mid == "aizynthfinder":
                az_raw = originals.get(aizynthfinder.OUTPUT)
            for name, buf in originals.items():
                relative = f"raw/{mid}/{name}"
                path = out / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(buf)
                files[relative] = sha(buf)
        else:
            result = ModelResult(model_id=mid, repo_url=cfg["repo_url"], status=Status.SKIPPED,
                                 settings=cfg, warnings=["경로·조건 검증 단계에서는 수율 모델 미실행."])
        models.append(result)
    route = next((r for r in routes if r.route_id == select(routes)), None)
    for index, old in enumerate(models):
        mid = old.model_id
        if mid not in FILES:
            continue
        result, items, evidence = replay(mid, old.repo_url, data, condition_manifest, route, az_raw, sha)
        models[index] = result
        conditions.extend(items)
        for name, buf in evidence.items():
            if "/" not in name:
                shared[name] = buf
                continue
            relative = f"raw/{name}"
            path = out / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(buf)
            files[relative] = sha(buf)
    audit_hash = None
    ready = build_context and route is not None and not any(
        m.error_type == "unverified_source" for m in models)
    if ready:
        assessment, audit_hash = load_assessment(data)
        shared.update(assessment)
        shared[literature_yields.FILENAME] = literature
        archive, _, _ = bonus
        shared.update({path.removeprefix("evidence/"): buf for path, buf in archive.items()})
        models, yields = assess(models, route.steps[0], json.loads(shared["reaction.json"]),
                                json.loads(assessment["yield_scope.json"]))
    for name, buf in shared.items():
        path = out / "evidence" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(buf)
        files[f"evidence/{name}"] = sha(buf)
    files["input.json"] = write_json(out / "input.json", target)
    norm = out / "normalized"
    norm.mkdir()
    outputs = {
        "conditions": [c.model_dump(mode="json") for c in conditions],
        "routes": [r.model_dump(mode="json") for r in routes],
        "reactions": [s.model_dump(mode="json") for r in routes for s in r.steps],
        "failures": [m.model_dump(mode="json") for m in models
                     if m.status in (Status.FAILED, Status.PARTIAL, Status.NO_ROUTE)],
    }
    if ready:
        outputs["yields"] = yields
    for key, value in outputs.items():
        files[f"normalized/{key}.json"] = write_json(norm / f"{key}.json", value)
    if ready:
        from .build_context import build
        context = build(out, target, route, outputs, models, files, bonus)
        files["report_context.json"] = write_json(out / "report_context.json", context)
    run = Run(run_id=run_id, phase="B-2" if ready else "B-1", assessment_manifest_sha256=audit_hash,
              condition_manifest_sha256=sha(condition_manifest) if condition_manifest else None,
              created_at=now.isoformat(), input_hash=files["input.json"],
              source_manifest_sha256=sha(raw_manifest), models=models, artifacts=files,
              source_execution_ids=[m.source_execution_id for m in models if m.verified],
              selected_route_id=select(routes))
    write_json(out / "run_manifest.json", run.model_dump(mode="json"))
    return run
