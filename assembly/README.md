# Spectrum with Delta E, Crown 2 and witness routes

The root of this release is the complete TECTONICA Spectrum host on the public
history (`8fdd50b` and its ancestors). Its eleven submodules are pinned:
the seven originals, Delta E (NC25-Delta-E) and the three Crown 2 source
works. The host reads the original Spectrum module from commit
`8fdd50badcae0bf810ef9967a64a18a7127f8d83` in its own Git history, so a full
clone of this repository is sufficient.

```sh
git -c core.autocrlf=false clone --recurse-submodules --branch v00.13.01 https://github.com/petronushowcore-mx/TECTONICA.git
cd TECTONICA
python -B tectonica.py --check-only
python -B tectonica.py
```

The launcher takes its inputs from the pinned example. The
[integration guide](../INTEGRATION.md) describes the host and its source
checks. `Spectrum-overlay.sha256` uses paths relative to the repository root;
it covers ordinary files added to or changed from the base revision, with the
manifest itself omitted. Git records the submodule revisions independently.

## Release run receipt

From a clean checkout with all pinned dependencies present, run:

```sh
python -B release_run.py --receipt ../spectrum-release.json
```

The command makes a temporary checkout from local Git sources, verifies its
root files against the commit, checks all layer pins, and runs the ordinary
launcher in that checkout. It checks the snapshot again before writing the new
receipt. The receipt records the checked Spectrum file hashes, the thirteen
layer bindings, interpreter version, launcher arguments, exit status and SHA-256
of the exact stdout and stderr bytes. Specify a new receipt path outside the
checkout. An exit code of zero in the receipt records a successful launch.
The launcher output includes absolute paths under the temporary checkout, so
the stream hashes identify the bytes of that one launch and differ between two
honest launches; compare repeated launches by their source hashes, layer
bindings and exit status. The receipt is written to a sibling file
`.<name>.<pid>.tmp` and published with a hard link, which never replaces an
existing file, so the receipt path holds either nothing or a complete receipt. A
write that fails inside the process removes the sibling; a process stopped
during the write can leave the sibling, never a partial receipt. The receipt
directory must support hard links.

The [witness-routing adapter](../layers/WitnessRoutes/README.md) adds a finite
observer projection for callers that have verified route readings. Its native
acceptance tests use the same pinned Delta E and Crown 2 checkout.
