"""Read-only source audit. Run in drfp/.venv, independently of the report pipeline."""
import csv
import hashlib
import json
from collections import Counter
from importlib.metadata import distributions
from pathlib import Path

from openpyxl import load_workbook
from rdkit import Chem, rdBase

BASE = Path(__file__).resolve().parents[2]
Y = BASE / "rxn_yields/rxn_yields-master"
D = BASE / "drfp"
CK = Y / "trained_models/buchwald_hartwig/FullCV_01_split_2768/checkpoint-1730-epoch-10"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def environment(path, names):
    packages = {p.name.lower(): p.version for p in distributions(path=[str(path/"Lib/site-packages")])}
    version = next(line.split("=")[1].strip() for line in
                   (path / "pyvenv.cfg").read_text().splitlines()
                   if line.split("=")[0].strip() in ("version_info", "version"))
    return {"python": version, **{name: packages.get(name) for name in names}}


def profile_bh(path):
    wb = load_workbook(path, read_only=True, data_only=True)
    rows = wb["FullCV_01"].values
    columns = next(rows)
    data = [dict(zip(columns, row)) for row in rows if row[columns.index("Output")] is not None]
    wb.close()
    def profile(part):
        return dict(rows=len(part), unique={k: len({r[k] for r in part})
                    for k in ("Aryl halide", "Ligand", "Base", "Additive")})
    return {"sheet": "FullCV_01", "all": profile(data),
            "yieldbert_train_by_script": profile(data[:2768-1]),
            "yieldbert_test_by_script": profile(data[2768-1:])}


def profile_az(path):
    with path.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    # Net bond count changes are diagnostics, not reaction labels.
    queries = [Chem.MolFromSmarts(s) for s in ("[c]-[#7]", "[c]-[#16]", "[c]-[Cl,Br,I]")]
    def counts(s):
        m = Chem.MolFromSmiles(s)
        return [len(m.GetSubstructMatches(q)) for q in queries] if m else None
    diff = Counter()
    with rdBase.BlockLogs():
        for r in rows:
            a, b = counts(r["reactant_smiles"]), counts(r["product_smiles"])
            if a and b:
                diff.update([tuple(y-x for x, y in zip(a, b))])
    return dict(rows=len(rows), parseable=sum(diff.values()),
                aryl_CN_increase_and_halide_decrease=sum(n for (cn, cs, hal), n in diff.items()
                                                        if cn > 0 and hal < 0),
                aryl_CS_increase=sum(n for (cn, cs, hal), n in diff.items() if cs > 0))


def inspect():
    bh = Y / "data/Buchwald-Hartwig/Dreher_and_Doyle_input_data.xlsx"
    bh_d = D / "data/Dreher_and_Doyle_input_data.xlsx"
    az = D / "data/az/az_no_rdkit.csv"
    model = D / "models/buchwald-hartwig-xgb-model.json"
    yfiles = [bh, Y/"training_scripts/launch_buchwald_hartwig_training.py",
              Y/"rxn_yields/data.py", Y/"data/uspto/README.md",
              *(CK/n for n in ["pytorch_model.bin", "config.json", "model_args.json",
                                "eval_results.txt", "vocab.txt"])]
    dfiles = [bh_d, az, model, D/"data/az/train_test_idxs.pickle", D/"src/drfp/fingerprint.py",
              D/"scripts/encoding/encode_buchwald_hartwig_reactions.py",
              D/"scripts/encoding/encode_az_reactions.py", D/"scripts/training/yield_prediction_az_rf.py",
              D/"scripts/training/save_bh_yield_pred_model.py"]
    args = json.loads((CK / "model_args.json").read_bytes())
    learner = json.loads(model.read_bytes())["learner"]
    return {
        "yieldbert": {
            "environment": environment(Y/".venv311", ["torch", "transformers", "rxnfp", "rdkit"]),
            "checkpoint": (CK/"pytorch_model.bin").relative_to(Y).as_posix(),
            "families": dict(Counter(p.relative_to(Y/"trained_models").parts[0]
                                     for p in (Y/"trained_models").rglob("pytorch_model.bin"))),
            "settings": {k: args[k] for k in ["regression", "model_type", "manual_seed",
                        "max_seq_length", "num_train_epochs", "train_batch_size", "learning_rate"]},
            "eval_file": {k.strip(): float(v) for k, v in (line.split("=") for line in
                          (CK/"eval_results.txt").read_text().splitlines() if "=" in line)},
            "data": profile_bh(bh),
            "sha256": {p.relative_to(Y).as_posix(): digest(p) for p in yfiles}},
        "drfp_regression": {
            "environment": environment(D/".venv", ["drfp", "xgboost", "rdkit", "scikit-learn"]),
            "checkpoint": model.relative_to(D).as_posix(),
            "settings": {"features": int(learner["learner_model_param"]["num_feature"]),
                         "objective": learner["objective"]["name"],
                         "trees": len(learner["gradient_booster"]["model"]["trees"])},
            "data": profile_bh(bh_d)["all"], "az_csv": profile_az(az),
            "sha256": {p.relative_to(D).as_posix(): digest(p) for p in dfiles}}}


if __name__ == "__main__":
    print(json.dumps(inspect(), indent=2))
