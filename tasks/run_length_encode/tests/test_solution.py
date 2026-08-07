from solution import encode


def test_basic():
    assert encode("aaabbc") == "3a2b1c"


def test_no_repeats():
    assert encode("abc") == "1a1b1c"


def test_empty():
    assert encode("") == ""


def test_single_run():
    assert encode("aaaa") == "4a"


def test_single_char():
    assert encode("z") == "1z"
