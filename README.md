![](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918.svg)
![](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/coffteaaa03/exact-set-cover/rank.svg)
![](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/coffteaaa03/exact-set-cover/reward.svg)

# Exact Set Cover Benchmark (Python)

Entry for the make.fun bounty
[Exact Set Cover Benchmark (Python)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918).

Exact minimum set cover for a batch of instances, as fast as possible.

`main.py` reads the single `/input/<id>.in` file (the directory can be
overridden with `MAKEFUN_INPUT_DIR` for local grading) and writes
`/output/<id>.out` (`MAKEFUN_OUTPUT_DIR` likewise), one line per
instance: the fewest subsets covering the universe, or `-1` when some
element belongs to no subset.

Method: subsets as bitmasks; dominated subsets removed; elements
renumbered rarest-first; greedy upper bound against size and packing
lower bounds; remaining gap closed by an exact depth-first decision
search (branch on a rarest uncovered element, packing-bound pruning,
memoised failures) for increasing k. No approximation is returned.

Python 3.13, standard library only.
