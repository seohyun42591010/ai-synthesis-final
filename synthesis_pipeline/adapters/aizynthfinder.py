"""Read the saved CLI dataframe and convert retrosynthetic trees to forward steps."""
import json
from pathlib import Path

import yaml

from ..contracts import Precursor, Route, Status, Step
from ..input_validation import canonical, validate_input

ID = "aizynthfinder"
CONFIG = "config-vortioxetine-test.yml"
OUTPUT = "aizynth_routes.json"
REQUIRED = {OUTPUT, CONFIG, "target.smi", "run.log", "SUMMARY.md", "asset-manifest.json"}


def connection(root: Path, python: Path, config: Path, target: Path, output: Path):
    """Return a command specification only. Resolve relative data paths from repo root."""
    return root, [str(python), "-m", "aizynthfinder.interfaces.aizynthcli", "--smiles",
                  str(target.resolve()), "--config", str(config.resolve()), "--policy", "uspto",
                  "--filter", "uspto", "--stocks", "zinc", "--output", str(output.resolve())]


def parse_tree(tree, index, stock, raw_path):
    route_id = f"az-{index + 1}"
    steps, leaves = [], []

    # Adapted from collect_results.py route_section.walk. Postorder keeps sibling branches.
    def walk(node, pointer):
        if node["type"] != "mol":
            raise ValueError("분자 노드 오류")
        smi = node["smiles"]
        canonical(smi)
        if not node.get("children"):
            leaf = Precursor(smiles=smi, in_stock=node["in_stock"])
            if leaf.in_stock != ("zinc" in stock[smi]):
                raise ValueError("ZINC 재고 기록 충돌")
            leaves.append(leaf)
            return
        reaction, = node["children"]
        if reaction["type"] != "reaction":
            raise ValueError("반응 노드 오류")
        rp = pointer + "/children/0"
        reactants = []
        for i, child in enumerate(reaction["children"]):
            walk(child, f"{rp}/children/{i}")
            reactants.append(child["smiles"])
        meta = reaction["metadata"]
        steps.append(Step(
            step_id=f"{route_id}-s{len(steps)+1}", reactants=reactants, product_smiles=smi,
            reaction_smiles_forward=".".join(reactants) + ">>" + smi,
            reaction_class={"label": meta["classification"], "confidence": "unknown",
                            "evidence": "USPTO template classification"},
            policy=meta["policy_name"], template_hash=meta["template_hash"],
            provenance_raw_path=raw_path, json_pointer=rp))

    validate_input(smiles=tree["smiles"])
    walk(tree, f"/data/0/trees/{index}")
    scores = tree["scores"]
    if (len(steps), len(leaves), sum(p.in_stock for p in leaves)) != (
        scores["number of reactions"], scores["number of pre-cursors"],
        scores["number of pre-cursors in stock"]
    ):
        raise ValueError("트리 통계 불일치")
    return Route(route_id=route_id, source_model=ID, is_solved=tree["metadata"]["is_solved"],
                 rank_within_model=index+1, route_score=scores["state score"],
                 score_definition="AiZynthFinder state score (within model only)",
                 stock_id="zinc", starting_materials=leaves, steps=steps)


def load(files, hashes, raw_dir):
    data, = json.loads(files[OUTPUT])["data"]
    original = files["target.smi"].decode().strip()
    validate_input(smiles=original)
    validate_input(smiles=data["target"])
    cfg = yaml.safe_load(files[CONFIG])
    assets = json.loads(files["asset-manifest.json"])
    paths = [cfg["expansion"]["uspto"]["model"], cfg["expansion"]["uspto"]["template"],
             cfg["filter"]["uspto"]["model"], cfg["stock"]["zinc"]["path"]]
    log = files["run.log"].decode()
    if any(x not in log for x in ("Selected as stock: zinc", "Selected as expansion policy: uspto",
                                  "Selected as filter policy: uspto", f"Done with {original} ")):
        raise ValueError("실행 로그와 설정 불일치")
    if "AiZynthFinder 4.4.1" not in files["SUMMARY.md"].decode():
        raise ValueError("요약의 모델 버전 불일치")
    routes = []
    for i, tree in enumerate(data["trees"]):
        if not tree.get("children"):
            validate_input(smiles=tree["smiles"])
            if tree["scores"]["number of reactions"] != 0 or tree["metadata"]["is_solved"]:
                raise ValueError("반응 없는 루트의 메타데이터 불일치")
            continue
        routes.append(parse_tree(tree, i, data["stock_info"], raw_dir + "/" + OUTPUT))
    solved = sum(r.is_solved for r in routes)
    if ((len(routes), solved) != (data["number_of_routes"], data["number_of_solved_routes"])
            or data["is_solved"] is not bool(solved)):
        raise ValueError("원본 경로 집계 불일치")
    if routes and (len(routes[0].steps) != data["number_of_steps"]
                   or routes[0].route_score != data["top_score"]):
        raise ValueError("최상위 경로 통계 불일치")
    return dict(status=Status.SUCCESS if solved else Status.NO_ROUTE,
                commit_or_version="4.4.1", config_hash=hashes[CONFIG], input_hash=hashes["target.smi"],
                settings=cfg, elapsed_seconds=data["search_time"],
                checkpoint_id="uspto + uspto filter + zinc",
                checkpoint_sha256={p: assets[p]["sha256"] for p in paths},
                warnings=["실행 시각 미기록. 시간은 탐색 시간만 포함.",
                          "자산 해시는 보관한 asset-manifest 기준. 추론 시점의 파일 동일성 미확인.",
                          "반응이 없는 목표 단독 트리는 경로 집계에서 제외."]), routes
