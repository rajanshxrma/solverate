from solution import gcd_lcm


def test_basic():
    assert gcd_lcm(12, 18) == (6, 36)


def test_coprime():
    assert gcd_lcm(7, 13) == (1, 91)


def test_one_divides_other():
    assert gcd_lcm(4, 8) == (4, 8)


def test_equal_values():
    assert gcd_lcm(9, 9) == (9, 9)


def test_with_one():
    assert gcd_lcm(1, 5) == (1, 5)
