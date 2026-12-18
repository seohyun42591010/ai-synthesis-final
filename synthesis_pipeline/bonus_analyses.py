"""Validate and archive the three saved chemistry analyses without running them."""
import csv
from hashlib import sha256
from io import BytesIO, StringIO
import json
from math import dist, isclose, isfinite
from pathlib import PurePosixPath
import re

from PIL import Image
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors


PREFIX = "evidence/bonus"
DS_STEM = "vortioxetine_pm7_optimized"
FIGURES = {
    "ball_and_stick": ("볼 앤 스틱 구조", "결합 연결과 고리 배치", None),
    "space_filling": ("CPK 공간 채움 구조", "원자의 공간 점유와 치환기 배치", None),
    "bond_distance": ("C–S 결합 길이", "두 C–S 결합 중 하나의 직접 측정", "C-S_bond_length"),
    "bond_angle": ("C–S–C 결합각", "황 중심의 결합각 측정", "C-S-C_angle"),
    "dihedral_angle": ("C–S 주변 이면각", "방향족 고리와 황 주변의 비틀림 측정", "dihedral"),
    "nonbonded_distance": ("S6···N13 비결합 거리", "황과 인접 피페라진 질소 사이 거리 측정",
                           "S···N_nonbonded_distance"),
}
MOPAC_RUNS = ("primary", "repeat")
LIMITATIONS = {
    "mopac": "진공의 단일 PM7 최적화 구조에 적용한다. 반응 에너지·활성화에너지·수율은 이 분석 범위 밖이다.",
    "epi_suite": "유리염기 모델의 스크리닝 예측이다. 물성값과 합성 조건은 별개이며 용해도는 모델별로 인용한다.",
    "discovery_studio": "동일 PM7 좌표의 프로그램 간 대조다. 단일 생성물 구조에서 반응 입체장애·전이상태·활성화에너지·수율을 확정할 수 없다.",
}
EXECUTION = {
    "mopac": tuple(f"{side}/execution.json" for side in MOPAC_RUNS),
    "epi_suite": ("execution.json",),
    "discovery_studio": ("execution.json",),
}
REQUIRED = {
    "mopac": {"optimized.xyz", *(f"{side}/vortioxetine.{ext}" for side in MOPAC_RUNS
                                for ext in ("out", "arc", "mop"))},
    "epi_suite": {"input.json", "raw_output.txt", "repeat_output.csv"},
    "discovery_studio": {f"{DS_STEM}.{ext}" for ext in ("sd", "sdf", "dsv")}
                        | {f"{DS_STEM}_{name}.png" for name in FIGURES},
}
EPI_FIELDS = {
    "melting_point": "Predicted Melting Point",
    "boiling_point": "Predicted Boiling Point",
    "vapor_pressure": "Predicted Vapor Pressure (mmHg at 25 °C)",
    "subcooled_vapor_pressure": "Predicted Sub-cooled Vapor Pressure (mmHg at 25 °C)",
    "log_kow": "Predicted Log Kow",
    "water_solubility_wskowwin": "Predicted Water Solubility, WSKow (mg/L)",
    "water_solubility_waternt": "Predicted Water Solubility, WaterNT (mg/L)",
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def numeric(value):
    check(type(value) in (int, float) and isfinite(value), f"invalid numeric value {value!r}")
    return value


def verified_files(folder, required):
    def read(name):
        path = folder / name
        check(path.resolve().is_relative_to(folder.resolve()), f"unsafe evidence path {name}")
        return path.read_bytes()

    manifest = read("SHA256SUMS.txt")
    files = {}
    for line in manifest.decode("utf-8-sig").splitlines():
        match = re.fullmatch(r"([0-9a-fA-F]{64})\s+([A-Za-z0-9_./\\-]+)", line)
        check(match, f"invalid SHA256SUMS.txt row: {line!r}")
        digest, name = match.groups()
        name = name.replace("\\", "/")
        path = PurePosixPath(name)
        check(not path.is_absolute() and ".." not in path.parts and path.as_posix() == name
              and name not in files and name != "SHA256SUMS.txt", f"invalid evidence path {name}")
        buf = read(name)
        check(buf and sha256(buf).hexdigest() == digest.lower(), f"SHA-256 mismatch: {name}")
        files[name] = buf
    check(required <= files.keys(), f"missing checksum entries: {sorted(required - files.keys())}")
    return {**files, "SHA256SUMS.txt": manifest}


def identity(record, target, cid_key, charge_key):
    mol = Chem.MolFromSmiles(record["smiles"])
    check(mol is not None and Chem.MolToSmiles(mol) == target["canonical_smiles"]
          and record[cid_key] == target["pubchem_cid"] and target["form"] == "free_base"
          and type(record[charge_key]) is int and record[charge_key] == Chem.GetFormalCharge(mol)
          and record["formula"] == rdMolDescriptors.CalcMolFormula(mol),
          "target molecule mismatch")


def validate_mopac(result, executions, files, target):
    identity(result["structure"], target, "cid", "charge_e")
    check(result["method"] == "PM7" and result["phase"] == "vacuum"
          and all(result["optimization"][key] is True for key in ("converged", "scf_converged")),
          "invalid archived PM7 optimization status")
    for key in ("heat_of_formation_kcal_mol", "heat_of_formation_kj_mol",
                "gradient_norm_kcal_mol_angstrom", "dipole_debye", "homo_eV", "lumo_eV"):
        numeric(result["values"][key])
    for side, run in zip(MOPAC_RUNS, executions, strict=True):
        check(run["exit_code"] == 0 and run["mopac_version"] == result["mopac_version"]
              and run["input_sha256"] == sha256(files[f"{side}/vortioxetine.mop"]).hexdigest(),
              f"invalid MOPAC execution record: {side}")
        if side == "primary" or run["initial_structure"] is not None:
            identity(run["initial_structure"], target, "cid", "charge_e")
        for extension, label, keys in (
            ("out", "FINAL HEAT OF FORMATION", ("heat_of_formation_kcal_mol", "heat_of_formation_kj_mol")),
            ("out", "GRADIENT NORM", ("gradient_norm_kcal_mol_angstrom",)),
            ("out", "HOMO LUMO ENERGIES (EV)", ("homo_eV", "lumo_eV")),
            ("arc", "DIPOLE", ("dipole_debye",)),
        ):
            raw = files[f"{side}/vortioxetine.{extension}"].decode("utf-8-sig")
            match = re.search(r"^\s*" + re.escape(label) + r"[^\S\n]*=([^\n]+)", raw, re.M)
            check(match, f"missing MOPAC output field {side}/{label}")
            values = re.findall(r"[-+]?\d+\.\d+", match[1])
            check([float(v) for v in values[:len(keys)]] == [result["values"][k] for k in keys],
                  f"MOPAC result/output mismatch: {side}/{label}")
    geometry = result["optimized_geometry"]
    xyz = files["optimized.xyz"].decode().splitlines()
    atoms = geometry["atoms"]
    check(geometry["path"] == "optimized.xyz" and geometry["unit"] == "angstrom"
          and int(xyz[0]) == len(atoms) == len(xyz[2:]) == result["structure"]["atom_count"],
          "invalid optimized geometry")
    for line, atom in zip(xyz[2:], atoms, strict=True):
        symbol, *coords = line.split()
        check(atom["element"] == symbol and len(coords) == len(atom["xyz"]) == 3
              and all(isclose(float(a), numeric(b), abs_tol=5.1e-10)
                      for a, b in zip(coords, atom["xyz"])), "XYZ coordinates mismatch")
    check(all(result["repeat"][k] is True for k in
              ("same_input_sha256", "same_values_at_printed_precision",
               "same_coordinates_at_printed_precision")), "MOPAC repeat verification missing")


def validate_epi(result, run, files, target):
    identity(result["target"], target, "pubchem_cid", "charge")
    identity(json.loads(files["input.json"].decode("utf-8-sig")), target, "pubchem_cid", "charge")
    check(result["source"]["result_status"] == run["first_run"]["status"] == "success"
          and run["second_run"]["key_numeric_fields_match"] is True
          and result["source"]["version"] == run["application_version"], "invalid EPI execution record")
    check(result["interpretation"]["screening_level_prediction_only"] is True
          and result["interpretation"]["waternt_summary_display_note"], "EPI interpretation missing")
    for name in ("raw_output.txt", "repeat_output.csv"):
        row, = csv.DictReader(StringIO(files[name].decode("utf-8-sig")))
        mol = Chem.MolFromSmiles(row["SMILES"])
        check(mol is not None and Chem.MolToSmiles(mol) == target["canonical_smiles"],
              f"CSV target mismatch: {name}")
        for key, column in EPI_FIELDS.items():
            entry = result["predictions"][key]
            check(entry["unit"] and entry["model"] and entry["experimental_value"] is None
                  and numeric(entry["value"]) == float(row[column]),
                  f"EPI JSON/export mismatch: {key} ({name})")


def validate_discovery(result, run, files, target, geometry):
    identity(result["compound"], target, "pubchem_cid", "formal_charge")
    structure = result["structure"]
    check(structure["file"] == run["structure_file"] == f"{DS_STEM}.sdf", "invalid DS structure path")
    for suffix in ("sdf", "sd"):
        block = files[f"{DS_STEM}.{suffix}"].decode("utf-8-sig").split("$$$$", 1)[0]
        mol = Chem.MolFromMolBlock(block, removeHs=False)
        check(mol is not None and Chem.MolToSmiles(Chem.RemoveHs(mol)) == target["canonical_smiles"]
              and mol.GetNumAtoms() == structure["atom_count"] == len(geometry)
              and mol.GetNumBonds() == structure["bond_count"], "DS structure mismatch")
        conf = mol.GetConformer()
        for atom, original in zip(mol.GetAtoms(), geometry, strict=True):
            point = conf.GetAtomPosition(atom.GetIdx())
            check(atom.GetSymbol() == original["element"]
                  and all(abs(a - b) <= 0.000051 for a, b in zip(point, original["xyz"])),
                  "DS structure differs from PM7 coordinate order or values")
    direct = result["discovery_studio_direct"]
    for key in (spec[2] for spec in FIGURES.values() if spec[2]):
        item = direct["measurements"][key]
        numeric(item["value"])
        check(item["unit"] and type(item["displayed_precision"]) is int, f"invalid DS measurement {key}")
    rdkit = result["external_rdkit_calculations"]
    for key in ("C_S_C_angle_degrees", "aromatic_ring_plane_angle_degrees"):
        numeric(rdkit[key])
    for key in ("molecular_volume", "sasa"):
        numeric(rdkit[key]["value"])
        check(rdkit[key]["unit"] and rdkit[key]["method"], f"invalid RDKit method {key}")
    for key in ("C_S_bond_distances_angstrom", "dihedrals_degrees", "S_to_nitrogen_distances_angstrom"):
        check(bool(rdkit[key]), f"missing RDKit measurements: {key}")
        for value in rdkit[key].values():
            numeric(value)
    check(result["comparison"]["same_geometry_source"] is True
          and result["comparison"]["experimental_validation"] is False
          and rdkit["vdw_contact_analysis"]["pairs_excluding_1_2_and_1_3_bonded_atoms"],
          "missing DS cross-check or contact evidence")
    contact = rdkit["S_to_nitrogen_distances_angstrom"]["S6···N13_aryl_bound"]
    item = direct["measurements"]["S···N_nonbonded_distance"]
    check(item["atoms_one_based"] == [6, 13]
          and isclose(contact, dist(conf.GetAtomPosition(5), conf.GetAtomPosition(12)), abs_tol=5e-7)
          and round(contact, item["displayed_precision"]) == item["value"], "DS S6···N13 mismatch")


def load_bonus(root, target):
    """Return a validated snapshot, blocks for the report, and original PNG metadata."""
    archive, analyses, figures = {}, {}, []
    for name, execution_paths in EXECUTION.items():
        try:
            files = verified_files(root / name, REQUIRED[name] |
                                   {"result.json", "README.md", *execution_paths})
            result = json.loads(files["result.json"].decode("utf-8-sig"))
            executions = {p: json.loads(files[p].decode("utf-8-sig")) for p in execution_paths}
            runs = list(executions.values())
            if name == "mopac":
                validate_mopac(result, runs, files, target)
            elif name == "epi_suite":
                validate_epi(result, runs[0], files, target)
            else:
                validate_discovery(result, runs[0], files, target,
                                   analyses["mopac"]["result"]["optimized_geometry"]["atoms"])
                figures = discovery_figures(files, result, runs[0])
            paths = {p: f"{PREFIX}/{name}/{p}" for p in sorted(files)}
            archive.update({paths[p]: files[p] for p in paths})
            analyses[name] = {
                "verified": True, "external_program_rerun": False, "result": result,
                "limitations": LIMITATIONS[name],
                "execution_records": {paths[p]: value for p, value in executions.items()},
                "evidence_paths": list(paths.values()),
            }
            if name == "discovery_studio":
                analyses[name]["bond_length_crosscheck"] = bond_length_crosscheck(result)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError) as exc:
            raise ValueError(f"bonus/{name}: {exc}") from exc
    for name in EXECUTION:
        folder = root / name / "reaction_feasibility"
        files = verified_files(folder, {"result.json", "execution.json", "README.md"})
        result = json.loads(files["result.json"].decode("utf-8-sig"))
        execution = json.loads(files["execution.json"].decode("utf-8-sig"))
        check(result["route_id"] == "az-1" and result["step_id"] == "az-1-s1",
              f"reaction feasibility route mismatch: {name}")
        reactants = ("Cc1ccc(S)c(C)c1", "Nc1ccccc1N1CCNCC1")
        if name == "epi_suite":
            check(result["epi_suite"]["executed"] is True and len(result["materials"]) == 3
                  and [Chem.MolToSmiles(Chem.MolFromSmiles(m["smiles"])) for m in result["materials"]]
                  == [Chem.MolToSmiles(Chem.MolFromSmiles(s)) for s in (*reactants, target["canonical_smiles"])]
                  and len(result["askcos_temperatures"]) == 3, "invalid reactant EPI record")
            for material in result["materials"]:
                for field in ("mp_c", "bp_c"):
                    check(material[field]["kind"] == "predicted" and material[field]["model"] == "MPBPWIN"
                          and -273.15 < numeric(material[field]["value"]) < 2000,
                          f"invalid EPI unit/value: {field}")
            check("phase_comparison.csv" in files and len(list(csv.DictReader(StringIO(
                  files["phase_comparison.csv"].decode("utf-8-sig"))))) == 9,
                  "missing nine phase comparisons")
        elif name == "mopac":
            check(result["mopac_pka"]["status"] == "not_applicable"
                  and result["method"]["hamiltonian"] == "PM7"
                  and len(result["electronic_properties"]) == 2
                  and "pka_references.json" in files, "invalid reactant MOPAC record")
        else:
            check([m["smiles"] for m in result["materials"]] == list(reactants)
                  and len(result["discovery_studio"]["images"]) == 4,
                  "invalid accessibility record")
            for material in result["materials"]:
                mol = Chem.MolFromMolBlock(files[material["sdf"]].decode("utf-8-sig"), removeHs=False)
                check(mol is not None and Chem.MolToSmiles(Chem.RemoveHs(mol)) ==
                      Chem.MolToSmiles(Chem.MolFromSmiles(material["smiles"]))
                      and mol.GetAtomWithIdx(material["rdkit_index_0based"]).GetSymbol() ==
                      ("S" if material["species"] == "thiol" else "C")
                      and material["sdf_atom_1based"] == material["rdkit_index_0based"] + 1
                      and material["reaction_map"] == (6 if material["species"] == "thiol" else 7),
                      "accessibility SDF atom mapping mismatch")
                numeric(material["center_sasa_angstrom2"])
                check(0 <= numeric(material["exposed_fraction"]) <= 1
                      and type(material["atoms_within_4_angstrom"]) is int,
                      "invalid accessibility units")
            for item in result["discovery_studio"]["images"]:
                buf = files[item["path"]]
                with Image.open(BytesIO(buf)) as image:
                    size = list(image.size)
                    image.verify()
                check(size == [item["resolution_px"]["width"], item["resolution_px"]["height"]]
                      and sha256(buf).hexdigest() == item["sha256"], "accessibility image mismatch")
                figures.append(dict(id="ds_rf_" + item["path"].removesuffix(".png"),
                                    path=f"{PREFIX}/{name}/reaction_feasibility/{item['path']}",
                                    title=item["title"], description=item["caption"],
                                    purpose=item["purpose"], size=size, sha256=item["sha256"],
                                    displayed_measurement=None))
        paths = {p: f"{PREFIX}/{name}/reaction_feasibility/{p}" for p in sorted(files)}
        archive.update({paths[p]: files[p] for p in paths})
        analyses[name]["reaction_feasibility"] = {
            "verified": True, "result": result, "execution_record": execution,
            "evidence_paths": list(paths.values()), "external_program_rerun": False,
        }
    return archive, analyses, figures


def bond_length_crosscheck(result):
    item = result["discovery_studio_direct"]["measurements"]["C-S_bond_length"]
    values = result["external_rdkit_calculations"]["C_S_bond_distances_angstrom"]
    rounded = {bond: round(value, item["displayed_precision"]) for bond, value in values.items()}
    return {"rounded_external_angstrom": rounded,
            "matches_displayed_precision": [bond for bond, value in rounded.items() if value == item["value"]],
            "identity_basis": "Numerical comparison at displayed precision. The image has no atom IDs.",
            "source_note": "Use this numerical check for overlap at displayed precision. "
                           "The archived comparison sentence about both bonds is inconsistent with its values.",
            "direct_measurement_count": 1}


def discovery_figures(files, result, execution):
    measurements = result["discovery_studio_direct"]["measurements"]
    figures = []
    for name, (title, purpose, key) in FIGURES.items():
        filename = f"{DS_STEM}_{name}.png"
        buf = files[filename]
        with Image.open(BytesIO(buf)) as image:
            size = list(image.size)
            check(image.format == "PNG" and size == execution["image_validation"]["dimensions_pixels"][name],
                  f"unexpected image format or dimensions: {filename}")
            image.verify()
        with Image.open(BytesIO(buf)) as image:
            image.load()
        figures.append(dict(id=f"ds_{name}", path=f"{PREFIX}/discovery_studio/{filename}",
                            title=title, description=f"사용자가 저장한 Discovery Studio Visualizer 이미지. {purpose}.",
                            purpose=purpose, size=size, sha256=sha256(buf).hexdigest(),
                            displayed_measurement=measurements[key] if key else None))
    return figures
