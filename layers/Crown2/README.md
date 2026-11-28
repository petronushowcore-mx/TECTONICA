# Crown 2 in Spectrum

Crown 2 observes finite histories through three questions. **Mirrors** asks whether a named reading determines an independently supplied property over every history in a declared class. **Warrior III** checks the chosen witness at each transition. **Body IV** compares which histories two channels distinguish. Each result names its scope. These checks establish properties of the supplied finite models. A claim about personal identity, consciousness, or a physical implementation needs further premises.

## From one endpoint to two paths

Spectrum's PoA carrier supplies all length-three switch words over A, B and C from the Identity certificate. The target is preservation of one fixed covector at every switch. The boundary instrument reads the final cycle together with the four cumulative costs. BAA and BCC reach the same boundary and even induce the same composite map. On BAA all three switches preserve the covector. On BCC its selected period is 1, 1, 0, 1. Applying the native covector test to each switch exposes the break, including where the final composite recovers.

Mirrors returns a pair of histories whenever one reading supports opposing verdicts. Body compares the boundary partition to two extensions, one with the period trace and one with the ordered switch labels. The period trace separates BAA from BCC. Across the full catalogue, AAA and ACC still give the same boundary and period trace while yielding different verdicts on uninterrupted preservation. On this catalogue the switch word identifies a history. Its sufficiency follows from that construction. Whether a smaller channel would suffice is a separate question.

The joint witness query asks for one history with the measured boundary, the supplied switch prefix and uninterrupted preservation. With the BAA boundary and the BAA prefix there is a common witness. With the same boundary and the BCC prefix there is none. Each obligation can hold separately.

## One-step Delta E example

Delta E supplies a different population: two compatible pre-action histories and their hypothetical NEAR and FAR successors. The acting channel is its retained permitted transcript. The reference target is whether the Person budget stays strictly positive at all declared prefixes of a hypothetical continuation. Looking back at the root burden is a separately declared observer channel. It cannot be passed to the acting selector.

NEAR can satisfy the budget from one compatible root and exhaust it from the other. A witness pair exposes the ambiguity in the pre-action reading. FAR satisfies this particular budget test in both. The native crossing grant still governs admission. The observer also reports the lack of measured historical transport at this single tick. A hypothetical successor provides evidence for a conditional, not an executed transition.

The PoA catalogue and the Delta E alternatives have distinct carriers and history IDs. The executable correspondence map in [composition.py](composition.py) evaluates both from their respective native sources. Only PoA readings from the same catalogue enter the joint history query.

## Running from the Spectrum root

The integration base is the release tag `v00.13.01` on the `main` branch of
the public TECTONICA history, with Crown 2 as a root-bound tracked tree and the three
source works as pinned submodules. Initialize the eleven pinned submodules as
described in [the assembly guide](../../assembly/README.md). Use the
standard-library Python environment supported by Spectrum.

```sh
python -B crown2_stitch.py
python -B crown2_stitch.py --without-crossing-grant
python -B -m unittest discover -s layers/Crown2 -t .
python -O -B -m unittest discover -s layers/Crown2 -t .
python -B -m layers.Crown2.break_relations
```

The entry point prints one JSON report. `poa` gives the witness along each native path and the channel comparisons. `joint_witnesses` lists actual PoA identifiers. `deltae` gives each conditional budget verdict and the native decision. `observer_reports` contains the three reports bound to the native pulse, snapshot and tick, alongside the comparison of selector inputs before and after collection. `source_bindings` records the host's checked revisions and `correspondence` gives the inputs consumed by each operation.

## Papers and source implementations

- [Mirrors of Whole Trajectories](https://github.com/petronushowcore-mx/Crown-2-Mirrors_of_whole_trajectories/tree/5513da4bfd20e357f1246f3298536ceef5cb614f) supplies the finite fibre criterion and the common-witness obligation.
- [The Thousand-Year Warrior III](https://github.com/petronushowcore-mx/Crown-2-The-Thousand-Year-Warrior-III/tree/e3782212b631f33760209558da7dd2ded46bafdc) supplies the distinction between boundary recovery and preservation across the ordered seams.
- [The Body They Are Building — Part IV](https://github.com/petronushowcore-mx/Crown-2-The-Body-They-Are-Building-Part-IV/tree/5642212f43ce8c208b0b8a5f9b41fdd71023359a) supplies the comparison of observation channels on fixed cases.
