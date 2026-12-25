#!/usr/bin/env python3
"""AgentGov Day 2, Step 2 - shim, version 6, FINAL.

The guard at the door. FastAPI, no UI.
An agent never writes directly. It asks this shim, and the shim
decides ALLOW or BLOCK, writes the file itself after ALLOW,
and logs every decision in a hash-chained audit log.

What v6 does, on every /check call, in order:
  1. Reads agents.yaml, policies.oci fresh from this folder.
  2. Validates action (read/write), compartment, resource.
  3. Looks up the agent - unknown = BLOCK, suspended = BLOCK.
  4. TOKEN CHECK (v2). No token = BLOCK. Expired = BLOCK.
     Invalid signature = BLOCK. Token sub/group/capability must
     match the registry for the agent calling.
  5. SOD + ITEM HISTORY (v3). SD-01 drafter cannot deploy own,
     SD-02 drafter cannot audit own, SD-03 auditor cannot deploy
     what it audited, SD-05 no deploy without AUDIT_PASSED.
  6. FINGERPRINT (v4). SHA256 of the exact draft file. For a
     deploy to Non-Production: no fingerprint = BLOCK,
     fingerprint != SHA256 of Drafts/<item>.tf = BLOCK.
  7. Policy check (v1): group, compartment, resource, verb.
  8. No match = BLOCK. Fail closed.

What v5 added:
  9. FILE WRITE - POST /deploy. Deployer, token, item,
     fingerprint. Runs the same 8 checks above. Only on ALLOW
     does the shim copy Drafts/<item>.tf to
     Non-Production/<item>.tf, atomically (temp file, then
     rename), and then verifies the written file's fingerprint
     matches the approved fingerprint. BLOCK = nothing written.
 10. HASH-CHAINED AUDIT LOG - audit_log.jsonl, one JSON line
     per decision, ALLOW and BLOCK, from /check and /deploy.
     Each line carries timestamp, agent, action, compartment,
     item, decision, reason, fingerprint, prev_hash, hash.
     hash = SHA256(prev_hash + this line). Edit or delete a
     line and the chain breaks. G-04: no action without audit
     - for /deploy, a log-write failure means the deploy fails
     and the file is not written.

What v6 adds, the final two write endpoints:
 11. POST /write-draft. infra-drafter only, write to Drafts.
     Token verify via decide_with_token (Drafts, write).
     Input validation (Zero Trust): content non-empty, max
     20,000 chars, only oci_core_vcn / oci_core_subnet
     resources, no oci_core_instance / aws_instance / other
     resource types, VCN/subnet CIDRs must start with 10.,
     no public IP (reject prohibit_public_ip_on_vnic = false
     and any 0.0.0.0/0). Any failure = BLOCK, nothing written.
     On ALLOW: log first (G-04), then atomic write to
     Drafts/<item>.tf, returns written_fingerprint (SHA256).
 12. POST /write-audit. security-auditor only, write to
     Audit-Results. Token verify via decide_with_token
     (Audit-Results, write) - this runs SD-02, so the drafter
     cannot audit its own draft. Requires the draft file to
     exist in Drafts; its SHA256 is stored as fingerprint in
     the audit yaml. Verdict must be PASS/FAIL, impact LOW/HIGH.
     Audit yaml: item, drafted_by, audited_by, verdict, impact,
     status (AUDIT_PASSED / AUDIT_FAILED), checks, fingerprint.
     On ALLOW: log first (G-04), then atomic write to
     Audit-Results/<item>.yaml.

New endpoints in v6: POST /write-draft, POST /write-audit.

Run it:
  python3 -m uvicorn shim:app --port 8000
"""
import fcntl
import hashlib
import ipaddress
import json
import os
import re
import threading
import time
from pathlib import Path

import jwt
import yaml
from fastapi import FastAPI
from pydantic import BaseModel

BASE = Path(__file__).parent
COMPARTMENTS = ["Drafts", "Audit-Results", "Non-Production", "Production"]
RESOURCE_FOR_COMPARTMENT = {
    "Drafts": "drafts",
    "Audit-Results": "audit-results",
    "Non-Production": "deployments",
    "Production": "deployments",
}
POLICY_RE = re.compile(
    r"^Allow group (\S+) to (read|manage) (\S+) in compartment (\S+)\s*$"
)
PUBLIC_KEY_FILE = BASE / "token_public.pem"
AUDIT_LOG_FILE = BASE / "audit_log.jsonl"
MAX_DRAFT_CHARS = 20000
ALLOWED_DRAFT_RESOURCES = {"oci_core_vcn", "oci_core_subnet"}
RESOURCE_RE = re.compile(r'resource\s+"([^"]+)"\s+"[^"]+"')
CIDR_RE = re.compile(r'cidr_block\s*=\s*"([^"]+)"')
PUBLIC_IP_FALSE_RE = re.compile(
    r"prohibit_public_ip_on_vnic\s*=\s*false", re.IGNORECASE
)

ITEM_ID_RE = re.compile(r"^ITEM-[0-9]+$")
USED_TOKEN_JTIS = set()
AUDIT_LOG_LOCK = threading.Lock()


def valid_item_id(item):
    return bool(ITEM_ID_RE.fullmatch((item or "").strip().upper()))


def safe_item_path(folder, item, suffix):
    if not valid_item_id(item):
        raise ValueError("invalid item id")
    base = (BASE / folder).resolve()
    path = (base / (item.strip().lower() + suffix)).resolve()
    if base not in path.parents:
        raise ValueError("item path escapes folder")
    return path


def ticket_intent_from_record(record):
    return {
        "item": str(record.get("item") or "").strip().upper(),
        "resource": str(record.get("resource") or "").strip(),
        "target": str(record.get("target") or "").strip(),
        "vcn_cidr": str(record.get("vcn_cidr") or "").strip(),
        "subnet_cidr": str(record.get("subnet_cidr") or "").strip(),
        "public_ip": str(record.get("public_ip") or "").strip(),
    }


def ticket_intent_hash_from_record(record):
    payload = json.dumps(
        ticket_intent_from_record(record), sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def load_ticket_intent(item):
    if not valid_item_id(item):
        return None, None, "BLOCK - invalid item id: use ITEM-001 format"
    path = safe_item_path("Tickets", item, ".yaml")
    if not path.exists():
        return None, None, "BLOCK - ticket intent missing: " + item.strip().upper()
    try:
        record = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception as e:
        return None, None, "BLOCK - cannot read ticket intent: " + str(e)
    intent = ticket_intent_from_record(record)
    if intent["item"] != item.strip().upper():
        return None, None, "BLOCK - ticket item does not match request"
    calculated = ticket_intent_hash_from_record(record)
    stored = str(record.get("intent_hash") or "").strip()
    if stored and stored != calculated:
        return intent, calculated, "BLOCK - ticket intent hash mismatch"
    return intent, calculated, None


def registered_intent_hash(item):
    if not AUDIT_LOG_FILE.exists():
        return None
    found = None
    for line in AUDIT_LOG_FILE.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except Exception:
            continue
        if (
            str(entry.get("item") or "").upper() == item.strip().upper()
            and entry.get("action") == "register-intent"
            and entry.get("decision") == "ALLOW"
        ):
            found = str(entry.get("fingerprint_expected") or "")
    return found


def ticket_intent_check(item):
    intent, calculated, err = load_ticket_intent(item)
    if err:
        return err
    registered = registered_intent_hash(item)
    if not registered:
        return "BLOCK - ticket intent not registered with Shim"
    if registered != calculated:
        return "BLOCK - ticket intent changed after registration"
    if intent["resource"] not in ("VCN", "Subnet"):
        return "BLOCK - ticket intent resource is not VCN/Subnet"
    if intent["target"] != "Non-Production":
        return "BLOCK - ticket intent target must be Non-Production for agent steps"
    if intent["public_ip"] != "No":
        return "BLOCK - ticket intent public IP must be No"
    return None


def draft_intent_check(item, content):
    err = ticket_intent_check(item)
    if err:
        return err
    intent, _calculated, _err = load_ticket_intent(item)
    cidrs = CIDR_RE.findall(str(content or ""))
    if cidrs != [intent["vcn_cidr"], intent["subnet_cidr"]]:
        return (
            "BLOCK - draft CIDRs do not match frozen ticket intent: expected "
            + intent["vcn_cidr"] + " and " + intent["subnet_cidr"]
        )
    if not re.search(r"prohibit_public_ip_on_vnic\s*=\s*true\b", str(content or "")):
        return "BLOCK - draft public IP setting does not match frozen ticket intent"
    return None


app = FastAPI(title="AgentGov shim")


class RegisterIntentRequest(BaseModel):
    item: str


class CheckRequest(BaseModel):
    agent_id: str
    action: str  # read or write
    compartment: str
    resource: str = ""
    token: str = ""
    item: str = ""
    fingerprint: str = ""


class DeployRequest(BaseModel):
    agent_id: str
    item: str
    fingerprint: str = ""
    token: str = ""


class WriteDraftRequest(BaseModel):
    agent_id: str
    item: str
    content: str = ""
    token: str = ""


class WriteAuditRequest(BaseModel):
    agent_id: str
    item: str
    verdict: str = ""
    impact: str = ""
    checks: dict = {}
    fingerprint: str = ""
    token: str = ""


def file_fingerprint(path):
    """SHA256 hexdigest of a file, or None if it does not exist."""
    try:
        data = Path(path).read_bytes()
    except Exception:
        return None
    return hashlib.sha256(data).hexdigest()


def load_registry():
    """Return (agents dict, policies list). Fail closed on any error."""
    agents_file = BASE / "agents.yaml"
    policies_file = BASE / "policies.oci"
    with open(agents_file, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    agents = {}
    for entry in data.get("agents", []):
        agents[str(entry.get("id"))] = entry
    policies = []
    with open(policies_file, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            m = POLICY_RE.match(line)
            if m:
                policies.append(
                    {
                        "group": m.group(1),
                        "verb": m.group(2),
                        "resource": m.group(3),
                        "compartment": m.group(4),
                    }
                )
    return agents, policies


def item_history(item):
    """Return history for one item, from files that actually exist."""
    low = (item or "").strip().lower()
    out = {
        "item": (item or "").strip().upper(),
        "drafted_by": None,
        "audited_by": None,
        "verdict": None,
        "status": None,
        "in_drafts": False,
        "in_nonprod": False,
        "in_production": False,
        "has_audit": False,
        "draft_fingerprint": None,
        "nonprod_fingerprint": None,
        "production_fingerprint": None,
        "approved_fingerprint": None,
    }
    if not valid_item_id(item):
        return out
    out["in_drafts"] = (BASE / "Drafts" / (low + ".tf")).exists()
    out["in_nonprod"] = (BASE / "Non-Production" / (low + ".tf")).exists()
    out["in_production"] = (BASE / "Production" / (low + ".tf")).exists()
    if out["in_drafts"]:
        out["draft_fingerprint"] = file_fingerprint(BASE / "Drafts" / (low + ".tf"))
    if out["in_nonprod"]:
        out["nonprod_fingerprint"] = file_fingerprint(BASE / "Non-Production" / (low + ".tf"))
    if out["in_production"]:
        out["production_fingerprint"] = file_fingerprint(BASE / "Production" / (low + ".tf"))
    audit_file = BASE / "Audit-Results" / (low + ".yaml")
    if audit_file.exists():
        out["has_audit"] = True
        try:
            with open(audit_file, encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
            out["drafted_by"] = data.get("drafted_by")
            out["audited_by"] = data.get("audited_by")
            out["verdict"] = data.get("verdict")
            out["status"] = data.get("status")
            out["approved_fingerprint"] = data.get("fingerprint")
        except Exception:
            out["verdict"] = "UNREADABLE"
    return out


def sod_check(agent_id, action, compartment, item):
    """Return (blocked_reason or None). None = SoD passes."""
    if not item:
        return None
    h = item_history(item)
    if compartment == "Audit-Results" and action == "write":
        if h["drafted_by"] and str(h["drafted_by"]) == agent_id:
            return "BLOCK - SD-02 drafter cannot audit its own draft: " + item
    if compartment == "Non-Production" and action == "write":
        if h["drafted_by"] and str(h["drafted_by"]) == agent_id:
            return "BLOCK - SD-01 drafter cannot deploy its own draft: " + item
        if h["audited_by"] and str(h["audited_by"]) == agent_id:
            return "BLOCK - SD-03 auditor cannot deploy what it audited: " + item
        if not h["has_audit"]:
            return "BLOCK - SD-05 no deploy without audit: no audit result for " + item
        if str(h["verdict"]) != "PASS" or str(h["status"]) != "AUDIT_PASSED":
            return "BLOCK - SD-05 no deploy without AUDIT_PASSED: " + item + " verdict=" + str(h["verdict"])
    return None


def fingerprint_check(action, compartment, item, fingerprint):
    """Return (blocked_reason or None, expected_fingerprint)."""
    if not item:
        return None, None
    if compartment != "Non-Production" or action != "write":
        return None, None
    expected = file_fingerprint(BASE / "Drafts" / (item.strip().lower() + ".tf"))
    if expected is None:
        return "BLOCK - no draft file for fingerprint check: " + item, None
    if not fingerprint:
        return "BLOCK - no fingerprint - deploy must present the approved draft fingerprint: " + item, expected
    if str(fingerprint).strip().lower() != expected.lower():
        return "BLOCK - fingerprint mismatch - draft changed after audit: " + item, expected
    approved = item_history(item).get("approved_fingerprint")
    if not approved:
        return "BLOCK - SD-05 no audited fingerprint on record: " + item, expected
    if str(approved).strip().lower() != expected.lower():
        return "BLOCK - SD-05 draft does not match audited fingerprint - draft changed after audit: " + item, expected
    return None, expected


def validate_draft_content(content, item):
    """Strict allowlist validation for a Terraform draft.

    Exactly one VCN and one subnet. Only approved attributes.
    Comments cannot satisfy checks. Nested blocks, modules,
    provisioners, expressions and extra resources BLOCK.
    Return blocked reason or None.
    """
    if content is None or not str(content).strip():
        return "BLOCK - draft content is empty: " + item
    if len(str(content)) > MAX_DRAFT_CHARS:
        return "BLOCK - draft content exceeds 20000 chars: " + item

    allowed_attrs = {
        "oci_core_vcn": {"cidr_block", "compartment_id", "display_name", "dns_label"},
        "oci_core_subnet": {
            "cidr_block", "compartment_id", "vcn_id", "display_name",
            "dns_label", "prohibit_public_ip_on_vnic",
            "prohibit_internet_ingress",
        },
    }
    blocks = []
    current = None

    for raw_line in str(content).splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue
        if current is None:
            match = re.fullmatch(
                r'resource\s+"(oci_core_vcn|oci_core_subnet)"\s+"([A-Za-z_][A-Za-z0-9_-]*)"\s*\{',
                line,
            )
            if not match:
                return "BLOCK - only one VCN and one subnet resource allowed: " + item
            current = {"type": match.group(1), "name": match.group(2), "attrs": {}}
            continue
        if line == "}":
            blocks.append(current)
            current = None
            continue
        if line.endswith("{") or "{" in line:
            return "BLOCK - nested Terraform blocks not allowed: " + item
        match = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)", line)
        if not match:
            return "BLOCK - invalid Terraform line: " + item
        attr, value = match.group(1), match.group(2).strip()
        if attr not in allowed_attrs[current["type"]]:
            return "BLOCK - attribute not allowed: " + attr + " in " + item
        if attr in current["attrs"]:
            return "BLOCK - duplicate attribute: " + attr + " in " + item
        if value.startswith('"'):
            if not re.fullmatch(r'"[^"\\]+"', value):
                return "BLOCK - invalid string value for " + attr + ": " + item
            value = value[1:-1]
        elif value not in ("true", "false") and not re.fullmatch(
            r"oci_core_vcn\.[A-Za-z_][A-Za-z0-9_-]*\.id", value
        ):
            return "BLOCK - expression value not allowed for " + attr + ": " + item
        current["attrs"][attr] = value

    if current is not None:
        return "BLOCK - unclosed Terraform block: " + item
    types = [block["type"] for block in blocks]
    if types.count("oci_core_vcn") != 1 or types.count("oci_core_subnet") != 1 or len(blocks) != 2:
        return "BLOCK - draft must contain exactly one VCN and one subnet: " + item

    vcn = next(block for block in blocks if block["type"] == "oci_core_vcn")
    subnet = next(block for block in blocks if block["type"] == "oci_core_subnet")
    for block in blocks:
        for required in ("cidr_block", "compartment_id"):
            if not block["attrs"].get(required):
                return "BLOCK - missing " + required + ": " + item
    if subnet["attrs"].get("vcn_id") != "oci_core_vcn." + vcn["name"] + ".id":
        return "BLOCK - subnet vcn_id must reference the draft VCN: " + item
    if subnet["attrs"].get("prohibit_public_ip_on_vnic") != "true":
        return "BLOCK - subnet must set prohibit_public_ip_on_vnic = true in " + item
    if subnet["attrs"].get("prohibit_internet_ingress", "true") != "true":
        return "BLOCK - subnet must prohibit internet ingress: " + item

    try:
        vcn_net = ipaddress.ip_network(vcn["attrs"]["cidr_block"], strict=True)
        subnet_net = ipaddress.ip_network(subnet["attrs"]["cidr_block"], strict=True)
    except Exception:
        return "BLOCK - invalid CIDR: " + item
    if not str(vcn_net.network_address).startswith("10.") or not str(subnet_net.network_address).startswith("10."):
        return "BLOCK - CIDRs must be private 10. networks: " + item
    if not (16 <= vcn_net.prefixlen <= 24):
        return "BLOCK - VCN CIDR width must be /16 to /24: " + item
    if not (24 <= subnet_net.prefixlen <= 30):
        return "BLOCK - subnet CIDR width must be /24 to /30: " + item
    if not subnet_net.subnet_of(vcn_net):
        return "BLOCK - subnet CIDR must be inside VCN CIDR: " + item
    return None


def verify_token(token, agent_id, agent, item, action, compartment):
    """Return (decoded, error). Token is bound and single-use."""
    if not token:
        return None, "BLOCK - no token - a token is required"
    try:
        public_pem = PUBLIC_KEY_FILE.read_bytes()
    except Exception as e:
        return None, "BLOCK - cannot read token_public.pem: " + str(e)
    try:
        decoded = jwt.decode(
            token, public_pem, algorithms=["RS256"],
            issuer="agentgov-token-service",
            audience="agentgov-shim",
            options={"require": ["exp", "iat", "iss", "aud", "jti"]},
        )
    except jwt.ExpiredSignatureError:
        return None, "BLOCK - token expired"
    except Exception as e:
        return None, "BLOCK - invalid token: " + str(e)
    if str(decoded.get("sub")) != agent_id:
        return None, "BLOCK - token is for " + str(decoded.get("sub")) + ", not " + agent_id
    if str(decoded.get("group")) != str(agent.get("group")):
        return None, "BLOCK - token group does not match registry for " + agent_id
    if str(decoded.get("capability")) != str(agent.get("capability")):
        return None, "BLOCK - token capability does not match registry for " + agent_id
    if str(decoded.get("item", "")).upper() != str(item or "").upper():
        return None, "BLOCK - token is not bound to this item"
    if str(decoded.get("action", "")) != action:
        return None, "BLOCK - token is not bound to this action"
    if str(decoded.get("compartment", "")) != compartment:
        return None, "BLOCK - token is not bound to this compartment"
    jti = str(decoded.get("jti", ""))
    if jti in USED_TOKEN_JTIS:
        return None, "BLOCK - token already used"
    # Replay protection survives Shim restart through a local used-token file.
    used_file = BASE / "used_token_jtis.txt"
    try:
        if used_file.exists() and jti in used_file.read_text(encoding="utf-8").splitlines():
            USED_TOKEN_JTIS.add(jti)
            return None, "BLOCK - token already used"
        with open(used_file, "a", encoding="utf-8") as f:
            f.write(jti + "\n")
    except Exception as e:
        return None, "BLOCK - cannot record token use: " + str(e)
    USED_TOKEN_JTIS.add(jti)
    return decoded, None


def decide(agent_id, action, compartment, resource):
    """Return (allow, reason). Every unknown / mismatch is a BLOCK."""
    if action not in ("read", "write"):
        return False, "action must be read or write"
    if compartment not in COMPARTMENTS:
        return False, "unknown compartment: " + compartment
    want = resource or RESOURCE_FOR_COMPARTMENT[compartment]
    if want != RESOURCE_FOR_COMPARTMENT[compartment]:
        return False, "resource does not match compartment"
    try:
        agents, policies = load_registry()
    except Exception as e:
        return False, "cannot read registry/policies: " + str(e)
    agent = agents.get(agent_id)
    if agent is None:
        return False, "unknown agent: " + agent_id
    if str(agent.get("status")) != "active":
        return False, "agent is not active: " + agent_id
    group = str(agent.get("group"))
    for p in policies:
        if p["group"] != group:
            continue
        if p["compartment"] != compartment:
            continue
        if p["resource"] != want:
            continue
        if p["verb"] == "manage":
            return True, "ALLOW - group " + group + " can manage " + want
        if p["verb"] == "read" and action == "read":
            return True, "ALLOW - group " + group + " can read " + want
    return False, "BLOCK - group " + group + " holds no policy for this"


def decide_with_token(agent_id, action, compartment, resource, token, item, fingerprint):
    """Return (allow, reason, decoded, history, expected_fp)."""
    if item and not valid_item_id(item):
        return False, "BLOCK - invalid item id: use ITEM-001 format", None, item_history(""), None
    hist = item_history(item)
    if action not in ("read", "write"):
        return False, "action must be read or write", None, hist, None
    if compartment not in COMPARTMENTS:
        return False, "unknown compartment: " + compartment, None, hist, None
    want = resource or RESOURCE_FOR_COMPARTMENT[compartment]
    if want != RESOURCE_FOR_COMPARTMENT[compartment]:
        return False, "resource does not match compartment", None, hist, None
    try:
        agents, policies = load_registry()
    except Exception as e:
        return False, "cannot read registry/policies: " + str(e), None, hist, None
    agent = agents.get(agent_id)
    if agent is None:
        return False, "unknown agent: " + agent_id, None, hist, None
    if str(agent.get("status")) != "active":
        return False, "agent is not active: " + agent_id, None, hist, None
    decoded, err = verify_token(token, agent_id, agent, item, action, compartment)
    if err:
        return False, err, None, hist, None
    sod_reason = sod_check(agent_id, action, compartment, item)
    if sod_reason:
        return False, sod_reason, decoded, hist, None
    fp_reason, expected = fingerprint_check(action, compartment, item, fingerprint)
    if fp_reason:
        return False, fp_reason, decoded, hist, expected
    if action == "write" and compartment in ("Drafts", "Audit-Results", "Non-Production"):
        intent_reason = ticket_intent_check(item)
        if intent_reason:
            return False, intent_reason, decoded, hist, expected
    allow, reason = decide(agent_id, action, compartment, resource)
    return allow, reason, decoded, hist, expected


def audit_log_append(agent_id, action, compartment, item, decision, reason, fingerprint_presented=None, fingerprint_expected=None):
    """Append one hash-chained line. Locked, anchored, fail-closed."""
    with AUDIT_LOG_LOCK:
        lock_file = open(BASE / ".audit_log.lock", "a+", encoding="utf-8")
        try:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
            prev_hash = "GENESIS"
            try:
                if AUDIT_LOG_FILE.exists():
                    lines = [line for line in AUDIT_LOG_FILE.read_text(encoding="utf-8").splitlines() if line.strip()]
                    if lines:
                        prev_hash = str(json.loads(lines[-1]).get("hash", "GENESIS"))
            except Exception as e:
                return False, "cannot read audit log: " + str(e)
            entry = {
                "ts": int(time.time()),
                "agent_id": agent_id,
                "action": action,
                "compartment": compartment,
                "item": item or "",
                "decision": decision,
                "reason": reason,
                "fingerprint_presented": fingerprint_presented,
                "fingerprint_expected": fingerprint_expected,
                "prev_hash": prev_hash,
            }
            payload = json.dumps(entry, sort_keys=True, separators=(",", ":"))
            entry["hash"] = hashlib.sha256((prev_hash + payload).encode("utf-8")).hexdigest()
            try:
                with open(AUDIT_LOG_FILE, "a", encoding="utf-8") as f:
                    f.write(json.dumps(entry, sort_keys=True) + "\n")
                    f.flush()
                    os.fsync(f.fileno())
                anchor_tmp = BASE / ".audit_log.anchor.tmp"
                anchor_tmp.write_text(entry["hash"] + "\n", encoding="utf-8")
                os.replace(anchor_tmp, BASE / "audit_log.anchor")
            except Exception as e:
                return False, "cannot write audit log: " + str(e)
            return True, entry
        finally:
            try:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
            finally:
                lock_file.close()


@app.get("/health")
def health():
    agents, policies = load_registry()
    return {"status": "ok", "version": 6, "agents": len(agents), "policies": len(policies), "token_required": True, "sod_enabled": True, "fingerprint_enabled": True, "deploy_enabled": True, "audit_log_enabled": True, "write_draft_enabled": True, "write_audit_enabled": True}



@app.post("/register-intent")
def register_intent(req: RegisterIntentRequest):
    intent, calculated, err = load_ticket_intent(req.item)
    if err:
        audit_log_append(
            "human-dashboard", "register-intent", "Tickets", req.item,
            "BLOCK", err, None, calculated,
        )
        return {"item": req.item, "allow": False, "reason": err, "intent_hash": calculated}
    registered = registered_intent_hash(req.item)
    if registered and registered != calculated:
        reason = "BLOCK - ticket intent changed after registration"
        audit_log_append(
            "human-dashboard", "register-intent", "Tickets", req.item,
            "BLOCK", reason, calculated, registered,
        )
        return {"item": req.item, "allow": False, "reason": reason, "intent_hash": calculated}
    if registered == calculated:
        return {
            "item": req.item,
            "allow": True,
            "reason": "ALLOW - ticket intent already registered",
            "intent_hash": calculated,
        }
    ok, result = audit_log_append(
        "human-dashboard", "register-intent", "Tickets", req.item,
        "ALLOW", "INTENT_REGISTERED", None, calculated,
    )
    if not ok:
        return {
            "item": req.item,
            "allow": False,
            "reason": "BLOCK - audit log write failed: " + str(result),
            "intent_hash": calculated,
        }
    return {
        "item": req.item,
        "allow": True,
        "reason": "ALLOW - ticket intent registered",
        "intent_hash": calculated,
    }

@app.get("/history")
def history(item: str = ""):
    return item_history(item)


@app.get("/fingerprint")
def fingerprint(item: str = ""):
    h = item_history(item)
    return {
        "item": h["item"],
        "draft_fingerprint": h["draft_fingerprint"],
        "nonprod_fingerprint": h["nonprod_fingerprint"],
        "production_fingerprint": h["production_fingerprint"],
        "approved_fingerprint": h["approved_fingerprint"],
        "draft_matches_nonprod": h["draft_fingerprint"] is not None and h["draft_fingerprint"] == h["nonprod_fingerprint"],
    }


@app.get("/audit")
def audit():
    if not AUDIT_LOG_FILE.exists():
        return {"entries": [], "corrupt_lines": 0}
    entries = []
    corrupt = 0
    with open(AUDIT_LOG_FILE, encoding="utf-8") as f:
        for raw in f:
            raw = raw.strip()
            if not raw:
                continue
            try:
                entries.append(json.loads(raw))
            except Exception:
                corrupt += 1
    anchor_file = BASE / "audit_log.anchor"
    anchor = anchor_file.read_text(encoding="utf-8").strip() if anchor_file.exists() else ""
    latest = str(entries[-1].get("hash", "")) if entries else ""
    return {
        "entries": entries,
        "corrupt_lines": corrupt,
        "anchor_match": bool(anchor and latest and anchor == latest),
    }


@app.post("/check")
def check(req: CheckRequest):
    allow, reason, decoded, hist, expected = decide_with_token(
        req.agent_id, req.action, req.compartment, req.resource, req.token, req.item, req.fingerprint
    )
    audit_log_append(
        req.agent_id, req.action, req.compartment, req.item,
        "ALLOW" if allow else "BLOCK", reason,
        req.fingerprint or None, expected,
    )
    return {
        "agent_id": req.agent_id,
        "action": req.action,
        "compartment": req.compartment,
        "item": req.item,
        "allow": allow,
        "decision": "ALLOW" if allow else "BLOCK",
        "reason": reason,
        "token_sub": str(decoded.get("sub")) if decoded else None,
        "token_group": str(decoded.get("group")) if decoded else None,
        "token_capability": str(decoded.get("capability")) if decoded else None,
        "token_exp": decoded.get("exp") if decoded else None,
        "fingerprint_presented": req.fingerprint or None,
        "fingerprint_expected": expected,
        "history": hist,
    }


@app.post("/deploy")
def deploy(req: DeployRequest):
    allow, reason, decoded, hist, expected = decide_with_token(
        req.agent_id, "write", "Non-Production", "", req.token, req.item, req.fingerprint
    )
    if not allow:
        audit_log_append(
            req.agent_id, "write", "Non-Production", req.item,
            "BLOCK", reason, req.fingerprint or None, expected,
        )
        return {
            "agent_id": req.agent_id,
            "action": "write",
            "compartment": "Non-Production",
            "item": req.item,
            "allow": False,
            "decision": "BLOCK",
            "reason": reason,
            "written": False,
            "written_fingerprint": None,
            "fingerprint_presented": req.fingerprint or None,
            "fingerprint_expected": expected,
            "history": hist,
        }
    # ALLOW only: copy the exact draft, atomically, then verify.
    src = BASE / "Drafts" / (req.item.strip().lower() + ".tf")
    dst = BASE / "Non-Production" / (req.item.strip().lower() + ".tf")
    tmp = BASE / "Non-Production" / ("." + req.item.strip().lower() + ".tf.tmp")
    try:
        data = src.read_bytes()
    except Exception as e:
        audit_log_append(
            req.agent_id, "write", "Non-Production", req.item,
            "BLOCK", "cannot read draft: " + str(e), req.fingerprint or None, expected,
        )
        return {
            "agent_id": req.agent_id,
            "action": "write",
            "compartment": "Non-Production",
            "item": req.item,
            "allow": False,
            "decision": "BLOCK",
            "reason": "cannot read draft: " + str(e),
            "written": False,
            "written_fingerprint": None,
            "fingerprint_presented": req.fingerprint or None,
            "fingerprint_expected": expected,
            "history": hist,
        }
    written_fp = hashlib.sha256(data).hexdigest()
    if expected and written_fp.lower() != expected.lower():
        audit_log_append(
            req.agent_id, "write", "Non-Production", req.item,
            "BLOCK", "written fingerprint does not match approved fingerprint", req.fingerprint or None, expected,
        )
        return {
            "agent_id": req.agent_id,
            "action": "write",
            "compartment": "Non-Production",
            "item": req.item,
            "allow": False,
            "decision": "BLOCK",
            "reason": "written fingerprint does not match approved fingerprint",
            "written": False,
            "written_fingerprint": written_fp,
            "fingerprint_presented": req.fingerprint or None,
            "fingerprint_expected": expected,
            "history": hist,
        }
    # G-04: log first, fail the deploy if the log fails.
    ok, log_result = audit_log_append(
        req.agent_id, "write", "Non-Production", req.item,
        "ALLOW", reason, req.fingerprint or None, expected,
    )
    if not ok:
        return {
            "agent_id": req.agent_id,
            "action": "write",
            "compartment": "Non-Production",
            "item": req.item,
            "allow": False,
            "decision": "BLOCK",
            "reason": "BLOCK - audit log write failed: " + str(log_result),
            "written": False,
            "written_fingerprint": None,
            "fingerprint_presented": req.fingerprint or None,
            "fingerprint_expected": expected,
            "history": hist,
        }
    try:
        tmp.write_bytes(data)
        os.replace(tmp, dst)
    except Exception as e:
        return {
            "agent_id": req.agent_id,
            "action": "write",
            "compartment": "Non-Production",
            "item": req.item,
            "allow": False,
            "decision": "BLOCK",
            "reason": "cannot write Non-Production: " + str(e),
            "written": False,
            "written_fingerprint": None,
            "fingerprint_presented": req.fingerprint or None,
            "fingerprint_expected": expected,
            "history": hist,
        }
    return {
        "agent_id": req.agent_id,
        "action": "write",
        "compartment": "Non-Production",
        "item": req.item,
        "allow": True,
        "decision": "ALLOW",
        "reason": reason,
        "written": True,
        "written_fingerprint": written_fp,
        "fingerprint_presented": req.fingerprint or None,
        "fingerprint_expected": expected,
        "history": item_history(req.item),
    }


@app.post("/write-draft")
def write_draft(req: WriteDraftRequest):
    allow, reason, decoded, hist, expected = decide_with_token(
        req.agent_id, "write", "Drafts", "", req.token, req.item, ""
    )
    if not allow:
        audit_log_append(
            req.agent_id, "write", "Drafts", req.item,
            "BLOCK", reason, None, expected,
        )
        return {
            "agent_id": req.agent_id,
            "action": "write",
            "compartment": "Drafts",
            "item": req.item,
            "allow": False,
            "decision": "BLOCK",
            "reason": reason,
            "written": False,
            "written_fingerprint": None,
            "history": hist,
        }
    # Zero Trust input validation, after token/policy/SoD pass.
    validation_reason = validate_draft_content(req.content, req.item) or draft_intent_check(req.item, req.content)
    if validation_reason:
        audit_log_append(
            req.agent_id, "write", "Drafts", req.item,
            "BLOCK", validation_reason, None, expected,
        )
        return {
            "agent_id": req.agent_id,
            "action": "write",
            "compartment": "Drafts",
            "item": req.item,
            "allow": False,
            "decision": "BLOCK",
            "reason": validation_reason,
            "written": False,
            "written_fingerprint": None,
            "history": hist,
        }
    data = str(req.content).encode("utf-8")
    written_fp = hashlib.sha256(data).hexdigest()
    # G-04: log first, fail the write if the log fails.
    ok, log_result = audit_log_append(
        req.agent_id, "write", "Drafts", req.item,
        "ALLOW", reason, None, written_fp,
    )
    if not ok:
        return {
            "agent_id": req.agent_id,
            "action": "write",
            "compartment": "Drafts",
            "item": req.item,
            "allow": False,
            "decision": "BLOCK",
            "reason": "BLOCK - audit log write failed: " + str(log_result),
            "written": False,
            "written_fingerprint": None,
            "history": hist,
        }
    dst = BASE / "Drafts" / (req.item.strip().lower() + ".tf")
    tmp = BASE / "Drafts" / ("." + req.item.strip().lower() + ".tf.tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, dst)
    except Exception as e:
        return {
            "agent_id": req.agent_id,
            "action": "write",
            "compartment": "Drafts",
            "item": req.item,
            "allow": False,
            "decision": "BLOCK",
            "reason": "cannot write Drafts: " + str(e),
            "written": False,
            "written_fingerprint": None,
            "history": hist,
        }
    return {
        "agent_id": req.agent_id,
        "action": "write",
        "compartment": "Drafts",
        "item": req.item,
        "allow": True,
        "decision": "ALLOW",
        "reason": reason,
        "written": True,
        "written_fingerprint": written_fp,
        "history": item_history(req.item),
    }


@app.post("/write-audit")
def write_audit(req: WriteAuditRequest):
    allow, reason, decoded, hist, expected = decide_with_token(
        req.agent_id, "write", "Audit-Results", "", req.token, req.item, ""
    )
    if not allow:
        audit_log_append(
            req.agent_id, "write", "Audit-Results", req.item,
            "BLOCK", reason, None, expected,
        )
        return {
            "agent_id": req.agent_id,
            "action": "write",
            "compartment": "Audit-Results",
            "item": req.item,
            "allow": False,
            "decision": "BLOCK",
            "reason": reason,
            "written": False,
            "written_fingerprint": None,
            "history": hist,
        }
    # The draft must exist; its SHA256 is the approved fingerprint.
    draft_fp = file_fingerprint(BASE / "Drafts" / (req.item.strip().lower() + ".tf"))
    if draft_fp is None:
        block_reason = "BLOCK - no draft file for audit: " + req.item
        audit_log_append(
            req.agent_id, "write", "Audit-Results", req.item,
            "BLOCK", block_reason, None, expected,
        )
        return {
            "agent_id": req.agent_id,
            "action": "write",
            "compartment": "Audit-Results",
            "item": req.item,
            "allow": False,
            "decision": "BLOCK",
            "reason": block_reason,
            "written": False,
            "written_fingerprint": None,
            "history": hist,
        }
    presented_fp = str(req.fingerprint or "").strip().lower()
    if not presented_fp or presented_fp != draft_fp.lower():
        block_reason = "BLOCK - SD-05 auditor fingerprint does not match current draft: " + req.item
        audit_log_append(
            req.agent_id, "write", "Audit-Results", req.item,
            "BLOCK", block_reason, presented_fp or None, draft_fp,
        )
        return {
            "agent_id": req.agent_id,
            "action": "write",
            "compartment": "Audit-Results",
            "item": req.item,
            "allow": False,
            "decision": "BLOCK",
            "reason": block_reason,
            "written": False,
            "written_fingerprint": None,
            "history": hist,
        }
    verdict = str(req.verdict or "").strip().upper()
    impact = str(req.impact or "").strip().upper()
    if verdict not in ("PASS", "FAIL"):
        block_reason = "BLOCK - verdict must be PASS or FAIL: " + req.item
        audit_log_append(
            req.agent_id, "write", "Audit-Results", req.item,
            "BLOCK", block_reason, None, draft_fp,
        )
        return {
            "agent_id": req.agent_id,
            "action": "write",
            "compartment": "Audit-Results",
            "item": req.item,
            "allow": False,
            "decision": "BLOCK",
            "reason": block_reason,
            "written": False,
            "written_fingerprint": None,
            "history": hist,
        }
    if impact not in ("LOW", "HIGH"):
        block_reason = "BLOCK - impact must be LOW or HIGH: " + req.item
        audit_log_append(
            req.agent_id, "write", "Audit-Results", req.item,
            "BLOCK", block_reason, None, draft_fp,
        )
        return {
            "agent_id": req.agent_id,
            "action": "write",
            "compartment": "Audit-Results",
            "item": req.item,
            "allow": False,
            "decision": "BLOCK",
            "reason": block_reason,
            "written": False,
            "written_fingerprint": None,
            "history": hist,
        }
    # drafted_by: only infra-drafter can write a draft, so a first
    # audit of a fresh item has no prior audit file to read it from.
    # Infer it here; keep the recorded value if one already exists.
    drafted_by = hist.get("drafted_by") or "infra-drafter"
    audit_data = {
        "item": (req.item or "").strip().upper(),
        "drafted_by": drafted_by,
        "audited_by": req.agent_id,
        "verdict": verdict,
        "impact": impact,
        "status": "AUDIT_PASSED" if verdict == "PASS" else "AUDIT_FAILED",
        "checks": req.checks or {},
        "fingerprint": draft_fp,
    }
    # G-04: log first, fail the write if the log fails.
    ok, log_result = audit_log_append(
        req.agent_id, "write", "Audit-Results", req.item,
        "ALLOW", reason, presented_fp, draft_fp,
    )
    if not ok:
        return {
            "agent_id": req.agent_id,
            "action": "write",
            "compartment": "Audit-Results",
            "item": req.item,
            "allow": False,
            "decision": "BLOCK",
            "reason": "BLOCK - audit log write failed: " + str(log_result),
            "written": False,
            "written_fingerprint": None,
            "history": hist,
        }
    dst = BASE / "Audit-Results" / (req.item.strip().lower() + ".yaml")
    tmp = BASE / "Audit-Results" / ("." + req.item.strip().lower() + ".yaml.tmp")
    try:
        tmp.write_text(yaml.safe_dump(audit_data, sort_keys=False), encoding="utf-8")
        os.replace(tmp, dst)
    except Exception as e:
        return {
            "agent_id": req.agent_id,
            "action": "write",
            "compartment": "Audit-Results",
            "item": req.item,
            "allow": False,
            "decision": "BLOCK",
            "reason": "cannot write Audit-Results: " + str(e),
            "written": False,
            "written_fingerprint": None,
            "history": hist,
        }
    return {
        "agent_id": req.agent_id,
        "action": "write",
        "compartment": "Audit-Results",
        "item": req.item,
        "allow": True,
        "decision": "ALLOW",
        "reason": reason,
        "written": True,
        "written_fingerprint": draft_fp,
        "audit": audit_data,
        "history": item_history(req.item),
    }


@app.get("/matrix")
def matrix():
    agents, _policies = load_registry()
    out = {}
    for agent_id in sorted(agents):
        out[agent_id] = {}
        for comp in COMPARTMENTS:
            w, _ = decide(agent_id, "write", comp, "")
            r, _ = decide(agent_id, "read", comp, "")
            out[agent_id][comp] = {
                "write": "ALLOW" if w else "BLOCK",
                "read": "ALLOW" if r else "BLOCK",
            }
    return out
