# Contributing

Changes should preserve the separation between exact paper formulas and replaceable computational primitives. Never describe synthetic exercises as empirical validation.

Before submitting a change, run `python -m waitlab.release_check`. New economic claims require a paper-to-code citation, a regression test, and an explicit statement of assumptions. Numerical changes should include boundary, conditioning, convergence, and seed-reproducibility checks where relevant.
