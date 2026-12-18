"""Worker for the existing context_recommender v2 FP environment only."""
import json
import sys
from dataclasses import asdict
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path.cwd()))
    from app.v2.api.deps import ModelType, get_stage_dirs, get_fp_config, get_fp_model
    from app.v2.api.endpoints import recommend, RecommendConditionRequest

    folder = Path(sys.argv[1])
    config = get_fp_config(get_stage_dirs(Path("app/resources/models/context/v2")))
    if sys.argv[2] == "inspect":
        (folder / "fp.json").write_text(json.dumps(asdict(config), default=lambda p: p.as_posix()),
                                        encoding="utf-8")
    elif sys.argv[2] == "predict":
        request = RecommendConditionRequest(**json.loads((folder / "input.json").read_bytes()))
        rows = recommend(ModelType.FP, request, {ModelType.FP.value: get_fp_model(config)})
        with (folder / "output.json").open("x", encoding="utf-8") as stream:
            json.dump([r.dict(exclude_unset=True) for r in rows], stream, allow_nan=False)
