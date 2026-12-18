"""Only accept the neutral, single-component reference graph."""
from pathlib import Path

import yaml
from rdkit import Chem, rdBase

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = "Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1"
NAMES = ("vortioxetine", "보티옥세틴")
CID = 9966051


def canonical(smiles: str) -> str:
    if not isinstance(smiles, str) or not smiles or any(x.isspace() for x in smiles):
        raise ValueError("단일 SMILES가 필요합니다.")
    params = Chem.SmilesParserParams()
    params.parseName = False
    params.allowCXSMILES = False
    with rdBase.BlockLogs():
        mol = Chem.MolFromSmiles(smiles, params)
    if mol is None:
        raise ValueError("SMILES 파싱 실패")
    for atom in mol.GetAtoms():
        atom.SetAtomMapNum(0)
    return Chem.MolToSmiles(mol, isomericSmiles=True)


def validate_input(target=None, smiles=None, cid=None, form="free_base"):
    cfg = yaml.safe_load((ROOT / "config/target_vortioxetine.yaml").read_text("utf-8"))
    expected = canonical(REFERENCE)
    if (cfg["name"].lower(), cfg["name_ko"]) != NAMES or cfg["pubchem_cid"] != CID or (
        cfg["form"] != "free_base" or canonical(cfg["smiles"]) != expected
    ):
        raise ValueError("고정 대상 설정 불일치")
    if target is None and smiles is None and cid is None:
        raise ValueError("이름, CID 또는 SMILES가 필요합니다.")
    if ((target is not None and target.casefold() not in NAMES)
            or (cid is not None and cid != CID) or form != "free_base"
            or (smiles is not None and canonical(smiles) != expected)):
        raise ValueError("지원 범위 밖입니다. 보티옥세틴 유리염기만 허용합니다.")
    return {**cfg, "input_smiles": smiles, "canonical_smiles": expected,
            "provided_name": target, "provided_cid": cid,
            "structure_source": "fixed_config" if smiles is None else "user",
            "rdkit_version": rdBase.rdkitVersion}
