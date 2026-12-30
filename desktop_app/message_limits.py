MAX_CHARS = 4096

def capacity(chars, members=0, versioned=True):
    # Five ASCII prefix characters, followed by padded Base64.
    overhead = 80 if not members else 93 + 112 * members + (56 if versioned else 0)
    return 3 * ((chars - 5) // 4) - overhead
