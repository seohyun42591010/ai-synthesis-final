"""Structure-checked report labels and reproducible derived quantities."""
from collections import Counter
from decimal import Decimal

from rdkit import Chem

from .condition_input import _mapped_graph


NAMES = {
    "Cc1ccc(S)c(C)c1": "2,4-디메틸벤젠티올",
    "Nc1ccccc1N1CCNCC1": "2-(피페라진-1-일)아닐린",
    "Cc1ccc(N)c(C)c1": "2,4-디메틸아닐린",
    "Sc1ccccc1N1CCNCC1": "2-(피페라진-1-일)벤젠티올",
}


def element_counts(smiles):
    mol = Chem.AddHs(Chem.MolFromSmiles(smiles))
    return dict(sorted(Counter(a.GetSymbol() for a in mol.GetAtoms()).items()))


def build_report_facts(context):
    routes = context["model_outputs"]["aizynthfinder"]["routes"]
    names = {}
    for route in routes:
        for item in route["starting_materials"]:
            smiles = item["smiles"]
            key = Chem.MolToSmiles(Chem.MolFromSmiles(smiles))
            names[smiles] = {"name_ko": NAMES.get(key), "canonical_smiles": key,
                             "basis": "canonical_graph_lookup" if key in NAMES else "smiles_only"}
    mapping = context["interpretation"]["mapping"]
    left, right = mapping["forward"].split(">>")
    product, reactants = mapping["mapped_retro"].split(">>")
    _, start, _ = _mapped_graph(reactants)
    _, end, _ = _mapped_graph(product)
    reactant_counts, product_counts = element_counts(left), element_counts(right)
    balance = {
        "partial_check": "listed_structures_only", "complete_stoichiometric_balance": "not_checked",
        "reason_ko": "보존된 반응식은 제안된 반응물과 목표 생성물만 포함한다. 전체 시약·부산물과 화학양론이 확정되지 않았다.",
        "reactant_elements": reactant_counts, "product_elements": product_counts,
        "product_minus_reactants": {k: product_counts.get(k, 0) - reactant_counts.get(k, 0)
                                    for k in sorted(reactant_counts.keys() | product_counts.keys())},
        "mapping_id_range_reactants": [min(start), max(start)],
        "mapping_id_range_product": [min(end), max(end)],
        "shared_mapping_ids": sorted(start.keys() & end.keys()),
        "reactant_only_mapping_ids": sorted(start.keys() - end.keys()),
        "product_only_mapping_ids": sorted(end.keys() - start.keys()),
        "shared_elements_match": all(start[i] == end[i] for i in start.keys() & end.keys()),
        "evidence_id": "az-step",
    }
    balance["element_table"] = [{"element": e, "reactants": reactant_counts.get(e, 0),
                                  "product": product_counts.get(e, 0)} for e in ("C", "H", "N", "S")]
    if balance["element_table"] != [dict(element=e, reactants=a, product=b) for e, a, b in
                                    (("C", 18, 18), ("H", 25, 22), ("N", 3, 2), ("S", 1, 1))]:
        raise ValueError("partial atom balance differs from structures")
    bonus = context["bonus_analyses"]
    values = bonus["mopac"]["result"]["values"]
    rdkit = bonus["discovery_studio"]["result"]["external_rdkit_calculations"]
    contact, = [r for r in rdkit["vdw_contact_analysis"]["pairs_excluding_1_2_and_1_3_bonded_atoms"]
                if r["atoms_one_based"] == [6, 13]]
    distance = Decimal(str(contact["distance_angstrom"]))
    radii = Decimal(str(contact["radii_sum_angstrom"]))
    rf = {key: bonus[key]["reaction_feasibility"]["result"] for key in
          ("mopac", "epi_suite", "discovery_studio")}
    epi = rf["epi_suite"]
    phase_rows = []
    for material in epi["materials"]:
        mp, bp = material["mp_c"]["value"], material["bp_c"]["value"]
        for temperature in epi["askcos_temperatures"]:
            t = temperature["temperature_c"]
            phase_rows.append({"material_id": material["id"], "askcos_rank": temperature["rank"],
                               "temperature_c_raw": t, "temperature_c_display": round(t, 1),
                               "melting_point_c_raw": mp, "melting_point_c_display": round(mp, 1),
                               "boiling_point_c_raw": bp, "boiling_point_c_display": round(bp, 1),
                               "predicted_pure_phase": "solid" if t < mp else "liquid" if t < bp else "vapor"})
    if len(phase_rows) != 9:
        raise ValueError("nine EPI comparisons required")
    conditions = context["model_outputs"]["conditions"]
    review = context["interpretation"]["condition_review"]["candidates"]
    if len(conditions) != 6 or {c["review_id"] for c in conditions} != set(review):
        raise ValueError("six candidate reviews required")
    strategies = context["model_outputs"]["synthex"].get("strategies")
    if strategies is not None and len(strategies) != 3:
        raise ValueError("three saved SynTHeX strategies required")
    facts = {
        "precursor_names": names, "atom_balance": balance,
        "derived": {
            "homo_lumo_gap": {"value": float(Decimal(str(values["lumo_eV"])) -
                                             Decimal(str(values["homo_eV"]))), "unit": "eV",
                              "method": "LUMO minus HOMO", "kind": "derived",
                              "evidence_id": "bonus:mopac/result.json"},
            "s6_n13_bondi_comparison": {"distance_minus_sum": float(distance - radii),
                                        "difference_unit": "angstrom",
                                        "distance_over_sum": round(float(distance / radii), 8),
                                        "ratio_unit": "dimensionless", "kind": "derived",
                                        "evidence_id": "bonus:discovery_studio/result.json"},
        },
        "epi_terminology": {"subcooled_vapor_pressure": {
            "label_ko": "과냉각 액체 증기압", "original_field": "Predicted Sub-cooled Vapor Pressure (mmHg at 25 °C)",
            "evidence_id": "bonus:epi_suite/raw_output.txt"}},
    }
    if strategies is not None:
        enhanced = "report_facts" not in context or "model_comparison" in context["report_facts"]
        model_rows = []
        purposes = {"aizynthfinder": "retrosynthetic route search", "synthex": "strategy and route generation",
                    "askcos": "condition recommendations", "parrot": "condition components and ranking",
                    "yieldbert": "yield regression within training scope", "drfp_regression": "reaction fingerprint plus trained regressor"}
        for key in purposes:
            model = context["models"][key]
            model_rows.append({"model_id": key, "purpose": purposes[key], "status": model["status"],
                               "result_evidence_ids": {"aizynthfinder": ["az-stats", "az-1"],
                                 "synthex": ["sx-strategies", "sx-failure"],
                                 "askcos": ["askcos-1", "askcos-2", "askcos-3"],
                                 "parrot": ["parrot-1", "parrot-2", "parrot-3"],
                                 "yieldbert": ["scope-yieldbert"],
                                 "drfp_regression": ["scope-drfp_regression"]}[key],
                               "limitation": model["limitation"], "single_target_only": True})
        literature_rows = []
        for record in context["literature_yield_comparisons"]["records"]:
            literature_rows.append({key: record[key] for key in
                                    ("id", "source_id", "locator", "reaction_type", "reactants", "product",
                                     "yield_percent", "yield_scope", "yield_basis", "az_1", "verification_status")})
        if len(literature_rows) != 9 or any(not row["az_1"]["reason"] for row in literature_rows):
            raise ValueError("nine individual literature comparisons required")
        sources = []
        def source(key, url, basis, status="local_source_recorded"):
            sources.append({"id": key, "url": url, "basis": basis, "verification_status": status})
        for key, url in (("aizynthfinder", "https://github.com/MolecularAI/aizynthfinder"),
                         ("synthex", "https://github.com/schwallergroup/synthex/tree/submission"),
                         ("askcos", "https://gitlab.com/mlpds_mit/askcosv2/context_recommender"),
                         ("parrot", "https://github.com/wangxr0526/Parrot"),
                         ("yieldbert", "https://github.com/rxn4chemistry/rxn_yields"),
                         ("drfp_regression", "https://github.com/reymond-group/drfp")):
            source("model:" + key, url, "skill model contract")
        source("patent:example9", context["literature"]["procedure"]["url"], "patent-procedure")
        for key, item in context["literature_yield_comparisons"]["sources"].items():
            if key in {r["source_id"] for r in literature_rows}:
                source("literature:" + key, item["url"], "literature-yields")
        for key, url, basis in (("mopac", "https://openmopac.net/guides/basics/", "bonus:mopac/README.md"),
                                ("mopac-pka", "https://openmopac.net/Manual/pKa_table.html", "bonus:mopac/reaction_feasibility/pka_references.json"),
                                ("epi-suite", "https://episuite.dev/", "bonus:epi_suite/README.md")):
            source(key, url, basis)
        pka_data = context.get("pka_reference_data")
        if pka_data:
            source("pka:target-prediction", pka_data["target"]["secondary_prediction"]["url"],
                   "bonus:mopac/reaction_feasibility/pka_references.json")
            for index, item in enumerate(pka_data["references"], 1):
                source(f"pka:reference-{index}", item["url"],
                       "bonus:mopac/reaction_feasibility/pka_references.json")
        for key, url, basis in (("discovery-studio", "https://www.3ds.com/products/biovia/discovery-studio/visualization/", "user supplied"), ("rdkit", "https://rdkit.org/docs/Overview.html#citing-the-rdkit", "user supplied; cite as RDKit: Open-source cheminformatics. https://www.rdkit.org"), ("pubchem", "https://pubchem.ncbi.nlm.nih.gov/compound/9966051", "user supplied"), ("drug-pharmacology", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=239215eb-be32-4286-9677-1e5556c6cccf", "user supplied; 5-HT1A agonist and 5-HT1B partial agonist")):
            source(key, url, basis, "user_supplied_not_independently_verified")
        if len({s["id"] for s in sources}) != len(sources) or len({s["url"] for s in sources if s["url"]}) != len([s for s in sources if s["url"]]):
            raise ValueError("duplicate reference")
        facts.update({
            "pka_reference_comparison": pka_data,
            "reference_registry": sources,
            "model_comparison": model_rows,
            "literature_comparison_rows": literature_rows,
            "example9_comparison": {"procedure": context["literature"]["procedure"],
                                    "yield_review": context["literature"]["yield_review"],
                                    "evidence_ids": ["patent-procedure", "patent"],
                                    "yield_status": "not_reported"},
            "synthex_strategies": [{"rank": i, "original_text": s, "status": "strategy_only",
                                    "evidence_id": "sx-strategies"} for i, s in enumerate(strategies, 1)],
            "condition_candidate_reviews": [{"review_id": c["review_id"], "model_id": c["source_model"],
                                             "rank": c["rank"], "review": review[c["review_id"]],
                                             "raw_condition": c, "decision": "pending_independent_assessment"}
                                            for c in conditions],
            "epi_phase_comparisons": {"rows": phase_rows, "basis": "predicted pure substances at approximately 1 atm",
                                      "display_values": "rounded; raw precision retained", "mixture_state": "unknown",
                                      "evidence_id": "bonus:epi_suite/reaction_feasibility/result.json"},
            "mopac_reactants": {"method": rf["mopac"]["method"], "species": rf["mopac"]["electronic_properties"],
                                "pka": rf["mopac"]["mopac_pka"], "base_assessment": rf["mopac"]["base_assessment"],
                                "evidence_id": "bonus:mopac/reaction_feasibility/result.json"},
            "accessibility_reactants": {"method": rf["discovery_studio"]["method"],
                                        "materials": rf["discovery_studio"]["materials"],
                                        "limitations": rf["discovery_studio"]["limitations"],
                                        "calculation_origin": "RDKit; Discovery Studio images are visualizations",
                                        "evidence_id": "bonus:discovery_studio/reaction_feasibility/result.json"},
        })
        if not enhanced:
            for key in ("model_comparison", "literature_comparison_rows", "example9_comparison", "reference_registry", "pka_reference_comparison"):
                facts.pop(key)
    else:
        facts["atom_balance"].pop("element_table")
    return facts

