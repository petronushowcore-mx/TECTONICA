# Witness routes in Spectrum

The adapter evaluates verified route readings against a finite catalogue of histories. In the Crown 2 connection, the catalogue consists of the compatible roots of a single Delta E snapshot. The target is the Person prefix-survival verdict for a declared continuation. Readings can narrow the set of possible budget verdicts for the observer.

Each reading carries its lineage, epoch, scale, recipient and witness generation. `receive` checks each edge against the reading permissions. It charges every traversal, including shared edges traversed again, and checks the running budget and elapsed ticks. Exact drift differences determine relative coordinates within each connected component. A trusted reference fixes an absolute coordinate for its component.

`renew_witness` requires a grant for the exact lineage and pair of generations and a separately verified continuity verdict. The successful replacement preserves the lineage and adds the service cost to the accumulated expenditure. The caller supplies the checked grant and evidence and keeps the record of costs already incurred by the live operation.

## Native attachment

With verified route readings, call `attach_witness_observation` in the same source-checked native worker whose bounded example produced the Crown 2 snapshot. Supply the checked Crown 2 report and the route inputs accepted by `budget_witness`: scope, action, readings, allowed edges, approved generations, budget, deadline and the per-root route projections. It computes the report and binds it to the snapshot and tick as a native observer payload. The report names the reading scope (lineage, epoch, scale and recipient) and the witness generation of each reading, in record order. It returns the bound parent and typed observation. This attachment uses the native-only Delta E cycle. The existing selector receives its original permitted view, and the observer can read the report from the collected native entries.

The included examples use declared route fixtures over the native Spectrum histories. Authentication of physical readings, grants and continuity evidence belongs to the caller. The checks exercise a single snapshot and a finite one-step budget comparison.

```sh
python -B -m unittest discover -s layers/WitnessRoutes -t .
python -B -O -m unittest discover -s layers/WitnessRoutes -t .
```
