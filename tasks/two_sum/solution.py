def two_sum(nums: list[int], target: int) -> tuple[int, int]:
    # bug: checks whether the current value itself has been seen
    # before (only catches nums[i] == nums[j]), instead of
    # checking whether the complement (target - n) has been seen
    seen = {}
    for i, n in enumerate(nums):
        if n in seen:
            return (seen[n], i)
        seen[n] = i
    return None
