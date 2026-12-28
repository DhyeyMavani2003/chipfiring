# Example drivers

This directory contains runnable examples for the repository. The first two
non-interactive drivers have saved expected-output files in `expected/`.

- `graph_orientation_example.py` is a non-interactive driver with expected console output in `expected/graph_orientation_example.txt`.
- `example_sequence_vs_laplacian.py` is a non-interactive driver with expected console output in `expected/example_sequence_vs_laplacian.txt`.
- `ewd_visualization_example.py` launches the interactive EWD visualization.
- `chain_of_cycles_gonality.py` compares computed and expected gonalities for
  1024 genus-5 chains of cycles. The full default run can take several hours;
  use `python examples/chain_of_cycles_gonality.py --limit 2` for a smoke test.
  Pass `--lengths 2,3,4,5` to choose the cycle lengths included in the
  five-cycle product.
- `platonic_solids_figures.py` renders the five Platonic solid graphs (from
  `CFPlatonicSolids.py`) to `docs/_static/platonic_solids/*.png`, used by
  `docs/api/platonic_solids.rst`. Requires `matplotlib` (a docs-only
  dependency, see `requirements.docs.txt`); re-run it after changing any of
  the solid generators.

From the repository root, run the two deterministic drivers and compare their
output with:

```sh
make check-example-outputs
```

The command exits nonzero if either saved output changes or if the two-case
chain-of-cycles smoke test disagrees with the expected gonality formula.
