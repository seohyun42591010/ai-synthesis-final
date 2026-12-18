"""B-1 binds condition evidence to a single verified, mapped AiZynthFinder step."""
import json

from rdkit import Chem, rdBase

from .input_validation import canonical, validate_input


def _mapped_graph(smi):
    mol = Chem.MolFromSmiles(smi)
    if mol is None:
        raise ValueError("매핑 SMILES 파싱 실패")
    atoms = {a.GetAtomMapNum(): a.GetSymbol() for a in mol.GetAtoms()}
    if 0 in atoms or len(atoms) != mol.GetNumAtoms():
        raise ValueError("원자 매핑 누락 또는 중복")
    edges = {tuple(sorted((b.GetBeginAtom().GetAtomMapNum(), b.GetEndAtom().GetAtomMapNum()))):
             b.GetBondType() for b in mol.GetBonds()}
    return mol, atoms, edges


def _match_maps(mol, smarts):
    matches = mol.GetSubstructMatches(Chem.MolFromSmarts(smarts))
    if len(matches) != 1:
        raise ValueError("대상 작용기 식별 실패")
    return tuple(mol.GetAtomWithIdx(i).GetAtomMapNum() for i in matches[0])


def bond_changes(retro):
    """Identify the three relevant single bonds by local structure, in forward order."""
    product, precursors = retro.split(">>")
    start, before, old = _mapped_graph(precursors)
    end, after, new = _mapped_graph(product)
    carbon, amino = _match_maps(start, "[c]-[NH2;D1;!R]")
    sulfur, = _match_maps(start, "[SH;D1]")
    ring = "[c]-[N;R]1[CH2][CH2][NH][CH2][CH2]1"
    aryl, nitrogen = _match_maps(start, ring)[:2]
    lost = tuple(sorted((carbon, amino)))
    gained = tuple(sorted((carbon, sulfur)))
    single = Chem.BondType.SINGLE
    if (before != {**after, amino: "N"} or amino in after
            or old.items() - new.items() != {(lost, single)}
            or new.items() - old.items() != {(gained, single)}
            or _match_maps(end, ring)[:2] != (aryl, nitrogen)):
        raise ValueError("대상 순변환 또는 피페라진 연결 결합 불일치")
    return {
        "direction": "forward", "bond_type": "single",
        "removed": {"aryl_c": carbon, "aniline_nh2_n": amino},
        "formed": {"aryl_c": carbon, "thiol_s": sulfur},
        "retained": {"aryl_c": aryl, "piperazine_n": nitrogen},
    }


def reaction_metadata(original, pointer):
    node = original
    for part in pointer.split("/")[1:]:
        node = node[int(part)] if isinstance(node, list) else node[part]
    return node["metadata"]


def validate_step(route, original):
    if route.source_model != "aizynthfinder" or not route.is_solved or len(route.steps) != 1:
        raise ValueError("보존된 1단계 해결 경로 필요")
    step, = route.steps
    retro = reaction_metadata(json.loads(original), step.json_pointer)["mapped_reaction_smiles"]
    product, reagents = retro.split(">>")
    validate_input(smiles=product)
    validate_input(smiles=step.product_smiles)
    expected = sorted(["Cc1ccc(S)c(C)c1", "Nc1ccccc1N1CCNCC1"])
    if (sorted(map(canonical, step.reactants)) != expected
            or sorted(map(canonical, reagents.split("."))) != expected):
        raise ValueError("원본 반응물 구조 불일치")
    changes = bond_changes(retro)
    # Preserve the B-1 capture format and ordering used by offline replay.
    added = sorted(changes["formed"].values())
    removed = sorted(changes["removed"].values())
    return dict(step_id=step.step_id, route_id=route.route_id, rdkit=rdBase.rdkitVersion,
                source=step.provenance_raw_path, pointer=step.json_pointer,
                mapped_retro=retro, forward=step.reaction_smiles_forward,
                added_cs=added, removed_cn=removed, atom_balance="not_checked")
