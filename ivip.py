import os
import yaml

def load(path):
    with open(path) as f:
        return yaml.safe_load(f)

agents = load("agents.yaml")["agents"]
humans = load("humans.yaml")["humans"]

policies = []
with open("policies.oci") as f:
    for line in f:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        # Allow group X to read|manage Y in compartment Z
        parts = line.split()
        policies.append({"group": parts[2], "verb": parts[4], "resource": parts[5], "compartment": parts[8]})

print("=== AGENTS ===")
for a in agents:
    print(f"{a['id']} | group={a['group']} | capability={a['capability']} | status={a['status']}")
    for p in policies:
        if p["group"] == a["group"]:
            print(f"  {p['verb']} {p['resource']} in {p['compartment']}")
    if not any(p["group"] == a["group"] and p["compartment"] == "Production" for p in policies):
        print("  Production: BLOCK (no policy)")

print("\n=== HUMANS ===")
for h in humans:
    print(h["name"])
    for r in h["roles"]:
        print(f"  role={r['role']} | group={r['group']} | capability={r['capability']}")
        for p in policies:
            if p["group"] == r["group"]:
                print(f"    {p['verb']} {p['resource']} in {p['compartment']}")

print(f"\nAgents: {len(agents)} | Policies: {len(policies)}")

import json, hashlib, datetime

print("\n=== TIMELINE (audit_log.jsonl) ===")
prev = "GENESIS"
chain_ok = True
count = 0
log_lines = open("audit_log.jsonl").read().splitlines() if os.path.exists("audit_log.jsonl") else []
for line in log_lines:
        line = line.strip()
        if not line:
            continue
        try:
            e = json.loads(line)
        except Exception:
            chain_ok = False
            count += 1
            print(f"{count}. CORRUPT LOG LINE")
            continue
        count += 1
        ts = datetime.datetime.fromtimestamp(e["ts"]).strftime("%Y-%m-%d %H:%M:%S")
        print(f"{count}. {ts} | {e.get('agent_id')} | {e.get('action')} | {e.get('item')} | {e.get('decision')} | {e.get('reason')}")
        if e.get("prev_hash") != prev:
            chain_ok = False
            print(f"   CHAIN BREAK at line {count}: prev_hash mismatch")
        payload = {k: v for k, v in e.items() if k != "hash"}
        calc = hashlib.sha256((prev + json.dumps(payload, sort_keys=True, separators=(",", ":"))).encode()).hexdigest()
        if calc != e.get("hash"):
            chain_ok = False
            print(f"   HASH MISMATCH at line {count}")
        prev = e.get("hash")

anchor = open("audit_log.anchor").read().strip() if os.path.exists("audit_log.anchor") else ""
anchor_ok = bool(anchor and prev == anchor)
print(f"\nLog lines: {count} | Chain: {'VALID' if chain_ok else 'BROKEN'} | Anchor: {'MATCH' if anchor_ok else 'MISMATCH/MISSING'}")

import os, glob

def fp(path):
    if not os.path.exists(path):
        return None
    return hashlib.sha256(open(path, "rb").read()).hexdigest()

print("\n=== ITEM JOURNEY ===")
items = sorted({os.path.splitext(os.path.basename(p))[0] for p in glob.glob("Drafts/*.tf") + glob.glob("Non-Production/*.tf") + glob.glob("Production/*.tf")})
for item in items:
    print(item)
    fps = {}
    for comp in ["Drafts", "Non-Production", "Production"]:
        f = fp(f"{comp}/{item.lower()}.tf") or fp(f"{comp}/{item}.tf")
        fps[comp] = f
        print(f"  {comp}: {f[:16] + '...' if f else 'missing'}")
    audit_path = f"Audit-Results/{item.lower()}.yaml"
    if os.path.exists(audit_path):
        print("  Audit:", open(audit_path).read().strip().replace("\n", " | ")[:220])
    present = [v for v in fps.values() if v]
    print("  Fingerprints:", "ALL SAME" if len(set(present)) == 1 and present else "MISMATCH / INCOMPLETE")

print("\n=== RISK FLAGS ===")
flags = []
for line in log_lines:
        if not line.strip():
            continue
        try:
            e = json.loads(line)
        except Exception:
            flags.append("CORRUPT AUDIT LOG LINE")
            continue
        r = (e.get("reason") or "").lower()
        if e.get("decision") == "BLOCK" and "holds no policy" in r:
            flags.append(f"PRODUCTION/POLICY ATTEMPT BLOCKED: {e.get('agent_id')} {e.get('item')}")
        if "sd-05" in r:
            flags.append(f"FINGERPRINT TAMPER BLOCKED: {e.get('item')}")
        if "must contain" in r:
            flags.append(f"INVALID DRAFT BLOCKED: {e.get('item')}")
        if "expired" in r or "signature" in r or "forged" in r:
            flags.append(f"TOKEN ATTACK BLOCKED: {e.get('agent_id')} {e.get('item')}")
if not chain_ok:
    flags.append("AUDIT CHAIN BROKEN - investigate immediately")
if not anchor_ok:
    flags.append("AUDIT LOG ANCHOR MISMATCH/MISSING - tail deletion or rewrite possible")
# Human Production push has no Shim log line - known gap flag
if os.path.exists("Production/item-001.tf"):
    flags.append("KNOWN GAP: Production file exists, human push not in Shim audit log")
for fl in flags:
    print("-", fl)
print(f"Flags: {len(flags)}")
