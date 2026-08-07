from solution import fib


def test_base_cases():
    assert fib(0) == 0
    assert fib(1) == 1


def test_small_values():
    assert fib(2) == 1
    assert fib(3) == 2
    assert fib(5) == 5


def test_larger_value():
    assert fib(10) == 55
    assert fib(20) == 6765


def test_memoized_fast_for_large_n():
    # would blow the recursion budget / take forever if not memoized
    assert fib(200) == 280571172992510140037611932413038677189525
