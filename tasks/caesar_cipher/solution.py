def caesar_encrypt(s: str, shift: int) -> str:
    result = []
    for ch in s:
        if ch.isalpha():
            base = ord('A') if ch.isupper() else ord('a')
            # bug: no modulo 26, so shifting past 'z'/'Z' produces
            # characters outside the alphabet instead of wrapping
            result.append(chr(ord(ch) + shift))
        else:
            result.append(ch)
    return "".join(result)
