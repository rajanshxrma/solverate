from solution import dedupe


def test_basic():
    assert dedupe([4, 2, 2, 3, 1, 4]) == [4, 2, 3, 1]


def test_no_duplicates():
    assert dedupe([1, 2, 3]) == [1, 2, 3]


def test_empty():
    assert dedupe([]) == []


def test_strings():
    assert dedupe(["b", "a", "b", "c", "a"]) == ["b", "a", "c"]


def test_input_not_mutated():
    original = [3, 1, 3, 2]
    dedupe(original)
    assert original == [3, 1, 3, 2]
