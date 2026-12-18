"""Validate the two archived MOPAC runs and extract the reported quantities."""
import json
from math import isclose
from pathlib import Path
import re

from rdkit import Chem
from rdkit.Chem import rdDetermineBonds

from run_mopac import INPUT, KEYWORDS, SMILES, digest

ROOT = Path(__file__).resolve().parent
NUMBER = r"(-?\d+\.\d+)"


def extract(pattern, raw):
    match = re.search(pattern, raw, re.MULTILINE)
    if not match:
        raise ValueError(f"Output field missing: {pattern}")
    return tuple(map(float, match.groups()))


def run_results(folder, initial):
    out = (folder / "vortioxetine.out").read_text("ascii")
    arc = (folder / "vortioxetine.arc").read_text("ascii")
    aux = (folder / "vortioxetine.aux").read_text("ascii")
    meta = json.loads((folder / "execution.json").read_bytes())
    if (meta["exit_code"] != 0 or meta["keywords"] != KEYWORDS
            or digest(folder / INPUT) != meta["input_sha256"]
            or KEYWORDS not in out or "METHOD=PM7" not in aux
            or "Empirical Formula: C18 H22 N2 S  =    43 atoms" not in arc):
        raise ValueError("Input, method, formula or process status mismatch")
    markers = ["HERBERTS TEST WAS SATISFIED IN BFGS", "SCF FIELD WAS ACHIEVED", "JOB ENDED NORMALLY"]
    if not all(marker in out for marker in markers):
        raise ValueError("Optimization or SCF did not complete normally")
    heat, heat_kj = extract(r"FINAL HEAT OF FORMATION\s*=\s*"+NUMBER+r" KCAL/MOL\s*=\s*"+NUMBER+r" KJ/MOL", out)
    grad, = extract(r"^\s*GRADIENT NORM\s*=\s*"+NUMBER, out)
    if grad >= 0.5:
        raise ValueError("Gradient norm above requested convergence threshold")
    homo, lumo = extract(r"HOMO LUMO ENERGIES \(EV\)\s*=\s*"+NUMBER+r"\s+"+NUMBER, out)
    dipole, = extract(r"^\s*DIPOLE\s*=\s*"+NUMBER+r" DEBYE", arc)
    summary = aux.split("Final SCF results", 1)[1]
    aux_fields = {"HEAT_OF_FORMATION:KCAL/MOL": (heat, 0.00005),
                  "GRADIENT_NORM:KCAL/MOL/ANGSTROM": (grad, 0.000005),
                  "DIPOLE:DEBYE": (dipole, 0.000005)}
    for key, (value, tolerance) in aux_fields.items():
        match = re.search(re.escape(key) + r"=([+\-\d.D]+)", summary)
        if match is None or not isclose(float(match[1].replace("D", "E")), value, abs_tol=tolerance):
            raise ValueError(f"Final AUX scalar mismatch: {key}")
    final = out.rsplit("CARTESIAN COORDINATES", 1)[1].lstrip().splitlines()
    symbols = [atom.GetSymbol() for atom in initial.GetAtoms()]
    positions = []
    for index, symbol in enumerate(symbols, 1):
        fields = final[index - 1].split()
        if len(fields) != 5 or fields[:2] != [str(index), symbol]:
            raise ValueError(f"Unexpected Cartesian output row {index}")
        positions.append((symbol, *fields[2:]))
    arc_rows = arc.split("FINAL GEOMETRY OBTAINED", 1)[1].splitlines()[4:47]
    arc_atoms = [row.split() for row in arc_rows]
    if [row[0] for row in arc_atoms] != symbols or any(
        abs(float(p) - float(q)) > 5.1e-9
        for pos, row in zip(positions, arc_atoms, strict=True)
        for p, q in zip(pos[1:], row[1:6:2], strict=True)
    ):
        raise ValueError("Final OUT and ARC Cartesian coordinates disagree")
    xyz = "\n".join(["43", "Vortioxetine free base | MOPAC PM7 | angstrom",
                     *(" ".join(row) for row in positions), ""])
    inferred = Chem.MolFromXYZBlock(xyz)
    rdDetermineBonds.DetermineConnectivity(inferred)
    if bond_pairs(inferred) != bond_pairs(initial):
        raise ValueError("Final geometry connectivity mismatch")
    coordinates = [{"element": s, "xyz": list(map(float, coords))} for s, *coords in positions]
    values = {"heat_of_formation_kcal_mol": heat, "heat_of_formation_kj_mol": heat_kj,
              "gradient_norm_kcal_mol_angstrom": grad, "dipole_debye": dipole, "homo_eV": homo, "lumo_eV": lumo}
    return meta, values, coordinates, xyz


def bond_pairs(mol):
    return {frozenset((b.GetBeginAtomIdx(), b.GetEndAtomIdx())) for b in mol.GetBonds()}


def main():
    primary, repeat = ROOT / "primary", ROOT / "repeat"
    initial = next(iter(Chem.SDMolSupplier(str(primary / "initial.sdf"), removeHs=False)))
    if (initial is None or initial.GetNumAtoms() != 43 or Chem.GetFormalCharge(initial) != 0
            or Chem.MolToSmiles(Chem.RemoveHs(initial)) != SMILES):
        raise ValueError("Initial SDF structure mismatch")
    first, values, coordinates, xyz = run_results(primary, initial)
    second, repeat_values, repeat_coords, _ = run_results(repeat, initial)
    if first["input_sha256"] != second["input_sha256"] or first["mopac_version"] != second["mopac_version"]:
        raise ValueError("Repeat input or executable version mismatch")
    if values != repeat_values or coordinates != repeat_coords:
        raise ValueError("Repeat values or coordinates differ at printed precision")
    (ROOT / "optimized.xyz").write_text(xyz, encoding="ascii")
    result = {
        "method": "PM7", "phase": "vacuum", "mopac_version": first["mopac_version"],
        "structure": first["initial_structure"],
        "optimization": {"converged": True, "algorithm": "BFGS", "scf_converged": True,
                         "gradient_threshold_kcal_mol_angstrom": 0.5,
                         "vibrational_analysis_performed": False},
        "values": values,
        "property_sources": {"dipole_debye": "primary/vortioxetine.arc", "other": "primary/vortioxetine.out"},
        "optimized_geometry": {"unit": "angstrom", "source": "primary/vortioxetine.out",
                               "path": "optimized.xyz", "atoms": coordinates},
        "repeat": {"same_input_sha256": True, "same_values_at_printed_precision": True,
                   "same_coordinates_at_printed_precision": True},
    }
    (ROOT / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(values))


if __name__ == "__main__":
    main()
