"""Optional local binding. No model imports, launches, downloads or API calls."""
import os
from pathlib import Path

import yaml

from ..input_validation import ROOT, validate_input
from . import aizynthfinder, synthex


def describe_connection(model_id: str, output: Path, env=None):
    """Resolve an argv list for inspection only. Credentials are never read here."""
    if model_id not in (aizynthfinder.ID, synthex.ID):
        raise ValueError("묶음 A에서 연결할 수 없는 모델")
    env = os.environ if env is None else env
    cfg = yaml.safe_load((ROOT / "config/models.example.yaml").read_text("utf-8"))[model_id]

    def resolve(key):
        value = env.get(cfg[key])
        if not value:
            raise ValueError(f"환경변수 미설정 {cfg[key]}")
        return (ROOT / value).resolve(strict=True)

    root = resolve("root_env")
    if not root.is_dir() or output.exists():
        raise ValueError("저장소와 새 출력 경로를 확인하세요.")
    target = ROOT / "data/vortioxetine/raw/aizynthfinder/target.smi"
    smiles = target.read_text("utf-8").strip()
    validate_input(smiles=smiles)
    if model_id == synthex.ID:
        exe = resolve("executable_env")
        solar = yaml.safe_load((root / cfg["config"]).read_text("utf-8"))
        if solar["completion"]["enabled"] is not False or solar["llm"]["model"] != "solar-pro4":
            raise ValueError("Solar 설정 불일치 또는 자동 경로 보완 활성화")
        cwd, argv = synthex.connection(root, exe, smiles, output)
    else:
        exe = resolve("python_env")
        config = ROOT / cfg["config"]
        settings = yaml.safe_load(config.read_text("utf-8"))
        for section in ("expansion", "filter", "stock"):
            for entries in settings[section].values():
                for key in ("model", "template", "path"):
                    if key in entries and not (root / entries[key]).is_file():
                        raise FileNotFoundError(entries[key])
        cwd, argv = aizynthfinder.connection(root, exe, config, target, output)
    if not exe.is_file():
        raise FileNotFoundError(exe)
    return {"cwd": cwd, "argv": argv, "shell": False}
