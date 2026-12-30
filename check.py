from pathlib import Path
from shutil import copytree, ignore_patterns
from subprocess import run, PIPE
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parent
steps = {
    "support-routing/pilot": ["analyse", "verify"],
    "support-routing/benchmark": [
        "metrics",
        "allowlist",
        "crossover",
        "variants",
        "verify_v2",
        "control_metrics",
        "verify_control",
        "position",
        "verify_position",
        "plot_position",
        "audit",
        "costs",
        "verify_audit",
    ],
    "support-routing/greeting-rule": ["queues", "check", "charts"],
    "support-routing": ["paired", "chart"],
    "vue-review": ["analysis", "research"],
    "littora": ["bootstrap"],
    "dice-audio": ["permutation"],
    "video-search": ["window"],
}


def main():
    with TemporaryDirectory() as d:
        target = Path(d) / "study"
        copytree(
            root,
            target,
            ignore=ignore_patterns(
                ".git", ".venv", "node_modules", "__pycache__", "*.parquet"
            ),
        )
        for folder, programs in steps.items():
            for program in programs:
                proc = run(
                    [sys.executable, "-B", program + ".py"]
                    + (["--frozen"] if program == "verify_audit" else []),
                    cwd=target / folder,
                    stdout=PIPE,
                    text=True,
                )
                if proc.returncode:
                    print(proc.stdout)
                    proc.check_returncode()
                if program in {
                    "verify_control",
                    "paired",
                    "bootstrap",
                    "permutation",
                    "window",
                }:
                    print(proc.stdout.strip())
            print("OK", folder)
        for ext in (
            "*.csv",
            "*.json",
            "position.svg",
            "costs.svg",
            "greetings.svg",
            "pair-bars.svg",
            "edits.svg",
            "routing.svg",
        ):
            for file in target.rglob(ext):
                relative = file.relative_to(target)
                if file.read_text() != (root / relative).read_text():
                    raise ValueError(f"Changed output: {relative}")


if __name__ == "__main__":
    main()
