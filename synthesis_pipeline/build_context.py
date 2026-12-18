"""Assemble structured evidence. Only Solar writes report prose."""
from hashlib import sha256
import json
from pathlib import Path

from rdkit import Chem
from rdkit.Chem import rdMolDescriptors

from . import literature_yields as literature
from .bonus_analyses import PREFIX, load_bonus
from .condition_input import bond_changes, reaction_metadata
from .contracts import Status, YieldRecord
from .render_figures import render
from .report_facts import build_report_facts
from .route_figures import route_comparison, bond_changes as render_bond_changes, conditions_yield


def _interpretation(mapping, review):
    # The original review's free-text basis ambiguously describes the lost bond.
    # Keep it in the archived review only. Use mapped atom roles in the Solar input.
    return {
        "mapping": mapping,
        "bond_changes": bond_changes(mapping["mapped_retro"]),
        "condition_review": {k: v for k, v in review.items() if k != "basis"},
        "evidence_ids": ["mapping", "az-step", "review"],
    }


def _comparisons(dataset):
    # Keep secondary review commentary in the archived evidence only.
    return {**{k: v for k, v in dataset.items() if k != "review_checks"},
            "evidence_id": literature.EVIDENCE_ID, "sha256": literature.EXPECTED_SHA256}


def build(out, target, route, outputs, models, files, bonus):
    evidence = {}

    def add(key, path, locator="", kind="model_output"):
        evidence[key] = dict(path=path, sha256=files[path], locator=locator, kind=kind)
        return key

    def read(name):
        return json.loads((out / "evidence" / name).read_bytes())

    add("input", "input.json", kind="fixed_input")
    add("az-stats", "raw/aizynthfinder/aizynth_routes.json", "/data/0")
    add("az-step", "raw/aizynthfinder/aizynth_routes.json", route.steps[0].json_pointer + "/metadata")
    add("sx-failure", "raw/synthex/manifest.json", "/failure")
    add("sx-strategies", "raw/synthex/strategies.json", "/strategies")
    add("mapping", "evidence/reaction.json", kind="structure_check")
    add("review", "evidence/review.json", kind="interpretation")
    add("patent", "evidence/example9.json", kind="literature")
    add("patent-procedure", "evidence/literature.json", kind="literature")
    add(literature.EVIDENCE_ID, literature.EVIDENCE_PATH, kind="literature")
    add("input-scope", "normalized/yields.json", kind="applicability")
    profile = read("yield_scope.json")
    for y in outputs["yields"]:
        add(y["evidence_id"], "evidence/yield_scope.json", "/" + y["model_id"], "training_scope")
    for r in outputs["routes"]:
        add(r["route_id"], "raw/aizynthfinder/aizynth_routes.json",
            r["steps"][-1]["json_pointer"].rsplit("/children/", 1)[0])
    for c in outputs["conditions"]:
        name = c["raw_file"].split("/conditions/", 1)[1]
        add(c["review_id"], "raw/" + name, c["raw_locator"])
    figures = render(out, route.steps[0])
    for fig in figures:
        path = fig["path"]
        files[path] = sha256((out / path).read_bytes()).hexdigest()
        fig["evidence_id"] = add("fig-"+fig["id"], path, kind="RDKit")
    archive, analyses, bonus_figures = bonus
    for path in archive:
        add(_bonus_id(path), path, kind="bonus_archive")
    figures.extend({**fig, "evidence_id": _bonus_id(fig["path"])} for fig in bonus_figures)
    stats = json.loads((out / evidence["az-stats"]["path"]).read_bytes())["data"][0]
    summary = {name: stats[name] for name in ("number_of_routes", "number_of_solved_routes",
                                             "number_of_steps", "search_time")}
    limitations = {
        "aizynthfinder": "ZINC 연결 판정. 실험 성공·구매 가능성 미검증. Unrecognized는 분류 필드에 한정.",
        "synthex": "전략만 생성. 경로 단계·출발물질 미산출.",
        "askcos": "역할 미지정 성분 포함. 단일 온도로 순차 공정을 표현할 수 없음.",
        "parrot": "온도와 시간 미제공. 종료 토큰과 Cl 슬롯 해석 주의.",
        "yieldbert": "체크포인트 평가 파일은 학습 반응군에 한정. 대상 외삽 성능 미상.",
        "drfp_regression": "지문 단독 수율 산출 불가. 대상 회귀 검증 지표 없음."
    }
    context = {
        "schema_version": "B-2", "run_mode": "report_reproduce", "paths_relative_to": "report_context.json parent",
        "target": target, "calculated": {"formula": rdMolDescriptors.CalcMolFormula(
            Chem.MolFromSmiles(target["canonical_smiles"])), "method": "RDKit CalcMolFormula",
            "source_id": "input"},
        "selection_basis": {"reason": target["selection_reason"], "evidence_ids": ["az-stats", "sx-failure"]},
        "models": {m.model_id: {**m.model_dump(mode="json"), "limitation": limitations[m.model_id]}
                   for m in models},
        "model_outputs": {"aizynthfinder": {"summary": summary, "selected_route_id": route.route_id,
                           "routes": outputs["routes"], "evidence_id": "az-stats"},
                          "synthex": {"failure": read_failure(out), "strategies": read_raw(out, "raw/synthex/strategies.json")["strategies"],
                                      "strategy_status": "generated", "completed_route_status": "failed",
                                      "evidence_ids": ["sx-strategies", "sx-failure"]},
                          "conditions": outputs["conditions"]},
        "interpretation": _interpretation(read("reaction.json"), read("review.json")),
        "yield_assessments": outputs["yields"], "training_evidence": profile,
        "literature_yield_comparisons": _comparisons(read(literature.FILENAME)),
        "literature": {"procedure": read("literature.json"), "yield_review": read("example9.json"),
                       "evidence_ids": ["patent-procedure", "patent"]},
        "figures": figures, "evidence": evidence, "bonus_analyses": analyses,
        "pka_reference_data": read("bonus/mopac/reaction_feasibility/pka_references.json"),
        "rules": ["score는 모델 내부 순위용", "조건 후보는 실험 미검증", "null은 0이 아님",
                  "reaction_smiles_input은 검토 대상이며 수율 모델에 제출되지 않음",
                  "모델별 raw_output_paths는 프로젝트 기준, 근거 색인과 그림은 실행 폴더 기준"]}
    for figure_id, renderer, title in (
        ("route_comparison", route_comparison, "AiZynthFinder 역합성 경로 비교"),
        ("bond_changes", render_bond_changes, "az-1 정방향 구조와 결합 변화"),
        ("conditions_yield", conditions_yield, "az-1 조건 예측과 수율 적용성"),
    ):
        path = f"figures/{figure_id}.png"
        size = renderer(context, out / path)
        digest = sha256((out / path).read_bytes()).hexdigest()
        files[path] = digest
        evidence_id = add(f"fig-{figure_id}", path, kind="RDKit")
        source_ids = ({"route_comparison": ["az-stats", "az-1", "az-2"],
                       "bond_changes": ["mapping", "az-step"],
                       "conditions_yield": [*(c["review_id"] for c in outputs["conditions"]),
                                            "input-scope", literature.EVIDENCE_ID]})[figure_id]
        figures.append({"id": figure_id, "path": path, "size": list(size), "title": title,
                        "description": "보관 원본 자료에 근거한 RDKit 구조 및 조건 도식",
                        "evidence_id": evidence_id, "source_evidence_ids": source_ids,
                        "generation_method": "RDKit 2D + Pillow", "sha256": digest})
    context["report_facts"] = build_report_facts(context)
    validate_context(context, out)
    return context


def read_failure(out):
    return json.loads((out / "raw/synthex/manifest.json").read_bytes())["failure"]


def read_raw(out, path):
    return json.loads((out / path).read_bytes())


def _bonus_id(path):
    return "bonus:" + path.removeprefix(PREFIX + "/")


def _validate_bonus(context, out):
    folder = out / PREFIX
    source = context["evidence"]
    figures = [fig for fig in context["figures"] if fig["id"].startswith("ds_")]
    registered = {key: value for key, value in source.items() if key.startswith("bonus:")}
    if not folder.exists() and "bonus_analyses" not in context and not registered and not figures:
        manifest = out / "run_manifest.json"
        if manifest.is_file() and not any(path.startswith(PREFIX + "/") for path in
                                           json.loads(manifest.read_bytes())["artifacts"]):
            return  # B-2 archive produced before bonus integration.
    archive, analyses, expected_figures = load_bonus(folder, context["target"])
    expected = {_bonus_id(path): dict(path=path, sha256=sha256(buf).hexdigest(),
                                     locator="", kind="bonus_archive")
                for path, buf in archive.items()}
    if (context.get("bonus_analyses") != analyses or registered != expected
            or figures != [{**fig, "evidence_id": _bonus_id(fig["path"])} for fig in expected_figures]):
        raise ValueError("bonus context differs from archived evidence")


def _validate_comparisons(context, out, selected, step):
    evidence = context["evidence"].get(literature.EVIDENCE_ID)
    archive = out / literature.EVIDENCE_PATH
    if (literature.EVIDENCE_ID not in context["evidence"]
            and "literature_yield_comparisons" not in context and not archive.exists()):
        # B-2 archives created before literature integration have no comparison evidence.
        manifest = out / "run_manifest.json"
        if manifest.is_file() and literature.EVIDENCE_PATH not in json.loads(manifest.read_bytes())["artifacts"]:
            return
    if evidence != dict(path=literature.EVIDENCE_PATH, kind="literature",
                        locator="", sha256=literature.EXPECTED_SHA256):
        raise ValueError("문헌 수율 근거 누락 또는 경로·해시 불일치")
    dataset = json.loads(literature.load_literature(archive.parent))
    if context.get("literature_yield_comparisons") != _comparisons(dataset):
        raise ValueError("문헌 수율 비교 자료 누락 또는 보관본 불일치")
    ref = dataset["comparison_reference"]
    if (ref["route_id"] != selected["route_id"] or ref["step_id"] != step["step_id"]
            or ref["reaction_smiles_forward"] != step["reaction_smiles_forward"]):
        raise ValueError("문헌 수율 비교 기준과 선택 경로 불일치")


def validate_context(context, out: Path):
    source = context["evidence"]
    required = {"input", "az-stats", "sx-failure", "review", "mapping", "patent", "patent-procedure",
                "input-scope", "scope-yieldbert", "scope-drfp_regression"}
    expected = {"askcos", "parrot", "yieldbert", "drfp_regression", "aizynthfinder", "synthex"}
    if set(context["models"]) != expected or not required.issubset(source):
        raise ValueError("근거 또는 모델 정보 누락")
    if "sx-strategies" in source:
        strategies = json.loads((out / source["sx-strategies"]["path"]).read_bytes())["strategies"]
        if (len(strategies) != 3 or context["model_outputs"]["synthex"].get("strategies") != strategies
                or context["model_outputs"]["synthex"].get("completed_route_status") != "failed"):
            raise ValueError("SynTHeX 전략 원본 또는 경로 실패 상태 불일치")
    for e in source.values():
        path = (out / e["path"]).resolve()
        if not path.is_relative_to(out.resolve()) or sha256(path.read_bytes()).hexdigest() != e["sha256"]:
            raise ValueError("근거 해시 또는 경로 불일치")
    if "pka_reference_data" in context and context["pka_reference_data"] != json.loads(
            (out / source["bonus:mopac/reaction_feasibility/pka_references.json"]["path"]).read_bytes()):
        raise ValueError("pKa reference data differs from archived evidence")
    for fig in context["figures"]:
        if any(key not in source for key in fig.get("source_evidence_ids", [])):
            raise ValueError("figure source evidence missing")
    for name in ("thiol", "aniline", "vortioxetine", "forward_route"):
        if not any(f["id"] == name and f["path"] == source[f["evidence_id"]]["path"]
                   for f in context["figures"]):
            raise ValueError("그림 누락")
    outputs = context["model_outputs"]
    def from_evidence(key):
        return json.loads((out / source[key]["path"]).read_bytes())

    original = from_evidence("az-stats")
    stats = original["data"][0]
    if outputs["aizynthfinder"]["summary"] != {key: stats[key] for key in
            ("number_of_routes", "number_of_solved_routes", "number_of_steps", "search_time")}:
        raise ValueError("경로 수치와 원본 불일치")
    mapping, review = from_evidence("mapping"), from_evidence("review")
    expected_interpretation = _interpretation(mapping, review)
    changes = expected_interpretation["bond_changes"]
    if "az-step" not in source:
        # Validate the exact pre-C-1 shape, still checking the graph from the archive.
        expected_interpretation = {"mapping": mapping, "condition_review": review,
                                   "evidence_ids": ["mapping", "review"]}
    if (context["target"] != from_evidence("input")
            or context["training_evidence"] != from_evidence("scope-yieldbert")
            or context["interpretation"] != expected_interpretation
            or context["literature"]["procedure"] != from_evidence("patent-procedure")
            or context["literature"]["yield_review"] != from_evidence("patent")):
        raise ValueError("입력·검토 자료 불일치")
    selected, = [r for r in outputs["aizynthfinder"]["routes"]
                 if r["route_id"] == outputs["aizynthfinder"]["selected_route_id"] and r["is_solved"]]
    step, = selected["steps"]
    _validate_comparisons(context, out, selected, step)
    pointer = step["json_pointer"]
    if "az-step" in source and (source["az-step"]["path"] != source["az-stats"]["path"]
                               or source["az-step"]["locator"] != pointer + "/metadata"):
        raise ValueError("원본 반응 근거 위치 불일치")
    if (source["az-stats"]["path"] != "raw/aizynthfinder/aizynth_routes.json"
            or mapping["pointer"] != pointer or mapping["step_id"] != step["step_id"]
            or mapping["route_id"] != selected["route_id"]
            or mapping["forward"] != step["reaction_smiles_forward"]):
        raise ValueError("원자 매핑과 선택 단계 불일치")
    meta = reaction_metadata(original, pointer)
    if (meta["mapped_reaction_smiles"] != mapping["mapped_retro"]
            or meta["classification"] != step["reaction_class"]["label"]
            or meta["template_hash"] != step["template_hash"]
            or mapping["removed_cn"] != sorted(changes["removed"].values())
            or mapping["added_cs"] != sorted(changes["formed"].values())):
        raise ValueError("원본 매핑·결합 변화·분류 불일치")
    if ([fig.get("smiles") for fig in context["figures"][:3]] != step["reactants"]+[step["product_smiles"]]
            or context["figures"][3].get("reaction_smiles") != step["reaction_smiles_forward"]):
        raise ValueError("경로와 그림 구조 불일치")
    _validate_bonus(context, out)
    if "report_facts" in context and context["report_facts"] != build_report_facts(context):
        raise ValueError("report facts differ from normalized evidence")
    if (outputs["synthex"]["failure"] != read_failure(out)
            or context["models"]["synthex"]["status"] != Status.FAILED):
        raise ValueError("SynTHeX 실패 기록 불일치")
    for name, value in (("routes", outputs["aizynthfinder"]["routes"]),
                        ("conditions", outputs["conditions"]), ("yields", context["yield_assessments"])):
        if value != json.loads((out / "normalized" / (name+".json")).read_bytes()):
            raise ValueError(f"정규화 결과 불일치 {name}")
    for mid in ("askcos", "parrot"):
        candidates = [c for c in outputs["conditions"] if c["source_model"] == mid]
        if (len(candidates) != context["models"][mid]["condition_count"]
                or any(c["step_id"] != step["step_id"] for c in candidates)):
            raise ValueError("조건 후보 수 또는 대상 단계 불일치")
    if not outputs["conditions"] or any(c["review_id"] not in review["candidates"] or
            source[c["review_id"]]["sha256"] != c["raw_sha256"] for c in outputs["conditions"]):
        raise ValueError("조건 검토 누락")
    if {y["model_id"] for y in context["yield_assessments"]} != {"yieldbert", "drfp_regression"}:
        raise ValueError("수율 판정 누락")
    for item in context["yield_assessments"]:
        record = YieldRecord.model_validate(item)
        if (context["models"][record.model_id]["status"] != record.status
                or record.evidence_id not in source or record.step_id != step["step_id"]):
            raise ValueError("수율 상태 불일치")
    if context["literature"]["yield_review"]["literature_yield"] is not None:
        raise ValueError("Example 9 수율 미기재")
