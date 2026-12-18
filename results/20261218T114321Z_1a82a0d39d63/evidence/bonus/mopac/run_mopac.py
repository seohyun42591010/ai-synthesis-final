"""Prepare and run a neutral vortioxetine PM7 optimization."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

from rdkit import Chem, rdBase
from rdkit.Chem import AllChem, rdMolDescriptors

SMILES = "Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1"
SEED = 9966051
KEYWORDS = "PM7 XYZ CHARGE=0 SINGLET GNORM=0.5 AUX"
INPUT = "vortioxetine.mop"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def prepare(out):
    mol = Chem.AddHs(Chem.MolFromSmiles(SMILES))
    formula = rdMolDescriptors.CalcMolFormula(mol)
    symbols = [atom.GetSymbol() for atom in mol.GetAtoms()]
    if (len(Chem.GetMolFrags(mol)) != 1 or Chem.GetFormalCharge(mol) != 0
            or formula != "C18H22N2S" or len(symbols) != 43):
        raise ValueError("Unexpected formula, charge or atom count")
    params = AllChem.ETKDGv3()
    params.randomSeed = SEED
    params.numThreads = 1
    if AllChem.EmbedMolecule(mol, params) != 0:
        raise ValueError("ETKDGv3 embedding failed")
    if AllChem.MMFFOptimizeMolecule(mol, mmffVariant="MMFF94", maxIters=1000) != 0:
        raise ValueError("MMFF94 did not converge")
    mol.SetProp("_Name", "Vortioxetine free base - ETKDGv3/MMFF94")
    with Chem.SDWriter(str(out / "initial.sdf")) as writer:
        writer.write(mol)
    restored = next(iter(Chem.SDMolSupplier(str(out / "initial.sdf"), removeHs=False)))
    if restored is None or Chem.MolToSmiles(Chem.RemoveHs(restored)) != SMILES:
        raise ValueError("Initial SDF structure mismatch")
    coords = mol.GetConformer().GetPositions()
    xyz = [f"{s:2} {x: .10f} {y: .10f} {z: .10f}" for s, (x, y, z) in zip(symbols, coords, strict=True)]
    rows = [f"{s:2} {x: .10f} 1 {y: .10f} 1 {z: .10f} 1"
            for s, (x, y, z) in zip(symbols, coords, strict=True)]
    (out / "initial.xyz").write_text("\n".join([str(len(xyz)), "ETKDGv3/MMFF94; angstrom", *xyz, ""]),
                                    encoding="ascii")
    (out / INPUT).write_text("\n".join([KEYWORDS, "Vortioxetine free base (CID 9966051)",
                                       "ETKDGv3/MMFF94 starting geometry", *rows, "", ""]), encoding="ascii")
    return {"smiles": SMILES, "cid": 9966051, "formula": formula, "charge_e": 0,
            "atom_count": len(symbols), "explicit_hydrogens": symbols.count("H"), "multiplicity": 1,
            "embedding": "ETKDGv3", "random_seed": SEED, "conformer_count": 1,
            "preoptimization": "MMFF94", "mmff_max_iterations": 1000, "mmff_converged": True}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--mopac", default="mopac")
    parser.add_argument("--reuse-input", type=Path)
    args = parser.parse_args()
    binary = shutil.which(args.mopac)
    if not binary:
        parser.error("MOPAC executable unavailable")
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    if args.reuse_input:
        shutil.copyfile(args.reuse_input, out / INPUT)
        structure = None
    else:
        structure = prepare(out)
    version = subprocess.check_output([binary, "--version"], text=True).strip()
    environment = {**os.environ, "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
    argv = [binary, INPUT]
    with (out / "console.txt").open("wb") as log:
        log.write(("Version: " + version + "\nCommand: " + subprocess.list2cmdline(argv) + "\n").encode())
        log.flush()
        run = subprocess.run(argv, cwd=out, env=environment, stdout=log, stderr=subprocess.STDOUT)
        log.write(f"\nReturn code: {run.returncode}\n".encode())
    metadata = {"mopac_version": version, "mopac_executable_sha256": digest(Path(binary)),
                "argv": argv, "working_directory": out.name, "keywords": (out / INPUT).read_text().splitlines()[0],
                "input_sha256": digest(out / INPUT), "exit_code": run.returncode,
                "thread_limits": {k: environment[k] for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS")},
                "platform": platform.platform(), "python": platform.python_version(),
                "rdkit": rdBase.rdkitVersion, "initial_structure": structure}
    (out / "execution.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    sys.exit(run.returncode)


if __name__ == "__main__":
    main()
