# Spectrum with Delta E, Crown 2 and witness routes

The root of this branch is the complete TECTONICA Spectrum host on the public
history (`8fdd50b` and its ancestors). Its eleven submodules are pinned:
the seven originals, Delta E (NC25-Delta-E) and the three Crown 2 source
works. The host reads the original Spectrum module from commit
`8fdd50badcae0bf810ef9967a64a18a7127f8d83` in its own Git history, so a full
clone of this repository is sufficient.

```sh
git -c core.autocrlf=false clone --recurse-submodules --branch release-deltae-crown2 https://github.com/petronushowcore-mx/TECTONICA.git
cd TECTONICA
python -B tectonica.py --check-only
python -B tectonica.py
```

The launcher takes its inputs from the pinned example. The
[integration guide](../INTEGRATION.md) describes the host and its source
checks. `Spectrum-overlay.sha256` uses paths relative to the repository root;
it covers ordinary files added to or changed from the base revision, with the
manifest itself omitted. Git records the submodule revisions independently.

The [witness-routing adapter](../layers/WitnessRoutes/README.md) adds a finite
observer projection for callers that have verified route readings. Its native
acceptance tests use the same pinned Delta E and Crown 2 checkout.
