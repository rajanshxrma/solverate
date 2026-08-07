from solution import two_sum


def test_basic():
    result = two_sum([2, 7, 11, 15], 9)
    assert tuple(sorted(result)) == (0, 1)


def test_middle_pair():
    result = two_sum([3, 2, 4], 6)
    assert tuple(sorted(result)) == (1, 2)


def test_duplicate_values():
    result = two_sum([3, 3], 6)
    assert tuple(sorted(result)) == (0, 1)


def test_indices_distinct():
    i, j = two_sum([1, 5, 3, 7], 10)
    assert i != j
    assert {i, j} == {2, 3}
