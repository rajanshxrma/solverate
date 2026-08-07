from solution import flatten


def test_simple_nesting():
    assert flatten([1, [2, 3], [4, [5, 6]]]) == [1, 2, 3, 4, 5, 6]


def test_already_flat():
    assert flatten([1, 2, 3]) == [1, 2, 3]


def test_empty():
    assert flatten([]) == []


def test_deep_nesting():
    assert flatten([[1, [2, [3, [4]]]]]) == [1, 2, 3, 4]


def test_empty_sublists():
    assert flatten([1, [], [2, []], 3]) == [1, 2, 3]
