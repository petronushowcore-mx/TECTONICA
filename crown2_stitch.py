"""Read the Spectrum PoA trajectories and Delta E snapshot through Crown 2."""
import argparse
import json
from pathlib import Path
import sys

# The host refuses a dirty layer tree, ignored files included; a run without -B must not write __pycache__ into it.
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent


def observe(root, permit_takeover=True):
    import deltae_stitch
    import poa_stitch
    import tectonica

    selected = tectonica.checked_layers(root)
    source_rows = json.loads((selected["DeltaE"][0] / "sources.json").read_bytes())
    deltae_stitch.verify_sources(root, selected, source_rows,
                                 lambda rev, path: tectonica.git_bytes(root, "show", rev + ":" + path))

    from layers.Crown2.adapter import capture
    from layers.Crown2.composition import compose
    from layers.Crown2.poa_paths import warrior_path_report

    paths = warrior_path_report(poa_stitch, poa_stitch.load_sources(root))
    evidence = capture(root, permit_takeover=permit_takeover)
    result = compose(paths, evidence)
    result["observer_reports"] = evidence["observer_reports"]
    result["source_bindings"] = {name: rev for name, (_, rev) in selected.items()}
    result["schema"] = "spectrum.crown2.v1"
    return result


def main():
    import identity_stitch
    import tectonica

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--without-crossing-grant", action="store_true",
                        help="observe the same example with the native crossing grant withheld")
    args = parser.parse_args()
    try:
        report = observe(ROOT, not args.without_crossing_grant)
    except (identity_stitch.Refusal, tectonica.Refusal, ValueError, RuntimeError, OSError, ImportError, KeyError) as exc:
        print("Crown 2: " + str(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
