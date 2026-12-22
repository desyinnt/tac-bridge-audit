"""TAC: match each consensus vote to the bridge message it authorised and the tokens released."""
import re
from common import *

API = "https://explorer.tac.build/api/v2"
CONSENSUS = "0xAe635dE674cFE4aFD179CDE441aBBE6504A20A98"
BRIDGE = "0x9fee01e948353E0897968A3ea955815aaA49f58d"
BENEFICIARY = "0x549B26D06079Db077a47a17f32Fb58E85b584A8C"
MESSAGES = (
    "0x7563858f4962b3d8104440a9437d330698eeceb67138560fd09bcfa38e9382db",
    "0xd9bf778de71194312f725cecd627d1ba1849a6b4abf7df0a4b28cae8ba12847c",
    "0x8aad4b03db4a1b7c3dd5beea31ffb24f0fee786bb8f7f0d3d31e50fa2f7a3a00",
    "0x8c5f9f562371788794114de69e28742a0b81c648d8c4d9f96cd1a617292bb316",
    "0xbf083a8a83c8da26c4a76c9a79e480efe30014a1073be5404eec472912674b1f",
    "0x369ac667ecefba199a24536246f10448cf4a9471f16bd4fa08304202be7ee307",
    "0xe9546988b05761e482c7e592accdce9d5bab842b874d593ed918816bd4b7f34b",
    "0x6dda86b2e91295b697ac7beac4dc2e3f00e789c20cbb4bdcdaf7407cb7e3e7c2")


def votes():
    rows = []
    for x in http(API + "/addresses/%s/transactions" % CONSENSUS)["items"]:
        if x["method"] == "vote":
            p = {q["name"]: q["value"] for q in x["decoded_input"]["parameters"]}
            rows.append({"time": x["timestamp"][:19], "voter": x["from"]["hash"], "root": p["newRoot"], "tx": x["hash"]})
    return rows


def reached():
    out = {}
    for l in http(API + "/addresses/%s/logs" % CONSENSUS)["items"]:
        d = l.get("decoded") or {}
        if d.get("method_call", "").startswith("ConsensusReached"):
            out[l["transaction_hash"]] = [p["value"] for p in d["parameters"] if p["name"] == "merkleRoot"][0]
    return out


def message(h):
    t = http(API + "/transactions/" + h)
    raw = bytes.fromhex([p["value"] for p in t["decoded_input"]["parameters"] if p["name"] == "encodedMessage"][0][2:])
    ton = [m.decode() for m in re.findall(rb"[EU]Q[A-Za-z0-9_-]{46}", raw)]
    rel = []
    for x in http(API + "/transactions/%s/token-transfers" % h)["items"]:
        if x["to"]["hash"].lower() == BENEFICIARY.lower():
            rel.append({"token": x["token"]["symbol"], "from": x["from"]["hash"], "minted": int(x["from"]["hash"], 16) == 0,
                        "amount": int(x["total"]["value"]) / 10 ** int(x["total"]["decimals"])})
    for x in http(API + "/transactions/%s/internal-transactions" % h)["items"]:
        if x.get("to") and x["to"]["hash"].lower() == BENEFICIARY.lower() and int(x["value"]):
            rel.append({"token": "TAC (native)", "from": x["from"]["hash"], "minted": False, "amount": int(x["value"]) / 1e18})
    return {"tx": h, "time": t["timestamp"][:19], "relayer": t["from"]["hash"], "ton_caller": ton, "released_to_beneficiary": rel}


def outflow():
    rows = []
    for x in http(API + "/addresses/%s/transactions?filter=from" % BENEFICIARY)["items"]:
        rows.append({"time": x["timestamp"][:19], "method": x["method"], "to": (x["to"] or {}).get("hash"),
                     "status": x["status"], "tac": int(x["value"]) / 1e18, "tx": x["hash"]})
    return rows


jobs = {"votes": votes, "reached": reached, "outflow": outflow}
with concurrent.futures.ThreadPoolExecutor(4) as ex:
    fut = {k: ex.submit(f) for k, f in jobs.items()}
    msgs = list(ex.map(message, MESSAGES))
    v, ok, out = fut["votes"].result(), fut["reached"].result(), fut["outflow"].result()
for x in v:
    x["consensus_reached_by_this_vote"] = ok.get(x["tx"]) == x["root"]
print("votes listed", len(v), "voters", {x["voter"] for x in v}, "each reached consensus alone:", all(x["consensus_reached_by_this_vote"] for x in v if x["tx"] in ok), "checked", sum(x["tx"] in ok for x in v))
for x in v[:9]:
    print("vote", x["time"], x["root"], x["tx"])
for m in msgs:
    print("message", m["time"], m["tx"], m["ton_caller"], m["released_to_beneficiary"])
sent = sum(x["tac"] for x in out if x["status"] == "ok" and x["method"] == "send")
back = sum(x["tac"] for x in out if x["status"] == "ok" and x["method"] == "sendMessage")
bal = int(http(API + "/addresses/" + BENEFICIARY)["coin_balance"]) / 1e18
print("TAC sent through the OFT contract", sent, "through the TON bridge", back, "still held", bal)
save("evidence.json", {"checked": utc(time.time()), "votes": v, "messages": msgs, "beneficiary_transactions": out,
                       "beneficiary_tac": {"oft_send": sent, "ton_bridge": back, "balance_now": bal}})
