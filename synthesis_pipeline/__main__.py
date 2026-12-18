import argparse
import sys

import yaml

from .normalize import prepare


def main():
    parser = argparse.ArgumentParser(description="보티옥세틴 보고서 근거 준비 (B-2)", allow_abbrev=False)
    parser.add_argument("command", choices=["prepare-report"])
    parser.add_argument("--target")
    parser.add_argument("--cid", type=int)
    parser.add_argument("--smiles")
    parser.add_argument("--form", default="free_base")
    args = parser.parse_args()
    try:
        run = prepare(target=args.target, cid=args.cid, smiles=args.smiles, form=args.form,
                      build_context=True)
    except (OSError, ValueError, KeyError, yaml.YAMLError) as exc:
        parser.error(str(exc))
    print(f"results/{run.run_id}/run_manifest.json")
    if run.phase == "B-2":
        print(f"results/{run.run_id}/report_context.json")
    for m in run.models:
        print(m.model_id, m.status.value, m.error_type or "")
    if any(m.error_type == "unverified_source" for m in run.models):
        return 2
    return 0 if run.selected_route_id else 1


if __name__ == "__main__":
    sys.exit(main())
