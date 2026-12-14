"""Generate two real pytest runs with constant failure counts in a temporary directory."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

TOOL = Path(__file__).resolve().parents[1] / "junit_delta.py"


def demo():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for version, broken in [("before", "cold"), ("after", "warm")]:
            for case in ("cold", "warm"):
                source = root / f"test_{case}.py"
                source.write_text(f"def test_{case}():\n    assert {case != broken}\n",
                                  encoding="utf-8")
                run = subprocess.run([sys.executable, "-m", "pytest", "-q", source.name,
                                      f"--junitxml={version}/{case}.xml"],
                                     cwd=root, capture_output=True)
                if run.returncode != int(case == broken):
                    raise RuntimeError((run.stdout + run.stderr).decode(errors="replace"))
        diff = subprocess.run([sys.executable, TOOL, "before", "after", "--json"],
                              cwd=root, capture_output=True)
        if diff.returncode != 1:
            raise RuntimeError(diff.stderr.decode(errors="replace"))
        result = json.loads(diff.stdout)
        if [(r["name"], r["kind"]) for r in result["changes"]] != [
                ("test_cold", "fixed"), ("test_warm", "regression")]:
            raise RuntimeError(result)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    demo()
