"""One-command local release verification for WAITLAB."""

import json
import subprocess
import sys
from pathlib import Path


def _run(command, root):
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=root, check=True)


def main():
    root = Path(__file__).resolve().parents[2]
    _run([sys.executable, "-m", "pytest", "-q"], root)
    _run([sys.executable, "-m", "ruff", "check", "."], root)
    _run([sys.executable, "-m", "waitlab.reproduce"], root)
    executed = root / "artifacts" / "executed_walkthrough.ipynb"
    _run([
        sys.executable,
        "-m",
        "jupyter",
        "nbconvert",
        "--to",
        "notebook",
        "--execute",
        "--ExecutePreprocessor.timeout=180",
        "--output",
        str(executed),
        str(root / "notebooks" / "01_waitlab_walkthrough.ipynb"),
    ], root)
    summary = json.loads((root / "artifacts" / "summary.json").read_text())
    if summary.get("label") != "SYNTHETIC/COMPUTATIONAL - NOT EMPIRICAL VALIDATION":
        raise RuntimeError("artifact epistemic label is missing")
    required = ["benchmark.png", "true_J.png", "estimated_J.png", "summary.json", "executed_walkthrough.ipynb"]
    missing = [name for name in required if not (root / "artifacts" / name).is_file()]
    if missing:
        raise RuntimeError(f"missing artifacts: {missing}")
    print("WAITLAB release checks passed.")


if __name__ == "__main__":
    main()
