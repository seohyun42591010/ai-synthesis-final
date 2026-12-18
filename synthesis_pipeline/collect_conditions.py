"""Explicit one-shot capture for B-1. Never called by prepare-report."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
from datetime import datetime, timezone

import yaml

from .condition_input import validate_step
from .contracts import Sources
from .input_validation import ROOT
from .normalize import DATA, load_model, select, sha, write_json
from .adapters import aizynthfinder

WORKER = Path(__file__).parent / "adapters/askcos_fp.py"
DEST = DATA / "conditions"


def fingerprint(root, paths):
    result = {}
    for path in paths:
        if not path.is_file() or not path.stat().st_size:
            raise FileNotFoundError(path.relative_to(root).as_posix())
        with path.open("rb") as f:
            result[path.relative_to(root).as_posix()] = hashlib.file_digest(f, "sha256").hexdigest()
    return result


def utc():
    return datetime.now(timezone.utc).isoformat()


def capture(mid, repo, python, rxn):
    repo, python = repo.resolve(), python.resolve()
    folder = DEST / mid
    folder.mkdir()
    meta = dict(started=utc(), attempted=False, stage="preflight", returncode=None)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", HF_HUB_OFFLINE="1",
               TRANSFORMERS_OFFLINE="1", WANDB_DISABLED="true", CUDA_VISIBLE_DEVICES="-1",
               PYTHONUTF8="1", app_V2_DIR="app/resources/models/context/v2")
    env.pop("PYTHONPATH", None)
    cmd = [str(python), "-B", "-X", "utf8"]

    def invoke(args, timeout=90):
        return subprocess.run(args, cwd=repo, shell=False, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=timeout)

    try:
        if not repo.is_dir() or not python.is_file():
            raise ValueError(f"{mid} 저장소 또는 Python 환경 없음")
        git = invoke(["git", "rev-parse", "HEAD"])
        meta["revision"] = git.stdout.decode().strip() if git.returncode == 0 else None
        versions = invoke(cmd + ["-c",
            "import sys, json, importlib.metadata as m; print(json.dumps(dict(python=sys.version.split()[0],"
            " **{k:m.version(k) for k in sys.argv[1:]})))", "rdkit", "numpy",
            *(["tensorflow", "pydantic"] if mid == "askcos" else ["torch", "transformers", "pandas"])])
        meta["environment"] = json.loads(versions.check_returncode() or versions.stdout)
        if mid == "askcos":
            write_json(folder / "input.json", dict(smiles=rxn, reagents=[], n_conditions=3))
            base = cmd + [str(WORKER), str(folder)]
            invoke(base + ["inspect"]).check_returncode()
            cfg = json.loads((folder / "fp.json").read_bytes())
            if (cfg["length"], cfg["radius"]) != (2048, 3):
                raise ValueError("v2 FP 설정 불일치")
            weights = [repo / cfg["reagents_path"], repo / "app/resources/models/context/v2/stage0/reagent_conv_rules.json"]
            for key in ("reagents", "temperature", "reagent_quantity", "reactant_quantity"):
                model = repo / cfg[key + "_model_path"]
                shards = sorted((model / "variables").glob("variables.data-*"))
                if not shards:
                    raise ValueError(f"저장 모델 변수 누락 {key}")
                weights.extend([model / "saved_model.pb", model / "variables/variables.index", *shards])
            code = ["app/v2/api/deps.py", "app/v2/api/endpoints.py", "app/v2/services/recommender.py",
                    "app/v2/services/search.py", "app/v2/services/utils/smiles.py"]
            args = base + ["predict"]
            meta.update(checkpoint="v2/condition/FP", worker_sha256=sha(WORKER.read_bytes()),
                        settings={"fp": cfg, "n_conditions": 3, "device": "cpu"})
        else:
            config = "configs/config_inference_use_uspto.yaml"
            contents = (repo / config).read_bytes()
            cfg = yaml.safe_load(contents)
            if cfg["dataset_args"]["use_temperature"] is not False:
                raise ValueError("예상하지 않은 Parrot 온도 설정")
            (folder / "parrot.yaml").write_bytes(contents)
            (folder / "input.txt").write_bytes((rxn + "\n").encode())
            model = repo / cfg["model_args"]["best_model_dir"]
            weights = [model / n for n in ("pytorch_model.bin", "config.json", "model_args.json",
                       "special_tokens_map.json", "tokenizer_config.json", "vocab.txt")]
            ds = cfg["dataset_args"]
            weights.append(repo / ds["dataset_root"] / (Path(ds["database_fname"]).stem + "_alldata_idx.pkl"))
            code = ["inference.py", "models/utils.py", "models/parrot_model.py",
                    "models/model_layer.py", "preprocess_script/uspto_script/utils.py"]
            invoke(cmd + ["-c", "import inference"]).check_returncode()
            flags = ["--num_workers", "1", "--inference_batch_size", "1", "--gpu", "-1"]
            args = cmd + ["inference.py", "--config_path", config, "--input_path",
                          str(folder / "input.txt"), "--output_path", str(folder / "output.csv"), *flags]
            meta.update(checkpoint=model.name, settings={"config": config, "flags": flags,
                                                        "device": "cpu", "top_k_retained": 3})
        meta["checkpoint_sha256"] = fingerprint(repo, weights)
        meta["code_sha256"] = fingerprint(repo, [repo / f for f in code])
        meta.update(attempted=True, stage="inference", started=utc())
        start = time.monotonic()
        process = invoke(args, timeout=300)
        meta.update(elapsed_seconds=time.monotonic()-start, returncode=process.returncode)
        output = process.stdout.decode("utf-8", errors="replace")
        private = ROOT / "results" / "b1-local"
        private.mkdir(exist_ok=True, parents=True)
        (private / f"{mid}.log").write_bytes(process.stdout)
        meta["local_log_sha256"] = sha(process.stdout)
        if process.returncode:
            raise ValueError(output.strip().splitlines()[-1] if output.strip() else "모델 실행 실패")
        meta["stage"] = "output"
    except (OSError, ValueError, KeyError, subprocess.SubprocessError, yaml.YAMLError) as exc:
        message = str(exc)
        for path in (python, repo, ROOT, Path.home()):
            message = message.replace(str(path), "<local>")
        meta.update(error=message[:500], error_type=type(exc).__name__)
    meta["files"] = fingerprint(folder, sorted(folder.iterdir()))
    write_json(folder / "execution.json", meta)
    print(mid, meta["stage"], meta.get("error", "ok"), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture-once", action="store_true", required=True)
    parser.add_argument("--parrot-python", type=Path, required=True)
    parser.add_argument("--parrot-root", type=Path, default=ROOT.parent / "Parrot")
    parser.add_argument("--askcos-root", type=Path, default=ROOT.parent / "context_recommender")
    parser.add_argument("--askcos-python", type=Path)
    args = parser.parse_args()
    sources = Sources.model_validate_json((DATA / "source_manifest.json").read_bytes())
    cfg = yaml.safe_load((ROOT / "config/models.example.yaml").read_text("utf-8"))
    m, routes, files = load_model(aizynthfinder, sources.models["aizynthfinder"],
                                  cfg["aizynthfinder"]["repo_url"], DATA)
    if not m.verified or m.solved_count != 1:
        parser.error("해결 경로 검증 실패")
    route, = [r for r in routes if r.route_id == select(routes)]
    validation = validate_step(route, files[aizynthfinder.OUTPUT])
    if DEST.exists():
        parser.error("기존 조건 수집 기록이 있어 중단합니다.")
    DEST.mkdir(exist_ok=False)
    write_json(DEST / "reaction.json", validation)
    print("RDKit validated", validation["step_id"], flush=True)
    capture("askcos", args.askcos_root, args.askcos_python or
            args.askcos_root / ".venv/Scripts/python.exe", validation["forward"])
    capture("parrot", args.parrot_root, args.parrot_python, validation["forward"])
    write_json(DEST / "capture.json", {"reaction_sha256": sha((DEST / "reaction.json").read_bytes()),
              "source_sha256": sha(files[aizynthfinder.OUTPUT]),
              "executions": {k: sha((DEST / k / "execution.json").read_bytes())
                             for k in ("askcos", "parrot")}})


if __name__ == "__main__":
    main()
