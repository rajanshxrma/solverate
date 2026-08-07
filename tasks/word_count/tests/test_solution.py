from solution import word_count


def test_basic():
    assert word_count("the cat sat on the mat") == {
        "the": 2,
        "cat": 1,
        "sat": 1,
        "on": 1,
        "mat": 1,
    }


def test_case_insensitive():
    assert word_count("Cat cat CAT") == {"cat": 3}


def test_punctuation_stripped():
    assert word_count("Hello, world! Hello again.") == {
        "hello": 2,
        "world": 1,
        "again": 1,
    }


def test_empty():
    assert word_count("") == {}
