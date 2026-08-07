from solution import is_palindrome


def test_sentence_with_punctuation():
    assert is_palindrome("A man a plan a canal Panama") is True


def test_not_palindrome():
    assert is_palindrome("hello") is False


def test_empty_string():
    assert is_palindrome("") is True


def test_with_quotes_and_spaces():
    assert is_palindrome("No 'x' in Nixon") is True


def test_single_char():
    assert is_palindrome("a") is True
