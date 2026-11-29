"""Enforce a branch-only floor on coverage.py JSON (not its combined score)."""
import json
from pathlib import Path
import sys


def main(path: Path) -> int:
    report = json.loads(path.read_bytes())
    counts = report["totals"]
    def pair(summary):
        covered, total = summary["covered_branches"], summary["num_branches"]
        if type(covered) is not int or type(total) is not int or not 0 <= covered <= total:
            raise ValueError("invalid branch counts")
        return covered, total
    covered, total = pair(counts)
    files = report["files"]
    required = {p.name for p in Path.cwd().glob("*.py") if p.name != "legacy_server.py"}
    pairs = [pair(file["summary"]) for file in files.values()]
    if (report["meta"]["branch_coverage"] is not True or total == 0 or not required
            or not required.issubset(files) or sum(p[0] for p in pairs) != covered
            or sum(p[1] for p in pairs) != total):
        raise ValueError("expected branch measurement")
    print(f"branches {covered}/{total} = {100*covered/total:.2f}% (minimum 69%)")
    return int(100 * covered < 69 * total)


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
