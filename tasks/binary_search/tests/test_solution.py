from solution import binary_search


def test_found_middle():
    assert binary_search([1, 3, 5, 7, 9, 11], 7) == 3


def test_found_first():
    assert binary_search([1, 3, 5, 7, 9, 11], 1) == 0


def test_found_last():
    assert binary_search([1, 3, 5, 7, 9, 11], 11) == 5


def test_not_found():
    assert binary_search([1, 3, 5, 7, 9, 11], 4) == -1


def test_empty_array():
    assert binary_search([], 5) == -1


def test_single_element():
    assert binary_search([5], 5) == 0
    assert binary_search([5], 3) == -1
