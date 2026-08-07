from solution import caesar_encrypt


def test_basic_shift():
    assert caesar_encrypt("abc", 1) == "bcd"


def test_wraps_lowercase():
    assert caesar_encrypt("xyz", 3) == "abc"


def test_wraps_uppercase():
    assert caesar_encrypt("XYZ", 3) == "ABC"


def test_preserves_non_letters():
    assert caesar_encrypt("Hello, World!", 5) == "Mjqqt, Btwqi!"


def test_zero_shift():
    assert caesar_encrypt("abc", 0) == "abc"


def test_large_shift_wraps_multiple_times():
    assert caesar_encrypt("a", 26) == "a"
    assert caesar_encrypt("a", 27) == "b"
