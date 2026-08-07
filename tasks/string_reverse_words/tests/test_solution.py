from solution import reverse_words


def test_basic():
    assert reverse_words("the sky is blue") == "blue is sky the"


def test_extra_whitespace():
    assert reverse_words("  hello   world  ") == "world hello"


def test_single_word():
    assert reverse_words("hello") == "hello"


def test_empty():
    assert reverse_words("") == ""


def test_empty_after_strip():
    assert reverse_words("   ") == ""
