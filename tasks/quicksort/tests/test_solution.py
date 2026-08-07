from solution import quicksort


def test_basic():
    assert quicksort([3, 1, 2]) == [1, 2, 3]


def test_with_duplicates():
    assert quicksort([5, 3, 5, 1, 3, 5]) == [1, 3, 3, 5, 5, 5]


def test_already_sorted():
    assert quicksort([1, 2, 3, 4]) == [1, 2, 3, 4]


def test_reverse_sorted():
    assert quicksort([5, 4, 3, 2, 1]) == [1, 2, 3, 4, 5]


def test_empty_and_single():
    assert quicksort([]) == []
    assert quicksort([1]) == [1]


def test_all_same():
    assert quicksort([2, 2, 2]) == [2, 2, 2]
