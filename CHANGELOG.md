# Changelog

Release numbers have the form `vMAJOR.LAYERS.REVISION`, two digits each. The
middle number counts the published works whose connection the launcher
executes. The last number grows with every release while that count stays the
same, including releases that move a pinned commit, and starts again at `01`
when the count changes.

## v00.13.02

This release keeps the composition, the launcher and every pinned commit of
v00.13.01: thirteen works, thirteen source bindings and eleven launcher
children.

- The cover image `assets/layers.webp` is smaller: 10,416,164 bytes instead of
  26,737,728. Every third frame is kept and stored losslessly; each kept frame
  carries the summed duration of the frames it stands for, so the animation
  still runs four seconds and loops. The frame rate falls from about 77 to
  about 26 frames per second.
- The source-archive paragraph of the README describes the archive of this
  release: the files of the release commit and the selected source files of
  the eleven pinned dependencies. The v00.13.01 paragraph described the archive
  of the base release v00.09.02, with its seven dependencies.
- The clone commands name `v00.13.02`.

## v00.13.01

This release adds Delta E, the Crown 2 observer with its three source works
and the witness routes to the composition of v00.09.02, and binds release runs
to verified snapshots.

- Delta E joins as the `layers/DeltaE` submodule, pinned to the published
  NC25-Delta-E at `f76477caa9cbe482a42a8a43797353dfc686d28e`. The tenth
  launcher child, `deltae_stitch.py`, runs the finite Delta E example.
- The Crown 2 observer is the root-bound `layers/Crown2` tree. The eleventh
  launcher child, `crown2_stitch.py`, runs it over the PoA paths and the Delta E
  snapshot. Its three source works join as pinned submodules: Mirrors at
  `5513da4bfd20e357f1246f3298536ceef5cb614f`, Warrior III at
  `e3782212b631f33760209558da7dd2ded46bafdc` and Body IV at
  `5642212f43ce8c208b0b8a5f9b41fdd71023359a`.
- `layers/WitnessRoutes` adds a finite observer projection for callers that
  have verified route readings. Its report names the reading scope (lineage,
  epoch, scale and recipient) and the witness generation of each reading.
- The PoA submodule moves to `659216ec808a765ea686e7a9cca14a6bd12e8f15`. Its
  seam audit requires the enumerated typed words to be distinct and complete
  at every length, lifts every history to exactly one occurrence per position
  `k`, carrying schema `k` from time `k` to `k + 1` as exact integers and read
  field by field,
  checks that the acting view and the recorded snapshot each equal the
  history's first source followed by every seam's destination on every
  enumerated history, that the emission computed from the membership word equals the
  uninterrupted verdict on every enumerated history, and that the recorded
  seam identifiers and membership bits each equal the history's own, in order,
  with every recorded bit an exact integer.
  The audit keeps its 29 named checks and its certificate byte for byte, and
  writes the certificate atomically through a temporary file with a short
  random name, drawn again when it equals the destination's name in any
  letter case; a warning about a temporary file that cannot be removed leaves
  the write error as the reported one. Its bundle gate reads the optimisation level inside each
  entry-point run while an inherited `PYTHONOPTIMIZE` is set, and applies
  fifteen mutations and one negative control.
- The Delta E adapter compares each Spectrum file that Delta E records with
  the blob at the commit its row names and with the working tree; the two
  copies of the root `tectonica.py` keep the historical base commit and are
  compared with its blob only. A row must name a commit: a tree that holds
  the same file is refused, and a commit without the file is named with
  Git's own message. A change to one of those files stops the
  Delta E and Crown 2 children until a Spectrum commit holds the new bytes,
  Delta E records them under that commit and a later Spectrum commit pins
  that Delta E revision together with the Crown 2 native profile digest;
  the README states this. The Double Fibre judge and
  battery took that path in this release: Delta E records them under
  `1fd0de2c1a79dfdabfdee2e0bff01a2c220dcf1b`. The battery requires one fibre
  row per attained value, so a false row cannot hide behind a correct one with
  the same visible value, and the judge runs twelve cases.
- Several checks of the existing connections now compare against independent
  facts or the subject's own data. A new host test module,
  `test_double_fibre_capture.py`, checks the captured BCC criterion pair
  against the literal `(0, 1)` and every captured pair against a separate PoA
  history record. The recomposition fold report compares the macro-edge trace
  with the chain directly, so it does not rest on a complete route existing:
  with no complete route, that comparison decides the report.
  Severance entropy is computed from the exact posterior in decimal
  arithmetic: the weighting and the sum round every operation to 80
  significant digits, each difference `ln q − ln n` is taken with at least as
  many extra digits as `q` has, plus ten, so a completion whose posterior is
  close to 1 keeps its contribution, and the result is converted to binary64
  once. A computed entropy below
  `2^-1075`, half the smallest positive binary64 value, prints as `0.0`; an
  exact value very close to the midpoint between two binary64 values can round
  to the other one. The exact posterior still lists every completion. The canonical
  common-control obstruction and the stationary common witness are checked on
  the fixture's own data, and the unsupported-fixture check also submits an
  undeclared fixture that only the declaration can refuse. The `full_profile`
  check compares the projection with the documented fields. The Common Control
  breaker reports its 26 runs as 20 mutation detections, 4 control runs and 2
  baselines. The two mutation runners accept the deletion control only on the
  adapter's own `TEETH_COUNT` refusal. The Person and Double Fibre mutation
  judges credit a change only when its first red check completed with a false
  verdict; a check that raised is reported and not credited. Person's refusal
  helper passes a refusal with another reason on as an error, and its break
  runner shows such a refusal reported, not credited. The Double Fibre
  pin check takes only the missing-pin refusal as its verdict, and the
  recomposition refusal helper and the common-control target check pass any
  other exception or refusal on as an error; the recomposition mutation that
  removed the complete-mapping refusal, which was caught only by the
  injectivity refusal that followed, now completes the map with fresh
  vertices, so the attachment is accepted and the check reports it. The
  injectivity and fresh-interior mutations likewise repair the map instead of
  refusing it, since removing either refusal alone only changes the reason the
  map is refused, and the graph-contract check first tries, for each guard, an
  input that only that guard refuses. The Person adapter checks the
  selected route on the route itself instead of enumerating every route of
  the graph.
- The launcher tests check the exact ordered list of the eleven child
  commands. The release receipt tests read back the historical commits and the
  stream hashes of a written receipt and stage a release whose historical commit differs from the release
  commit. A Crown 2 test reads the published joint witness answer for the BCC
  query, and another asks for the AAA prefix at two boundaries, so the answer
  depends on the boundary supplied. The witness-route filter reads a one-shot
  record for every case.
- The launcher checks the thirteen source bindings, each pin and a clean
  working tree for each dependency, before the eleven children run.
- `release_run.py` requires a clean root, makes a temporary checkout from local
  Git sources, verifies it against the commit, runs the launcher there and
  writes a receipt with the checked file hashes, the thirteen layer bindings,
  every historical Spectrum commit it fetched and the hashes of the exact
  output; its schema is `spectrum.release-run.v2`, whose list
  `historical_spectrum_commits` replaces the single base of v1. Each such
  commit must be a full commit id in the history of the release commit, and
  a source record that is not a list, or has a row without a string work and
  revision, is refused by name; the direct Delta E and Crown 2 commands refuse
  a row without a string work, revision, file, path and sha256 by name before
  any of its fields is used. The receipt is written to a temporary
  file with a short random name, drawn again when it equals the receipt's
  own name in any letter case, and published with a hard link that never replaces an existing
  file; a temporary file that cannot be removed is named while stderr can be
  written, and changes neither the result of a published receipt nor the
  error of a failed one. The receipt path must not exist in any form, a
  dangling or looping link included, before any source check. Every Spectrum
  commit that the Delta E source record names must be in the history of the
  release commit, and the temporary checkout fetches each of them.
- Git 2.45 or newer is required.
- The README cover shows the new composition.
- The composition connects thirteen published works through thirteen source
  bindings and eleven launcher children: the nine works of v00.09.02, Delta E
  and the three Crown 2 source works. Its middle number, `13`, equals that
  count, and its last number starts again at `01`. The thirteen are published
  works, counted apart from the source bindings and the launcher children:
  Delta E runs as its own launcher child, and the Crown 2 observer executes
  finite correspondences to Mirrors of Whole Trajectories (M1 and section 5),
  The Thousand-Year Warrior III (C3–C4) and The Body They Are Building — Part IV
  (sections 2–4), listed in `layers/Crown2/composition.py`.
- The middle number moves from `09` to `13` in one step. The four new works
  are combined into this one release instead of being added one release at a
  time, so the numbers `10`, `11` and `12` belong to no release.

## v00.09.02

The composition is unchanged: the launcher, the adapters, the tests and every
pinned commit are those of v00.09.01, with the same nine works, eight source
bindings and nine launcher children. This release corrects how the release is
described.

- The README states what the release source archive is: the signed record of
  the release bytes, without Git metadata. In an extracted archive the launcher
  refuses with status 2, because it verifies its bindings through Git; the
  local tests and Probe VI run there. The v00.09.01 release page did not say
  this.
- The release provenance file states that the archive and `SHA256SUMS` carry
  detached signatures and that `SHA256SUMS` covers the provenance file itself.
  The v00.09.01 file read «prepared unsigned source package», a status written
  before signing and published unchanged beside the signatures.
- README passages written for v00.09.01 as the current release now say that
  v00.09.01 added NCNC and first released this composition, and that v00.09.02
  keeps its nine works.

## v00.09.01

- The NCNC formal/bridge pair is added as one work under its shared DOI,
  10.17605/OSF.IO/NC9WH. The gitlink `layers/NCNC` is the eighth source
  binding; it pins the pair's shared executable companion at
  `f93e44c162c8143c5c45fb7c558784ce6f5ff7a5`.
- `ncnc_adapter.py` loads the four pinned NCNC modules from verified source
  bytes as one bound package. `ncnc_stitch.py` runs as the ninth launcher
  child and checks seven named predicates of one contextual-assurance
  connection on a finite PoA catalogue: authenticated recurrence and
  wear-dependent viability.
- The composition connects nine published works through eight source bindings
  and nine launcher children.
- The README separates each source work from the Spectrum layer it supplies.
  The animation and the static diagram add an NCNC contextual-assurance panel
  and keep every earlier panel.
- NCNC tests cover the bound package and its provenance, refusal before the
  catalogue, a refusal raised by the native engine, and cleanup after an
  exception or a failed result. The launcher tests include the eighth binding
  and the ninth child, and accept every `-O` level the launcher forwards. The
  Identity and PoA integration tests expect NCNC among the selected commits.
- README and INTEGRATION describe `break_common_control_stitch.py`, which
  v00.07.01 shipped without a description.
- LICENSE and README state that commercial use, sharing of derivative works and
  embedding in commercial products or services require a separate written
  commercial licence from the author; the CC BY-NC-ND 4.0 terms and the MIT
  licence of `layers/ProbeVI` are unchanged.

## v00.07.01

This entry was added with v00.09.01; v00.07.01 was published without one.

- Individual Viability Does Not Compose (Probe VI) is included as an MIT
  companion in the ordinary tracked tree `layers/ProbeVI`, pinned by the root
  commit. The Double Fibre of Verification is added as a pinned repository.
- `common_control_stitch.py` compares three fixed controlled fixtures through
  PoA observation fibres; `double_fibre_stitch.py` evaluates declared history
  and criterion worlds. They run as the seventh and eighth launcher children.
- That composition connects eight published works through seven source
  bindings and eight launcher children. Its middle number, `07`, is one less
  than that count.

## v00.06.01

- The Person Is Not a Sum is added as a fifth pinned repository.
  `person_stitch.py` projects selected complete recomposition routes into its
  exact window API and reports capacity, every prefix budget, final and whole
  survival, and the first crossing's index and declared coordinate.
- The current composition connects six published works and runs six launcher
  children. The Person child runs eight explicit checks; twelve copied adapter
  mutations verify their named first failures in both normal Python and `-O`.
- Dependency fixtures include Person, and source-buffer tests cover its verified
  bytes, one-read execution, module conflicts and child refusal status.

## v00.05.01

Five published works are connected. Four are pinned layers: ONTOΣ XIV, ONTOΣ
XV, Identity Does Not Drift and The Physics of Abstraction. Severance Defect
and the Binding Functional is connected through a local adapter, without a
pinned repository. The XIV and XV commits are the same as in v0.1.0.

Added since v0.1.0:

- Identity Does Not Drift as a pinned layer. `identity_stitch.py` assigns its
  channel-schedule costs to a separate accounting path, compares them with XIV
  burdens at every prefix and reports transport diagnostics.
- The Physics of Abstraction as a pinned layer. `poa_stitch.py` audits which
  declared observations of the 27 finite three-switch histories determine the
  preservation target.
- `recomposition_stitch.py`: finite cut, fold and typed replacement on the
  pinned accounting carrier, with an ordered window trace kept separately from
  aggregate burden. It runs 16 checks; `break_recomposition_stitch.py` runs 34
  copied model mutations and controls in normal Python and `-O`.
- `severance_stitch.py`: a finite catalogue for capacity hiding and
  directed-edge deletion, with separate functional, posterior-entropy,
  prior-weighted mean and whole-catalogue reconstruction outputs. It runs 11
  checks; `break_severance_stitch.py` runs 14 copied model mutations and
  controls in normal Python and `-O`.
- The launcher runs five children in order and stops at the first failure.
  The recomposition and Severance children refuse when the number of checks
  actually executed differs from the declared count.

The two new adapters are local finite examples. They add no dependency, access
control or isolation boundary, and they do not establish physical duration,
physical deletion or whole-system identity.

## v0.1.0

First release: Tectonica Spectrum with the executable XIV/XV connection. It
predates the numbering above, under which it would read `v00.02.01`; the tag
is kept unchanged.
