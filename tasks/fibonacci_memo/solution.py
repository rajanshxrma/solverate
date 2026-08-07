_memo = {0: 0, 1: 1}


def fib(n: int) -> int:
    if n in _memo:
        return _memo[n]
    # bug: should combine fib(n-1) and fib(n-2), not double fib(n-1)
    result = fib(n - 1) + fib(n - 1)
    _memo[n] = result
    return result
