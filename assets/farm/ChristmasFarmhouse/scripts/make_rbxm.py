"""Write a minimal binary .rbxm: one Folder holding ModuleScripts (name -> source file).
Usage: python make_rbxm.py out.rbxm FolderName Name1=path1 Name2=path2 ...
Chunks are stored uncompressed (compressed length 0), which the format allows."""
import struct, sys


def s(b):
    b = b.encode("utf-8") if isinstance(b, str) else b
    return struct.pack("<I", len(b)) + b


def interleave_i32(vals):
    raw = [struct.pack(">I", ((v << 1) ^ (v >> 31)) & 0xFFFFFFFF) for v in vals]
    return bytes(raw[i][k] for k in range(4) for i in range(len(raw)))


def refs(vals):
    out, prev = [], 0
    for v in vals:
        out.append(v - prev)
        prev = v
    return interleave_i32(out)


def chunk(name, data):
    return name.encode().ljust(4, b"\0") + struct.pack("<III", 0, len(data), 0) + data


out, folder = sys.argv[1], sys.argv[2]
mods = [a.split("=", 1) for a in sys.argv[3:]]
classes = [("Folder", [0]), ("ModuleScript", list(range(1, len(mods) + 1)))]
body = b""
for cid, (cn, ids) in enumerate(classes):
    body += chunk("INST", struct.pack("<I", cid) + s(cn) + b"\0" + struct.pack("<I", len(ids)) + refs(ids))
# Name properties
body += chunk("PROP", struct.pack("<I", 0) + s("Name") + b"\x01" + s(folder))
body += chunk("PROP", struct.pack("<I", 1) + s("Name") + b"\x01" + b"".join(s(n) for n, _ in mods))
body += chunk("PROP", struct.pack("<I", 1) + s("Source") + b"\x01" +
              b"".join(s(open(p, encoding="utf-8").read()) for _, p in mods))
n = len(mods) + 1
children = list(range(n))
parents = [-1] + [0] * len(mods)
body += chunk("PRNT", b"\0" + struct.pack("<I", n) + refs(children) + refs(parents))
body += chunk("END", b"</roblox>")
head = b"<roblox!\x89\xff\r\n\x1a\n" + struct.pack("<HII", 0, len(classes), n) + b"\0" * 8
open(out, "wb").write(head + body)
print("wrote", out, len(head + body))
