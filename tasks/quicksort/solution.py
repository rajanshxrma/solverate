def quicksort(arr: list[int]) -> list[int]:
    if len(arr) <= 1:
        return list(arr)
    pivot = arr[0]
    # bug: uses strict < / > so values equal to the pivot are
    # silently dropped from both partitions
    less = [x for x in arr[1:] if x < pivot]
    greater = [x for x in arr[1:] if x > pivot]
    return quicksort(less) + [pivot] + quicksort(greater)
