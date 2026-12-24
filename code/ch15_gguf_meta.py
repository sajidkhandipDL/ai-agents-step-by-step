# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Reads the metadata header of a GGUF file and prints what it holds.

Section 15.6 says that copying the GGUF out of Ollama's blob store
leaves four of its five layers behind, and that the model still arrives
with a chat template because the GGUF carries one of its own. That is a
claim about bytes inside a 2.3 GiB file that lives outside this
repository and can be deleted, so it needs a saved record like any other
measurement.

GGUF's header is a magic number, a version, two counts, and then the
metadata as length-prefixed keys and typed values. Only the string
values are read here, which is all this chapter needs.

    py -X utf8 ch15_gguf_meta.py <path to a .gguf or an Ollama blob>
    py -X utf8 ch15_gguf_meta.py <path> --out gguf_template_check.txt

Ollama stores each layer as a file named after its own SHA-256 under
`~/.ollama/models/blobs`; Project 2's Step 1 is how to find the one for
a tag. Ollama's install steps are in Appendix C.
"""
import argparse
import os
import struct

OUT = os.path.join("outputs", "ch15")
WANTED = ("general.architecture", "general.name",
          "tokenizer.chat_template", "tokenizer.ggml.model")
STRING, ARRAY = 8, 9
# Bytes each fixed-width GGUF value type takes, by its type number.
FIXED = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1,
         10: 8, 11: 8, 12: 8}


def length(head, at):
    """One 8-byte length, or None if the buffer ends first."""
    if at + 8 > len(head):
        return None
    return struct.unpack("<Q", head[at:at + 8])[0]


def skip(head, at, vtype):
    """Step over one value of any type, or None past the buffer's end.

    A token list is an array of a hundred thousand strings and is far
    longer than the header this reads, so running out of buffer is the
    normal way to finish rather than an error.
    """
    if vtype in FIXED:
        return at + FIXED[vtype]
    if vtype == STRING:
        size = length(head, at)
        return None if size is None else at + 8 + size
    if vtype == ARRAY:
        if at + 12 > len(head):
            return None
        inner = struct.unpack("<I", head[at:at + 4])[0]
        count = struct.unpack("<Q", head[at + 4:at + 12])[0]
        at += 12
        if inner in FIXED:
            return at + FIXED[inner] * count
        for _ in range(count):           # an array of strings
            size = length(head, at)
            if size is None:
                return None
            at += 8 + size
        return at
    raise SystemExit(f"unknown GGUF value type {vtype}")


def read_header(path, limit=400000):
    """The first metadata keys of a GGUF file, with their offsets."""
    with open(path, "rb") as handle:
        head = handle.read(limit)
    if head[:4] != b"GGUF":
        raise SystemExit(f"not a GGUF file: {path} begins {head[:4]!r}")
    version, tensors, pairs = struct.unpack("<IQQ", head[4:24])
    found, at = [], 24
    for _ in range(pairs):
        if at + 8 > len(head):
            break
        klen = struct.unpack("<Q", head[at:at + 8])[0]
        key = head[at + 8:at + 8 + klen].decode("utf-8", "replace")
        at += 8 + klen
        vtype = struct.unpack("<I", head[at:at + 4])[0]
        at += 4
        if vtype == STRING and key in WANTED:
            vlen = struct.unpack("<Q", head[at:at + 8])[0]
            value = head[at + 8:at + 8 + vlen]
            found.append({"key": key, "key_offset": at - 4 - klen,
                          "length": vlen,
                          "head": value[:120].decode("utf-8", "replace")})
        if len(found) == len(WANTED):     # everything asked for
            break
        at = skip(head, at, vtype)        # every type, not only strings
        if at is None:                    # the buffer ended first
            break
    return version, tensors, pairs, found


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("path")
    parser.add_argument("--out", default="")
    args = parser.parse_args()
    version, tensors, pairs, found = read_header(args.path)
    size = os.path.getsize(args.path)
    lines = [f"GGUF metadata read from {os.path.basename(args.path)}",
             f"  file size      {size:,} bytes",
             f"  GGUF version   {version}",
             f"  tensor count   {tensors:,}",
             f"  metadata pairs {pairs}", ""]
    for item in found:
        if item["key"] not in WANTED:
            continue
        lines.append(f"  {item['key']}")
        lines.append(f"    key at byte {item['key_offset']}, "
                     f"value {item['length']:,} bytes")
        first = item["head"].replace("\n", " ")[:110]
        lines.append(f"    begins: {first}")
        lines.append("")
    text = "\n".join(lines) + "\n"
    if args.out:
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, args.out), "x",
                  encoding="utf-8") as handle:
            handle.write(text)
        print("wrote", os.path.join(OUT, args.out))
    print(text)


if __name__ == "__main__":
    main()
