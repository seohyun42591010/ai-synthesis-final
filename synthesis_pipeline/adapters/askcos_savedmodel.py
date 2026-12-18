"""Compatibility worker for a legacy TF SavedModel with unrestorable optimizer slots."""
import json
from pathlib import Path
import sys
import time
from datetime import datetime, timezone
import hashlib


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def serving_model(model_dir):
    # Restore the exported graph and original variables. Never rebuild network layers.
    import tensorflow as tf
    graph = tf.Graph()
    session = tf.compat.v1.Session(graph=graph)
    with graph.as_default():
        meta = tf.compat.v1.saved_model.load(session, ["serve"], str(model_dir))
    signature = meta.signature_def["serving_default"]
    inputs = {key: graph.get_tensor_by_name(val.name) for key, val in signature.inputs.items()}
    outputs = {key: graph.get_tensor_by_name(val.name) for key, val in signature.outputs.items()}

    def serve(**kwargs):
        if kwargs.keys() != inputs.keys():
            raise ValueError("SavedModel input signature mismatch")
        feed = {inputs[key]: value.numpy() for key, value in kwargs.items()}
        return {k: tf.convert_to_tensor(v) for k, v in session.run(outputs, feed_dict=feed).items()}

    return session, serve


def main():
    sys.path.insert(0, str(Path.cwd()))
    from app.v2.api.deps import ModelType, get_stage_dirs, get_fp_config, get_fp_model
    from app.v2.api.endpoints import recommend, RecommendConditionRequest
    from app.v2.services import recommender

    base = Path(__file__).resolve().parents[2] / "data/vortioxetine/conditions"
    folder = base / "askcos"
    info = json.loads((folder / "execution.json").read_bytes())
    if info.get("error") != "AttributeError: '_UserObject' object has no attribute 'add_slot'":
        raise ValueError("Only valid for pre-inference optimizer restoration failure")
    for root, entries in [(folder, info["files"]), (Path.cwd(), info["checkpoint_sha256"]),
                          (Path.cwd(), info["code_sha256"])]:
        for path, expected in entries.items():
            if digest(root / path) != expected:
                raise ValueError("Source hash mismatch")
    request = RecommendConditionRequest(**json.loads((folder / "input.json").read_bytes()))
    if request.smiles != json.loads((base / "reaction.json").read_bytes())["forward"]:
        raise ValueError("Input mismatch")
    dest = base / "askcos_serving"
    dest.mkdir(exist_ok=False)
    meta = dict(started=datetime.now(timezone.utc).isoformat(), stage="checkpoint_load",
                worker_sha256=digest(Path(__file__)), loader="tf.compat.v1.saved_model.load",
                signature="serving_default", predict_calls=0)
    start = time.monotonic()
    try:
        cfg = get_fp_config(get_stage_dirs(Path("app/resources/models/context/v2")))
        # In this isolated process only. Keep ASKCOS featurization, ranking and endpoint intact.
        recommender.load_model = serving_model
        model = get_fp_model(cfg)
        meta.update(stage="inference", predict_calls=1)
        rows = recommend(ModelType.FP, request, {ModelType.FP.value: model})
        meta["stage"] = "output"
        with (dest / "output.json").open("x", encoding="utf-8") as stream:
            json.dump([r.dict(exclude_unset=True) for r in rows], stream, allow_nan=False)
        meta["output_sha256"] = digest(dest / "output.json")
    except Exception as exc:
        meta["error"] = f"{type(exc).__name__}: {exc}".replace(str(Path.cwd()), "<repo>")[:400]
        raise
    finally:
        meta["elapsed_seconds"] = time.monotonic() - start
        with (dest / "execution.json").open("x", encoding="utf-8") as stream:
            json.dump(meta, stream, indent=2)


if __name__ == "__main__":
    main()
