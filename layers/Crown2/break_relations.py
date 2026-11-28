"""Check causal mutations against their named regressions on a disposable copy."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CASES = (
    ("detect explicit loss only on the final seam", "if False in word:", "if word and word[-1] is False:",
     "test_ordered_loss_return_missing_and_invalid_evidence"),
    ("treat missing target labels as complete", "None if incomplete else True", "True",
     "test_fibre_needs_independent_targets_and_coverage"),
    ("report strict refinement as coarser", 'else "strict_refinement"', 'else "coarser"',
     "test_refinement_is_directional_and_invariant_under_recoding"),
    ("pool distinct witnesses", "definite.intersection_update(", "definite.update(",
     "test_join_distinguishes_split_witnesses_from_a_common_one"),
    ("accept mismatched roots", "channel.scope != scope", "channel.scope.history_ids != scope.history_ids",
     "test_scope_alignment_and_frozen_coverage"),
)


def run(directory, case):
    command = [sys.executable, "-B"]
    if sys.flags.optimize:
        command.append("-" + "O" * sys.flags.optimize)
    name = "test_relations.FiniteRelationsTests"
    if case:
        name += "." + case
    return subprocess.run(command + ["-m", "unittest", "-v", name], cwd=directory,
                          capture_output=True, text=True, timeout=30)


def main():
    original = (HERE / "relations.py").read_text(encoding="utf-8")
    with TemporaryDirectory(prefix="crown2-relations-") as folder:
        root = Path(folder)
        model = root / "relations.py"
        (root / "test_relations.py").write_bytes((HERE / "test_relations.py").read_bytes())
        model.write_text(original, encoding="utf-8")
        baseline = run(root, None)
        if baseline.returncode:
            raise SystemExit(baseline.stderr)
        for label, old, new, test in CASES:
            if original.count(old) != 1:
                raise SystemExit("mutation target changed: " + label)
            model.write_text(original.replace(old, new), encoding="utf-8")
            observed = run(root, test)
            if observed.returncode != 1 or ("FAIL: " + test) not in observed.stderr or "ERROR:" in observed.stderr:
                raise SystemExit("unexpected result for " + label + "\n" + observed.stderr)
            print("detected:", label, "by", test)
    print("Crown 2 relation mutations:", len(CASES), "detected")


if __name__ == "__main__":
    main()
