"""Send a Python file (or -c code) to the open Blender through the MCP add-on socket (127.0.0.1:9876).

usage: python blender_live.py file.py [-- args...]   |   python blender_live.py -c "print(1)"
The file runs with sys.argv = [file, *args]; whatever it prints comes back.
"""
import json
import socket
import sys


def send(code, timeout=900):
    s = socket.create_connection(("127.0.0.1", 9876), timeout=timeout)
    s.sendall(json.dumps({"type": "execute_code", "params": {"code": code}}).encode())
    buf = b""
    while True:
        chunk = s.recv(65536)
        if not chunk:
            break
        buf += chunk
        try:
            return json.loads(buf.decode())
        except ValueError:
            continue
    return json.loads(buf.decode())


if __name__ == "__main__":
    if sys.argv[1] == "-c":
        code = sys.argv[2]
    else:
        path = sys.argv[1]
        args = sys.argv[3:] if len(sys.argv) > 2 and sys.argv[2] == "--" else []
        src = open(path, encoding="utf-8").read()
        code = (f"import sys\nsys.argv = {[path] + args!r}\n__file__ = {path!r}\n"
                f"exec(compile({src!r}, {path!r}, 'exec'), {{'__name__': '__main__', 'bpy': __import__('bpy')}})")
    r = send(code)
    if r.get("status") == "success":
        print(r["result"].get("result", ""))
    else:
        msg = r.get("message", "")
        try:
            d = json.loads(msg)
            print("ERROR", d.get("exception_type"), d.get("message"))
            print(d.get("traceback", "")[-3000:])
        except ValueError:
            print("ERROR", msg)
        sys.exit(1)
