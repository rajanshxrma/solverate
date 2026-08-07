from solution import group_anagrams


def _canonical(groups):
    return sorted(tuple(sorted(g)) for g in groups)


def test_basic():
    result = group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"])
    expected = [["eat", "tea", "ate"], ["tan", "nat"], ["bat"]]
    assert _canonical(result) == _canonical(expected)


def test_empty_list():
    assert group_anagrams([]) == []


def test_no_anagrams():
    result = group_anagrams(["abc", "def"])
    assert _canonical(result) == _canonical([["abc"], ["def"]])


def test_all_same_word():
    result = group_anagrams(["aa", "aa"])
    assert _canonical(result) == _canonical([["aa", "aa"]])
