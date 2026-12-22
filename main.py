import os


# Run starts become 0xff and the rest 0x00, a mask for big-integer AND.
STARTS = bytes(1) + b'\xff' * 255
# Each run start at position i carries the tag (i % 127) + 1. With NEGATE[t] = 128 - t,
# tag[k + 1] + NEGATE[tag[k]] lies in 2..254, so adding the two byte strings as integers
# never carries, and (sum - 1) % 127 is the length of run k modulo 127.
TAGS = bytes(range(1, 128))
NEGATE = bytes(range(128, -1, -1)) + bytes(range(255, 128, -1))
# Lengths 1..126 by digit place, indexed by that sum; 0xff is deleted afterwards.
# A sum of 1 or 128 (a multiple of 127) marks a long run: its units digit is a 0 byte,
# filled in later with the exact length.
_units = (b'0123456789' * 13)[1:127]
_tens = b'\xff' * 9 + b''.join(bytes([48 + d]) * 10 for d in range(1, 10)) + b'0' * 10 + b'1' * 10 + b'2' * 7
_hundreds = b'\xff' * 99 + b'1' * 27
UNITS = b'\xff\0' + _units + b'\0' + _units + b'\xff'
TENS = b'\xff\xff' + _tens + b'\xff' + _tens + b'\xff'
HUNDREDS = b'\xff\xff' + _hundreds + b'\xff' + _hundreds + b'\xff'
LONG = b'\0' * 126


def encode(data):
    size = len(data)
    first = data[:1]
    # Check a small prefix before scanning for the single-run shortcut.
    if data[:64] == first * min(size, 64) and data.count(first) == size:
        return first + str(size).encode()
    value = int.from_bytes(data, 'big')
    # XOR has a zero byte exactly where a letter equals its predecessor.
    differences = (value ^ (value >> 8)).to_bytes(size, 'big')
    if b'\0' not in differences:
        result = bytearray(b'1') * (2 * size)
        result[0::2] = data
        return result
    starts = differences.translate(STARTS)
    mask = int.from_bytes(starts, 'big')
    # Keep the letter and the tag at each run start; letters and tags are never 0.
    letters = (value & mask).to_bytes(size, 'big').translate(None, b'\0')
    index = int.from_bytes(TAGS * (size // 127 + 1), 'big') >> (8 * (127 - size % 127))
    tags = (index & mask).to_bytes(size, 'big').translate(None, b'\0')
    runs = len(tags)
    following = int.from_bytes(tags[1:] + bytes([size % 127 + 1]), 'big')
    sums = (following + int.from_bytes(tags.translate(NEGATE), 'big')).to_bytes(runs, 'big')
    # Runs of 127 letters or more: mark their sums as long and keep their exact lengths.
    lengths = []
    at = starts.find(LONG)
    if at >= 0:
        sums = bytearray(sums)
        run = 0
        seen = 0
        while at >= 0:
            start = at - 1
            run += starts.count(b'\xff', seen, start)
            end = starts.find(b'\xff', at)
            if end < 0:
                end = size
            sums[run] = 1
            lengths.append(str(end - start).encode())
            seen = start
            at = starts.find(LONG, end)
    # Four slots a run: letter, hundreds, tens, units; empty slots are deleted.
    slots = bytearray(4 * runs)
    slots[0::4] = letters
    slots[1::4] = sums.translate(HUNDREDS)
    slots[2::4] = sums.translate(TENS)
    slots[3::4] = sums.translate(UNITS)
    result = slots.translate(None, b'\xff')
    if lengths:
        pieces = result.split(b'\0')
        merged = [b''] * (2 * len(pieces) - 1)
        merged[0::2] = pieces
        merged[1::2] = lengths
        result = b''.join(merged)
    return result


input_dir = os.environ.get('INPUT_DIR', '/input')
output_dir = os.environ.get('OUTPUT_DIR', '/output')
name = os.listdir(input_dir)[0]
with open(os.path.join(input_dir, name), 'rb') as source:
    data = source.read().rstrip(b'\r\n')
os.makedirs(output_dir, exist_ok=True)
with open(os.path.join(output_dir, name[:-3] + '.out'), 'wb') as target:
    target.write(encode(data))
