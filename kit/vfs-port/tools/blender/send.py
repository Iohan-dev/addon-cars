"""Run a Python file inside the open Blender, through its MCP add-on (127.0.0.1:9876).

  python3 -I send.py FILE.py [NAME=VALUE ...]

The names are string variables in the script. A script answers by setting `result` to a dict.
"""
import json, socket, sys


def send(code, timeout=300):
    with socket.create_connection(("127.0.0.1", 9876), 5) as s:
        s.settimeout(timeout)
        s.sendall(json.dumps({"type": "execute", "code": code, "strict_json": False}).encode()+b"\0")
        data = b""
        while not data.endswith(b"\0"):
            part = s.recv(1 << 20)
            if not part:
                break
            data += part
    return json.loads(data.rstrip(b"\0"))


if __name__ == "__main__":
    names = dict(a.split("=", 1) for a in sys.argv[2:])
    code = "".join(f"{k} = {v!r}\n" for k, v in names.items())+open(sys.argv[1]).read()
    out = send(code)
    print(json.dumps(out, indent=1)[:6000])
    sys.exit(out.get("status") not in (None, "ok", "success"))
