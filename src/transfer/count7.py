"""Ten independently enumerable discrete-counting prompts for round seven."""
from itertools import combinations, permutations, product


def _count_seats(foil=False):
    # Fix A to remove rotational duplicates; clockwise direction remains distinct.

    total = 0
    for tail in permutations("BCDEFG"):
        s = "A" + "".join(tail)
        if s.index("C") < s.index("D") and s.index("E") < s.index("F"):
            if foil or (s[1] != "B" and s[-1] != "B"):
                total += 1
    return total


def _count_partitions(foil=False):
    # Labeled people; each unordered split is represented by the side containing A.
    people = "ABCDEFGH"
    n = 0
    for left in combinations(people[1:], 3):
        a = frozenset(("A",) + left)
        b = frozenset(people) - a
        if sum(x in a for x in "BCDE") == 2:
            if foil or not ({"B", "C"} <= a or {"B", "C"} <= b):
                n += 1
    return n


def _count_orderings(foil=False):
    # Eight distinct books, all used once.
    n = 0
    for p in permutations("ABCDEFGH"):
        ix = {x: p.index(x) for x in p}
        if ix["A"] < ix["D"] and abs(ix["B"] - ix["C"]) != 1:
            if p[0] in ("EFG" if foil else "EFGH"):
                n += 1
    return n


def _count_subsets(foil=False):
    n = 0
    for s in combinations(range(1, 15), 5):
        if sum(x % 3 == 0 for x in s) == 2 and all(y-x > 1 for x, y in zip(s, s[1:])):
            if foil or ((1 in s) != (14 in s)):
                n += 1
    return n


def _count_colorings(foil=False):
    # Properly color a fixed graph: a 4-cycle with a hub joined to all rim vertices.
    edges = {(i, (i+1) % 4) for i in range(4)} | {(i, 4) for i in range(4)}
    n = 0
    for c in product(range(3), repeat=5):
        if all(c[i] != c[j] for i, j in edges):
            if foil or c[0] != 0:
                n += 1
    return n


def _count_pairings(foil=False):
    # Recursively form unlabeled pairs by always pairing the first remaining person.
    def rec(rem):
        if not rem:
            return [()]
        x = rem[0]
        out = []
        for j in range(1, len(rem)):
            y = rem[j]
            if not foil and {x, y} == {"A", "F"}:
                continue
            rest = rem[1:j] + rem[j+1:]
            out.extend(((x, y),) + q for q in rec(rest))
        return out
    return len(rec(tuple("ABCDEF")))


def _count_words(foil=False):
    # Distinct permutations of the multiset A,A,B,B,C,D.
    n = 0
    for p in set(permutations("AABBCD")):
        if all(x != y for x, y in zip(p, p[1:])) and p[0] != "A":
            if foil or p[-1] != "D":
                n += 1
    return n


def _count_triples(foil=False):
    # Split nine people into three unlabeled groups of three; order groups by their minima.
    n = 0
    people = tuple(range(1, 10))
    for a in combinations(people, 3):
        ra = tuple(x for x in people if x not in a)
        for b in combinations(ra, 3):
            c = tuple(x for x in ra if x not in b)
            if not (a[0] < b[0] < c[0]):
                continue
            if sum(x % 2 for x in a) >= 1 and sum(x % 2 for x in b) >= 1 and sum(x % 2 for x in c) >= 1:
                if foil or not ({1, 2} <= set(a) or {1, 2} <= set(b) or {1, 2} <= set(c)):
                    n += 1
    return n


def _count_sequences(foil=False):
    # Six-symbol strings from {0,1,2}; exactly two 2s and no equal neighbors.
    n = 0
    for p in product(range(3), repeat=6):
        if p.count(2) == 2 and all(x != y for x, y in zip(p, p[1:])):
            if foil or p[0] != p[-1]:
                n += 1
    return n


def _count_grid(foil=False):
    # Three colors on a 2x4 ladder: horizontal and vertical neighbors differ.
    n = 0
    for p in product(range(3), repeat=8):
        ok = all(p[r*4+c] != p[r*4+c+1] for r in range(2) for c in range(3))
        ok &= all(p[c] != p[4+c] for c in range(4))
        if ok and ((p[0] == 0 and p[7] == 1) if foil else p[0] != p[7]):
            n += 1
    return n


CASES = {
    "round_table": ("Seven distinct people A through G sit around a circular table. Rotations count as the same seating, but clockwise and counterclockwise orders count separately. C must sit somewhere clockwise before D, and E must sit somewhere clockwise before F, reading clockwise from A. B may not sit next to A. How many seatings are possible?", _count_seats(), _count_seats(True), "忽略 B 不能与 A 相邻的限制。"),
    "balanced_split": ("How many ways can A through H be split into two unlabeled groups of four, with exactly two of B, C, D, and E in each group, and with B and C in different groups?", _count_partitions(), _count_partitions(True), "允许 B 和 C 同组。"),
    "book_order": ("Eight distinct books A through H are placed in a row. A must be somewhere before D, B and C cannot be adjacent, and the first book must be one of E, F, G, or H. How many orders are possible?", _count_orderings(), _count_orderings(True), "误把首本允许集合 E、F、G、H 缩成 E、F、G。"),
    "spaced_subset": ("Choose five distinct integers from 1 through 14. Exactly two chosen numbers must be divisible by 3, no two chosen numbers may be consecutive, and exactly one of 1 and 14 must be chosen. How many choices are possible?", _count_subsets(), _count_subsets(True), "把恰好一个端点误作端点条件不受限。"),
    "hub_coloring": ("A graph has vertices 1 through 4 on a cycle, plus vertex 5 joined to every cycle vertex. Color each vertex with one of three named colors (red, green, blue). Adjacent vertices must have different colors, and vertex 1 cannot use red. How many colorings are possible?", _count_colorings(), _count_colorings(True), "忽略顶点 1 不能染红的限制。"),
    "pairing": ("Six distinct people A through F are divided into three unordered pairs. A and F may not be paired together. How many pairings are possible?", _count_pairings(), _count_pairings(True), "允许 A 与 F 配成一对。"),
    "multiset_word": ("How many distinct arrangements of the letters A, A, B, B, C, D have no identical adjacent letters, start with a letter other than A, and end with a letter other than D?", _count_words(), _count_words(True), "忽略末位不能是 D 的限制。"),
    "three_groups": ("Split people 1 through 9 into three unlabeled groups of three. Each group must contain at least one odd-numbered person, and people 1 and 2 must be in different groups. How many splits are possible?", _count_triples(), _count_triples(True), "允许 1 和 2 同组。"),
    "ternary_strings": ("How many length-six strings over {0, 1, 2} contain exactly two 2s, have no equal adjacent symbols, and have different first and last symbols?", _count_sequences(), _count_sequences(True), "忽略首尾符号必须不同。"),
    "ladder_coloring": ("Color the eight vertices of a 2-by-4 ladder graph with red, green, and blue. Every pair of vertices joined by an edge must have different colors, and the top-left and bottom-right vertices must have different colors. How many colorings are possible?", _count_grid(), _count_grid(True), "误把端点颜色不同读成左上红色且右下绿色。"),
}

_SOLVERS = {
    "round_table": _count_seats,
    "balanced_split": _count_partitions,
    "book_order": _count_orderings,
    "spaced_subset": _count_subsets,
    "hub_coloring": _count_colorings,
    "pairing": _count_pairings,
    "multiset_word": _count_words,
    "three_groups": _count_triples,
    "ternary_strings": _count_sequences,
    "ladder_coloring": _count_grid,
}


def verify():
    assert len(CASES) == len(_SOLVERS) == 10
    for key, (prompt, good, bad, reason) in CASES.items():
        assert prompt and reason and isinstance(good, int) and isinstance(bad, int)
        assert good >= 0 and bad >= 0 and good != bad, key
        assert len(str(good)) == len(str(bad)), key
        assert (good, bad) == (_SOLVERS[key](False), _SOLVERS[key](True)), key
    return True


if __name__ == "__main__":
    verify()
    for key, (_, good, bad, _) in CASES.items():
        print(key, good, bad)
