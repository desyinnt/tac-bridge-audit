"""Read-only helpers for public JSON-RPC nodes and explorers. Standard library only.

Nothing here signs or sends a transaction. ECDSA recovery uses the EVM's own
ecrecover precompile through eth_call.
"""
import concurrent.futures
import datetime as dt
import json
import os
import time
import urllib.request

RPC = {
    "eth": ["https://eth.drpc.org", "https://ethereum-rpc.publicnode.com"],
    "base": ["https://base-rpc.publicnode.com", "https://mainnet.base.org"],
    "arb": ["https://arb1.arbitrum.io/rpc", "https://arbitrum-one-rpc.publicnode.com"],
    "bsc": ["https://bsc-rpc.publicnode.com", "https://bsc-dataseed.bnbchain.org"],
}
TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
HERE = os.path.dirname(os.path.abspath(__file__))
EVIDENCE = os.path.join(os.path.dirname(HERE), "evidence")


def http(url, body=None, tries=4, timeout=40):
    data = json.dumps(body).encode() if body is not None else None
    err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={
                "User-Agent": "incident-review/1.0", "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except Exception as e:  # network errors and rate limits: back off, retry
            err = e
            time.sleep(1.2 * (i + 1))
    raise RuntimeError("%s: %s" % (url, err))


def rpc(chain, method, params):
    err = None
    for i in range(4):
        for url in RPC[chain]:
            try:
                d = http(url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, tries=1)
                if d.get("error"):
                    err = d["error"]
                    continue
                if d.get("result") is not None:
                    return d["result"]
                err = "null result"
            except Exception as e:
                err = e
        time.sleep(1.2 * (i + 1))
    raise RuntimeError("%s %s: %s" % (chain, method, err))


def pmap(fn, items, workers=4):
    with concurrent.futures.ThreadPoolExecutor(workers) as ex:
        return list(ex.map(fn, items))


def utc(t):
    return dt.datetime.fromtimestamp(int(t), dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def block_time(chain, n):
    return utc(int(rpc(chain, "eth_getBlockByNumber", [hex(n), False])["timestamp"], 16))


def tx(chain, h):
    return rpc(chain, "eth_getTransactionByHash", [h])


def receipt(chain, h):
    return rpc(chain, "eth_getTransactionReceipt", [h])


def call(chain, to, data):
    return rpc(chain, "eth_call", [{"to": to, "data": data}, "latest"])


def addr(word):
    return "0x" + word[-40:].lower()


def pad(a):
    return a[2:].lower().rjust(64, "0")


def words(data):
    d = data[2:] if data.startswith("0x") else data
    return [d[i:i + 64] for i in range(0, len(d) - len(d) % 64, 64)]


def signed(w):
    v = int(w, 16)
    return v - (1 << 256) if v >> 255 else v


_META = {}


def token(chain, a):
    """(symbol, decimals) of an ERC-20."""
    k = (chain, a)
    if k not in _META:
        raw = bytes.fromhex(call(chain, a, "0x95d89b41")[2:])
        if len(raw) == 32:
            sym = raw.rstrip(b"\0").decode("utf-8", "replace")
        else:
            sym = raw[64:64 + int.from_bytes(raw[32:64], "big")].decode("utf-8", "replace")
        _META[k] = (sym, int(call(chain, a, "0x313ce567"), 16))
    return _META[k]


def keccak(b):
    rc = [0x1, 0x8082, 0x800000000000808A, 0x8000000080008000, 0x808B, 0x80000001, 0x8000000080008081,
          0x8000000000008009, 0x8A, 0x88, 0x80008009, 0x8000000A, 0x8000808B, 0x800000000000008B,
          0x8000000000008089, 0x8000000000008003, 0x8000000000008002, 0x8000000000000080, 0x800A,
          0x800000008000000A, 0x8000000080008081, 0x8000000000008080, 0x80000001, 0x8000000080008008]
    m = (1 << 64) - 1

    def rol(x, n):
        return ((x << n) | (x >> (64 - n))) & m if n else x
    p = bytearray(b)
    p.append(1)
    p += b"\0" * ((-len(p)) % 136)
    p[-1] |= 0x80
    a = [[0] * 5 for _ in range(5)]
    for o in range(0, len(p), 136):
        for i in range(17):
            a[i % 5][i // 5] ^= int.from_bytes(p[o + 8 * i:o + 8 * i + 8], "little")
        for r in rc:
            c = [a[x][0] ^ a[x][1] ^ a[x][2] ^ a[x][3] ^ a[x][4] for x in range(5)]
            d = [c[x - 1] ^ rol(c[(x + 1) % 5], 1) for x in range(5)]
            a = [[a[x][y] ^ d[x] for y in range(5)] for x in range(5)]
            e = [[0] * 5 for _ in range(5)]
            e[0][0] = a[0][0]
            x, y = 1, 0
            for t in range(24):
                nx, ny = y, (2 * x + 3 * y) % 5
                e[nx][ny] = rol(a[x][y], ((t + 1) * (t + 2) // 2) % 64)
                x, y = nx, ny
            a = [[e[x][y] ^ ((~e[(x + 1) % 5][y]) & e[(x + 2) % 5][y] & m) for y in range(5)] for x in range(5)]
            a[0][0] ^= r
    return b"".join(a[i % 5][i // 5].to_bytes(8, "little") for i in range(4))


assert keccak(b"transfer(address,uint256)").hex()[:8] == "a9059cbb"


def selector(sig):
    return "0x" + keccak(sig.encode()).hex()[:8]


def ecrecover(chain, digest, v, r, s):
    out = call(chain, "0x" + "0" * 39 + "1", "0x" + digest.hex() + "%064x" % v + r + s)
    return addr(out) if len(out) >= 42 else None


def save(name, obj):
    os.makedirs(EVIDENCE, exist_ok=True)
    with open(os.path.join(EVIDENCE, name), "w") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
        f.write("\n")
