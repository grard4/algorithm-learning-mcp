"""Enforce a branch-only floor on coverage.py JSON (not its combined score)."""
import json
from pathlib import Path
import sys


def main(path: Path) -> int:
    report = json.loads(path.read_bytes())
    counts = report["totals"]
    covered, total = counts["covered_branches"], counts["num_branches"]
    if not report["meta"]["branch_coverage"] or not 0 < total or not 0 <= covered <= total:
        raise ValueError("expected branch measurement")
    print(f"branches {covered}/{total} = {100*covered/total:.2f}% (minimum 69%)")
    return int(100 * covered < 69 * total)


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
