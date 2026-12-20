import os


class RunCache(dict):
    def __missing__(self, run):
        # Equal neighbours retain a padding byte between their letters.
        value = run[:1] + str((len(run) + 1) // 2).encode()
        self[run] = value
        return value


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
    marks = differences.translate(bytes([1]) + bytes(255))
    # 0 separates runs; 1 pads equal neighbours. Neither is an input letter.
    interleaved = bytearray(2 * size)
    interleaved[0::2] = marks
    interleaved[1::2] = data
    runs = bytes(interleaved)[1:].split(b'\0')
    return b''.join(map(RunCache().__getitem__, runs))


input_dir = os.environ.get('INPUT_DIR', '/input')
output_dir = os.environ.get('OUTPUT_DIR', '/output')
name = os.listdir(input_dir)[0]
with open(os.path.join(input_dir, name), 'rb') as source:
    data = source.read().rstrip(b'\r\n')
os.makedirs(output_dir, exist_ok=True)
with open(os.path.join(output_dir, name[:-3] + '.out'), 'wb') as target:
    target.write(encode(data))
