# Changelog

Release numbers have the form `vMAJOR.LAYERS.REVISION`, two digits each. The
middle number counts the published works whose connection the launcher
executes. The last number grows with every release while that count stays the
same, including releases that move a pinned commit, and starts again at `01`
when the count changes.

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
