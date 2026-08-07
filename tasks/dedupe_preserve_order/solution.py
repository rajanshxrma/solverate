def dedupe(items: list) -> list:
    # bug: only keeps items that appear exactly once, dropping
    # every element that had a duplicate instead of keeping its
    # first occurrence
    return [item for item in items if items.count(item) == 1]
