"""32-bit wire contract. Absence and a valid all-clear repair are different."""
FULL = (1 << 25) - 1
COMPLETE = 1 << 25
ABSENT = bytes(4)


def encode(mask):
    if mask is None:
        return ABSENT
    if type(mask) is not int or not 0 <= mask <= FULL:
        raise ValueError("expected an unsigned 25-bit mask")
    return (mask | COMPLETE).to_bytes(4, "little")


def decode(message):
    if not isinstance(message, bytes) or len(message) != 4:
        raise ValueError("expected exactly four octets")
    word = int.from_bytes(message, "little")
    if not word:
        return None
    if word >> 25 != 1:
        raise ValueError("invalid flag or reserved bits")
    return word & FULL


def parse(message):
    try:
        value = decode(message)
    except ValueError:
        return None, "invalid"
    return value, "absent" if value is None else "valid"


def transcript(patches, commands, moved):
    """Exactly 81 bits plus seven zero pad bits. Three frames, two commands, two motion flags."""
    if len(patches) != 3 or len(commands) != 2 or len(moved) != 2:
        raise ValueError("three observations required")
    word = 0
    for k, bits in enumerate(patches):
        if not 0 <= bits <= FULL:
            raise ValueError("patch")
        word |= int(bits) << (25*k)
    for k, (command, motion) in enumerate(zip(commands, moved, strict=True)):
        if command not in range(4) or motion not in (0,1):
            raise ValueError("bad movement")
        word |= int(command) << (75+2*k)
        word |= int(motion) << (79+k)
    return word.to_bytes(11,"little")


def unpack_transcript(payload):
    if len(payload)!=11 or payload[-1] >> 1:
        raise ValueError("invalid transcript")
    x = int.from_bytes(payload,"little")
    return ([(x >> (25*k)) & FULL for k in range(3)],
            [(x >> (75+2*k)) & 3 for k in range(2)],
            [(x >> (79+k)) & 1 for k in range(2)])
