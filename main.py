"""Exact minimum set cover for a batch of instances.

Contract (from the kit RULES): read the single /input/<id>.in file
(MAKEFUN_INPUT_DIR overrides the directory for local grading), write
/output/<id>.out with one line per instance: the fewest subsets whose
union is the whole universe, or -1 when some element is in no subset.
Input: T, then per instance "U M" and M lines "k e1 ... ek".

Method, per instance, with subsets as Python int bitmasks:
  * drop empty/duplicate subsets and subsets dominated by a larger one
    (a dominated subset is never needed in a minimum cover);
  * renumber elements by (degree, conflict size) ascending, so the
    lowest set bit of the uncovered mask is a rarest uncovered element;
  * upper bound from the greedy cover, lower bound from the largest
    subset sizes, U / max size, and a packing bound (elements no two of
    which share a subset each need a distinct subset);
  * if the bounds meet, that is the optimum; otherwise decide
    "coverable with k subsets?" for k = lower, lower+1, ... by
    depth-first search branching on a rarest uncovered element (every
    cover uses one of the subsets containing it), pruned by the packing
    bound and by the largest gain still possible, with failed uncovered
    masks memoised.  The first feasible k is the exact minimum; if no
    k below the greedy bound is feasible, the greedy bound is optimum.
No approximation is ever returned: the search only prunes states that
provably cannot be covered within the remaining subsets.

Edge cases follow the contract literally: empty subsets are ignored,
duplicate subsets collapse, a universe of one element needs one subset
containing it (or -1), and an element in no subset makes the whole
instance -1 before any search starts.  The solver is deterministic:
every ordering above is a function of the input alone, with mask value
breaking ties, so repeated runs write byte-identical output.
"""

import os

BIT_INDEX = {1 << i: i for i in range(64)}


def solve_instance(universe_size, subsets):
    full = (1 << universe_size) - 1
    masks = list({m for m in subsets if m})
    union = 0
    for m in masks:
        union |= m
    if union != full:
        return -1

    # Sort by size descending (mask value breaks ties, for determinism),
    # then keep only subsets not contained in a strictly larger kept one.
    # Equal-size subsets can only dominate an identical subset, already
    # removed by the set above, so they need no check.
    masks.sort(reverse=True)
    masks.sort(key=int.bit_count, reverse=True)
    kept = []
    larger = 0
    previous_size = None
    for m in masks:
        size = m.bit_count()
        if size != previous_size:
            larger = len(kept)
            previous_size = size
        for other in kept[:larger]:
            if m | other == other:
                break
        else:
            kept.append(m)
    masks = kept
    sizes = [m.bit_count() for m in masks]  # descending
    max_size = sizes[0]

    # Degree and conflict set (elements sharing a subset) per element.
    degree = [0] * universe_size
    conflict = [0] * universe_size
    for m in masks:
        rest = m
        while rest:
            bit = rest & -rest
            element = BIT_INDEX[bit]
            degree[element] += 1
            conflict[element] |= m
            rest ^= bit

    # Renumber: rarest element first, so the lowest set bit of any
    # uncovered mask is a minimum-degree uncovered element.
    order = sorted(
        range(universe_size),
        key=lambda e: (degree[e], conflict[e].bit_count()),
    )
    new_id = [0] * universe_size
    for position, element in enumerate(order):
        new_id[element] = position
    renumbered = []
    for m in masks:
        x = 0
        rest = m
        while rest:
            bit = rest & -rest
            x |= 1 << new_id[BIT_INDEX[bit]]
            rest ^= bit
        renumbered.append(x)
    masks = renumbered

    # Subsets containing each element (largest first) and, per element,
    # the complement of its conflict set for the packing bound.
    containing = [[] for _ in range(universe_size)]
    not_conflict = [~0] * universe_size
    for m in masks:
        not_m = ~m
        rest = m
        while rest:
            bit = rest & -rest
            element = BIT_INDEX[bit]
            containing[element].append(m)
            not_conflict[element] &= not_m
            rest ^= bit
    containing = tuple(
        tuple(sorted(group, key=int.bit_count, reverse=True))
        for group in containing
    )
    not_conflict = tuple(not_conflict)

    # Greedy upper bound: repeatedly take the subset covering the most
    # still-uncovered elements (first such subset on ties, which the
    # descending-size order makes the largest).  This is only a bound;
    # the decision search below proves the exact minimum.
    uncovered = full
    upper = 0
    while uncovered:
        best_gain = -1
        best = 0
        for m in masks:
            gain = (m & uncovered).bit_count()
            if gain > best_gain:
                best_gain = gain
                best = m
        uncovered &= ~best
        upper += 1

    # Lower bounds: fewest largest subsets whose sizes reach U, and a
    # greedy packing of pairwise conflict-free elements.
    lower = 0
    covered_by_size = 0
    while covered_by_size < universe_size:
        covered_by_size += sizes[lower]
        lower += 1
    packing = 0
    rest = full
    while rest:
        packing += 1
        rest &= not_conflict[BIT_INDEX[rest & -rest]]
    if packing > lower:
        lower = packing
    if lower >= upper:
        return upper

    failed = {}

    def coverable(uncovered, remaining,
                  containing=containing, not_conflict=not_conflict,
                  failed=failed, max_size=max_size):
        if not uncovered:
            return True
        count = uncovered.bit_count()
        if count > remaining * max_size:
            return False
        element = BIT_INDEX[uncovered & -uncovered]
        if remaining == 1:
            for m in containing[element]:
                if m & uncovered == uncovered:
                    return True
            return False
        if failed.get(uncovered, -1) >= remaining:
            return False
        # Packing bound: pairwise conflict-free uncovered elements each
        # need a distinct remaining subset.
        packed = 0
        rest = uncovered
        while rest:
            packed += 1
            if packed > remaining:
                failed[uncovered] = remaining
                return False
            rest &= not_conflict[BIT_INDEX[rest & -rest]]
        # A chosen subset must gain enough that the rest can still fit.
        need = count - (remaining - 1) * max_size
        for m in containing[element]:
            if need > 1 and (m & uncovered).bit_count() < need:
                continue
            if coverable(uncovered & ~m, remaining - 1):
                return True
        failed[uncovered] = remaining
        return False

    for k in range(lower, upper):
        if coverable(full, k):
            return k
    return upper


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = sorted(os.listdir(input_dir))
    input_name = next(name for name in names if name.endswith(".in"))
    with open(os.path.join(input_dir, input_name), "rb") as handle:
        numbers = list(map(int, handle.read().split()))

    answers = []
    index = 1
    for _ in range(numbers[0]):
        universe_size = numbers[index]
        subset_count = numbers[index + 1]
        index += 2
        subsets = []
        for _ in range(subset_count):
            k = numbers[index]
            index += 1
            mask = 0
            for element in numbers[index:index + k]:
                mask |= 1 << element
            index += k
            subsets.append(mask)
        answers.append(str(solve_instance(universe_size, subsets)))

    output_name = input_name[:-3] + ".out"
    with open(os.path.join(output_dir, output_name), "w") as handle:
        handle.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
