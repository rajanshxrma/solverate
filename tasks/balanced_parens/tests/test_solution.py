from solution import is_balanced


def test_simple_balanced():
    assert is_balanced("()") is True
    assert is_balanced("([]{})") is True


def test_unbalanced():
    assert is_balanced("(]") is False
    assert is_balanced("([)]") is False


def test_with_other_characters():
    assert is_balanced("foo(bar[baz]{qux})") is True


def test_unclosed():
    assert is_balanced("(()") is False


def test_empty():
    assert is_balanced("") is True


def test_no_brackets():
    assert is_balanced("hello world") is True
