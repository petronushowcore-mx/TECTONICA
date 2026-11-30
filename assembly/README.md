# Spectrum with Delta E, Crown 2 and witness routes

The root of this release is the complete TECTONICA Spectrum host on the public
history (`8fdd50b` and its ancestors). Its eleven submodules are pinned:
the seven originals, Delta E (NC25-Delta-E) and the three Crown 2 source
works. The host reads the original Spectrum module from commit
`8fdd50badcae0bf810ef9967a64a18a7127f8d83` in its own Git history, so a full
clone of this repository is sufficient.

```sh
git -c core.autocrlf=false clone --recurse-submodules --branch v00.13.02 https://github.com/petronushowcore-mx/TECTONICA.git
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
root files against the commit, checks all layer pins, fetches each Spectrum
commit that the Delta E source record names, which must be in the history of
the release commit, and runs the ordinary launcher in that checkout. It checks the snapshot again before writing the new
receipt. The receipt records the checked Spectrum file hashes, the thirteen
layer bindings, the historical Spectrum commits it fetched, interpreter version,
launcher arguments, exit status and SHA-256
of the exact stdout and stderr bytes. Its schema is `spectrum.release-run.v2`:
v1 named only the base in the string `historical_spectrum_commit`, v2 lists
every fetched commit in `historical_spectrum_commits`, so a reader of v1 reads
the list instead. Specify a new receipt path outside the
checkout: a path that exists in any form, a dangling or looping link
included, is refused before any source check. An exit code of zero in the receipt records a successful launch.
The launcher output includes absolute paths under the temporary checkout, so
the stream hashes identify the bytes of that one launch and differ between two
honest launches; compare repeated launches by their source hashes, layer
bindings and exit status, and by both streams after the temporary checkout
path is replaced by one placeholder: an honest repeat then leaves no
difference, so a changed reported result shows there. The receipt is written to a new file with a short
random name beside it, drawn again when it would equal the receipt's own
name in any letter case, and published with a hard link, which never replaces an
existing file, so the receipt path holds either nothing or a complete receipt.
The temporary file is removed after the link and after a write that fails
inside the process, when it can be; a removal that fails is named on stderr
while stderr can be written, and a published receipt stays published while a
failed write or a refused link keeps its own error. A process stopped during the write can leave the temporary file, never
a partial receipt. A later run draws a new name; a draw that names a file
already present refuses, at odds of one in 2**64 for each such file. The receipt
directory must support hard links.

The [witness-routing adapter](../layers/WitnessRoutes/README.md) adds a finite
observer projection for callers that have verified route readings. Its native
acceptance tests use the same pinned Delta E and Crown 2 checkout.
