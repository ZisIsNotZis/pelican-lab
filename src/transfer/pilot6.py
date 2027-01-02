CASES = {
    "binary_strings": (
        "How many binary strings of length 12 contain exactly three 1s, have no two 1s in consecutive positions, and have 0 in both the first and last positions?",
        56,
        84,
        "漏掉末位必须为0的限制。",
    ),
    "endpoint_subset": (
        "How many 4-element subsets of {1, 2, ..., 12} contain no two consecutive integers and contain exactly one of 1 and 12?",
        70,
        91,
        "把恰好一个端点误读为至少一个端点。",
    ),
    "constrained_permutations": (
        "Seven distinct letters A, B, C, D, E, F, and G are arranged in a row, using each exactly once. How many arrangements have A and B not next to each other, have C somewhere to the left of D, and have E at one of the two ends?",
        480,
        960,
        "漏掉C在D之前的限制。",
    ),
    "bounded_lattice_paths": (
        "A path goes from (0, 0) to (7, 6) using only unit steps east or north. At every point along the path, its y-coordinate is at most its x-coordinate. The path has exactly three turns, where a turn is a change from east to north or north to east. How many such paths are there?",
        20,
        60,
        "满足步数与转弯数，但漏掉全程不得越过y=x。",
    ),
}


def verify():
    from itertools import combinations, permutations
    def check(key, population, condition, stricter):
        eligible = [x for x in population if condition(x)]
        assert (sum(stricter(x) for x in eligible), len(eligible)) == CASES[key][1:3], key

    def spaced(t):
        return all(b-a > 1 for a,b in zip(t,t[1:]))
    check('binary_strings', combinations(range(1,13),3),
          lambda t: spaced(t) and 1 not in t, lambda t: 12 not in t)
    check('endpoint_subset', combinations(range(1,13),4),
          lambda t: spaced(t) and (1 in t or 12 in t), lambda t: (1 in t) != (12 in t))
    check('constrained_permutations', permutations('ABCDEFG'),
          lambda t: abs(t.index('A')-t.index('B')) > 1 and 'E' in (t[0],t[-1]),
          lambda t: t.index('C') < t.index('D'))
    paths = [tuple(i in north for i in range(13)) for north in combinations(range(13),6)]
    check('bounded_lattice_paths', paths,
          lambda t: sum(a!=b for a,b in zip(t,t[1:]))==3,
          lambda t: all(2*sum(t[:i])<=i for i in range(1,14)))
