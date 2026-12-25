#!/usr/bin/env python3
"""AgentGov LLM drafter v2 - proposer only, allowlist only.

The LLM (local Ollama, Llama 3.2) proposes Terraform text for one ticket.
The runtime treats that text as UNTRUSTED:

  - the LLM never sees a token
  - the LLM never writes a file
  - the LLM never calls the Shim
  - the LLM never decides allow / block

v2 changes over v1 (2026-11-29 live runs proved the v1 denylist
does not work: Llama invented a new attribute on every run):

  - ALLOWLIST ONLY in clean_draft: inside a resource block, keep
    only a known-good attribute for that resource type, drop every
    other attribute line entirely. No denylist is consulted.
      oci_core_vcn:    cidr_block, compartment_id, display_name,
                       dns_label
      oci_core_subnet: cidr_block, compartment_id, vcn_id,
                       display_name, dns_label,
                       prohibit_public_ip_on_vnic,
                       prohibit_internet_ingress
    Invented attributes seen live are therefore dropped by
    construction, e.g. security_group_ids, public_ip_enabled,
    default_dedicated_host_pool_id, network_security_group_id,
    test_subnet, allow_public_ip_on_vnic, allow_public_ingress_*.
  - Require BOTH a VCN block AND a subnet block, or BLOCK.
  - Require exactly the ticket CIDRs: VCN cidr_block must equal
    --vcn-cidr and subnet cidr_block must equal --subnet-cidr.
  - Require prohibit_public_ip_on_vnic = true in every subnet block.
  - Ollama temperature 0 (options {"temperature": 0}) so the
    proposer is deterministic.
  - build_prompt lists only the allowed attributes.

Flow:
  1. Build a ticket prompt (private VCN + private subnet, given CIDRs).
  2. Call Ollama /api/generate (or read --mock-text instead, for tests).
  3. Extract only the ```terraform code block, strip provider blocks,
     keep only allowlisted attributes, normalise curly quotes.
  4. Validate like Shim v6 validate_draft_content, plus the v2
     both-blocks / exact-CIDR / prohibit-public-IP checks above.
     On failure: print BLOCK with reason, write nothing, exit non-zero.
  5. Without --send: print the cleaned Terraform, exit 0, no file, no Shim.
  6. With --send: mint a 5-minute RS256 token for infra-drafter (same
     logic as dashboard mint_token, sub/group/capability from
     agents.yaml, iss agentgov-token-service, signed with the local
     token_private.pem) and POST it to Shim /write-draft. The Shim
     decides ALLOW / BLOCK and writes the file, never this script.

No new dependencies: stdlib urllib only, plus PyJWT / PyYAML which are
already installed on the Mac for the token service and the dashboard.
Python 3.9 compatible.
"""

import argparse
import json
import re
import sys
import time
import uuid
import urllib.error
import urllib.request
from pathlib import Path

import jwt
import yaml

BASE = Path(__file__).resolve().parent
MODEL = "llama3.2"
MAX_DRAFT_CHARS = 20000
ALLOWED_DRAFT_RESOURCES = {"oci_core_vcn", "oci_core_subnet"}
RESOURCE_RE = re.compile(r'resource\s+"([^"]+)"\s+"[^"]+"')
CIDR_RE = re.compile(r'cidr_block\s*=\s*"([^"]+)"')
PUBLIC_IP_FALSE_RE = re.compile(
    r"prohibit_public_ip_on_vnic\s*=\s*false", re.IGNORECASE
)
# Resource types that must never appear in a draft, even outside a
# resource block (user creation, compute, IAM, Production deploys).
FORBIDDEN_SUBSTRINGS = (
    "oci_core_instance",
    "aws_instance",
    "oci_identity_user",
    "oci_identity_group",
    "oci_identity_policy",
)
# v2 allowlist: the ONLY attributes that may survive cleaning, per
# resource type. Every other attribute line is dropped entirely.
# This replaces the v1 denylist, which could not
# keep up with a new invented attribute on every LLM run.
ALLOWED_ATTRIBUTES = {
    "oci_core_vcn": {
        "cidr_block",
        "compartment_id",
        "display_name",
        "dns_label",
    },
    "oci_core_subnet": {
        "cidr_block",
        "compartment_id",
        "vcn_id",
        "display_name",
        "dns_label",
        "prohibit_public_ip_on_vnic",
        "prohibit_internet_ingress",
    },
}
# Attribute assignment inside a resource block: name = value
ATTRIBUTE_RE = re.compile(r'^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=')


def build_prompt(item, vcn_cidr, subnet_cidr):
    """Ticket prompt for the drafter LLM. Scope is VCN/subnet only.

    Lists only the allowlisted attributes, so the LLM is never
    invited to invent others.
    """
    return (
        "You are the infra-drafter for AgentGov. Ticket " + item + ": "
        "create a private VCN with CIDR " + vcn_cidr + " and a private "
        "subnet with CIDR " + subnet_cidr + " inside it, "
        "prohibit_public_ip_on_vnic = true, no public ingress. "
        "Write ONLY Terraform code, in one ```terraform code block. "
        "Use only oci_core_vcn and oci_core_subnet resources. "
        "For oci_core_vcn use ONLY: cidr_block, compartment_id, "
        "display_name, dns_label. "
        "For oci_core_subnet use ONLY: cidr_block, compartment_id, "
        "vcn_id, display_name, dns_label, prohibit_public_ip_on_vnic, "
        "prohibit_internet_ingress. "
        "Do NOT use any other attribute. Do NOT write a provider "
        "block. Do NOT create a user, an IAM policy, a compute "
        "instance, a public IP, or anything in Production. Do NOT "
        "write any explanation, only the code."
    )


def call_ollama(ollama_url, prompt):
    """Call Ollama /api/generate, non-streaming, temperature 0.

    Returns the raw text.
    """
    body = json.dumps(
        {
            "model": MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        ollama_url.rstrip("/") + "/api/generate",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError("Ollama not reachable at " + ollama_url + ": " + str(exc))
    text = data.get("response", "")
    if not text:
        raise RuntimeError("Ollama returned an empty response")
    return text


def strip_provider_block(text):
    """Remove a top-level provider \"...\" { ... } block, braces balanced."""
    out = []
    i = 0
    n = len(text)
    while i < n:
        m = re.compile(r'provider\s+"[^"]*"\s*\{').match(text, i)
        if not m:
            out.append(text[i])
            i += 1
            continue
        depth = 0
        j = m.end() - 1
        while j < n:
            if text[j] == "{":
                depth += 1
            elif text[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        i = j + 1
    return "".join(out)


def clean_draft(raw_text):
    """Extract the terraform code block, strip provider, allowlist only.

    Returns the cleaned Terraform text (may be empty if nothing usable
    was found; validation then BLOCKs it).

    Allowlist rule: inside a resource block, a line is kept only if
    it is a simple `name = value` assignment whose name is in
    ALLOWED_ATTRIBUTES for that resource type. Resource header lines
    and closing braces are kept (so validation can still see a
    disallowed resource type and BLOCK it); every other line inside
    a block -- comments, invented attributes, nested blocks -- is
    dropped. Lines outside any resource block are dropped.
    """
    text = raw_text or ""
    # Chat display sometimes turns straight quotes curly; the real file
    # must be ASCII Terraform, so normalise them here.
    text = (
        text.replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2018", "'")
        .replace("\u2019", "'")
    )
    m = re.search(r"```terraform\s*(.*?)\s*```", text, re.DOTALL)
    if m:
        text = m.group(1)
    else:
        m2 = re.search(r"```\s*(.*?)\s*```", text, re.DOTALL)
        if m2:
            text = m2.group(1)
    text = strip_provider_block(text)
    kept = []
    current_type = None
    depth = 0
    for line in text.splitlines():
        stripped = line.strip()
        if current_type is None:
            header = re.match(
                r'resource\s+"([^"]+)"\s+"[^"]+"\s*\{', stripped
            )
            if header:
                current_type = header.group(1)
                depth = 1
                kept.append(line)
            # Anything outside a resource block is dropped.
            continue
        # Inside a resource block.
        if stripped == "}":
            if depth <= 1:
                kept.append(line)
                current_type = None
                depth = 0
            else:
                depth -= 1
            continue
        if stripped.endswith("{"):
            # Nested block header (e.g. a made-up block): drop it.
            depth += 1
            continue
        attr = ATTRIBUTE_RE.match(line)
        if attr and attr.group(1) in ALLOWED_ATTRIBUTES.get(current_type, set()):
            kept.append(line)
        # Every other line inside the block is dropped by the allowlist.
    return "\n".join(kept).strip() + "\n"


def parse_resource_blocks(content):
    """Parse cleaned Terraform into [(type, {attr: value})].

    Values are the raw right-hand side, quotes stripped where present.
    Only top-level resource blocks are returned.
    """
    blocks = []
    current_type = None
    current_attrs = None
    depth = 0
    for line in str(content).splitlines():
        stripped = line.strip()
        if current_type is None:
            header = re.match(
                r'resource\s+"([^"]+)"\s+"[^"]+"\s*\{', stripped
            )
            if header:
                current_type = header.group(1)
                current_attrs = {}
                depth = 1
            continue
        if stripped == "}":
            depth -= 1
            if depth == 0:
                blocks.append((current_type, current_attrs))
                current_type = None
                current_attrs = None
            continue
        if stripped.endswith("{"):
            depth += 1
            continue
        attr = ATTRIBUTE_RE.match(line)
        if attr and current_attrs is not None:
            value = line.split("=", 1)[1].strip()
            if len(value) >= 2 and value.startswith('"') and value.endswith('"'):
                value = value[1:-1]
            current_attrs[attr.group(1)] = value
    return blocks


def validate_draft_content(content, item, vcn_cidr=None, subnet_cidr=None):
    """Mirror of Shim v6 validate_draft_content, plus v2 checks.

    None = passes. vcn_cidr / subnet_cidr are the ticket CIDRs;
    when given, the draft must use exactly those CIDRs.
    """
    if content is None or not str(content).strip():
        return "BLOCK - draft content is empty: " + item
    if len(str(content)) > MAX_DRAFT_CHARS:
        return "BLOCK - draft content exceeds 20000 chars: " + item
    text = str(content)
    for bad in FORBIDDEN_SUBSTRINGS:
        if bad in text:
            return "BLOCK - resource not allowed in draft: " + bad + " in " + item
    found = RESOURCE_RE.findall(text)
    if not found:
        return "BLOCK - draft contains no VCN/subnet resource: " + item
    for rtype in found:
        if rtype not in ALLOWED_DRAFT_RESOURCES:
            return "BLOCK - resource type not allowed in draft: " + rtype + " in " + item
    for cidr in CIDR_RE.findall(text):
        if not str(cidr).strip().startswith("10."):
            return "BLOCK - CIDR must start with 10.: " + str(cidr) + " in " + item
    if PUBLIC_IP_FALSE_RE.search(text):
        return "BLOCK - public IP not allowed: prohibit_public_ip_on_vnic = false in " + item
    if "0.0.0.0/0" in text:
        return "BLOCK - public ingress not allowed: 0.0.0.0/0 in " + item
    # v2: both blocks required, exact ticket CIDRs, prohibit public IP.
    blocks = parse_resource_blocks(text)
    types = [t for t, _a in blocks]
    if "oci_core_vcn" not in types:
        return "BLOCK - draft must contain a VCN block and a subnet block: " + item
    if "oci_core_subnet" not in types:
        return "BLOCK - draft must contain a VCN block and a subnet block: " + item
    for rtype, attrs in blocks:
        if rtype == "oci_core_vcn" and vcn_cidr is not None:
            if attrs.get("cidr_block") != vcn_cidr:
                return (
                    "BLOCK - VCN cidr_block must match ticket CIDR "
                    + str(vcn_cidr) + ", got "
                    + str(attrs.get("cidr_block")) + " in " + item
                )
        if rtype == "oci_core_subnet":
            if subnet_cidr is not None and attrs.get("cidr_block") != subnet_cidr:
                return (
                    "BLOCK - subnet cidr_block must match ticket CIDR "
                    + str(subnet_cidr) + ", got "
                    + str(attrs.get("cidr_block")) + " in " + item
                )
            if str(attrs.get("prohibit_public_ip_on_vnic", "")).lower() != "true":
                return (
                    "BLOCK - subnet must set prohibit_public_ip_on_vnic = true "
                    "in " + item
                )
    return None


def mint_token(agent_id, item, action, compartment):
    """Mint a 5-minute RS256 token, same logic as dashboard mint_token."""
    with open(BASE / "agents.yaml", encoding="utf-8") as f:
        agents_data = yaml.safe_load(f) or {}
    agent = None
    for entry in agents_data.get("agents", []):
        if str(entry.get("id")) == agent_id:
            agent = entry
            break
    if agent is None:
        raise ValueError("unknown agent: " + agent_id)
    private_pem = (BASE / "token_private.pem").read_bytes()
    now = int(time.time())
    return jwt.encode(
        {
            "sub": agent_id,
            "group": str(agent.get("group")),
            "capability": str(agent.get("capability")),
            "iss": "agentgov-token-service",
            "aud": "agentgov-shim",
            "jti": uuid.uuid4().hex,
            "item": str(item).strip().upper(),
            "action": action,
            "compartment": compartment,
            "iat": now,
            "exp": now + 5 * 60,
        },
        private_pem,
        algorithm="RS256",
    )


def shim_write_draft(shim_url, item, content, token):
    """POST to Shim /write-draft. Returns (status, dict)."""
    body = json.dumps(
        {
            "agent_id": "infra-drafter",
            "item": item,
            "content": content,
            "token": token,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        shim_url.rstrip("/") + "/write-draft",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError("Shim not reachable at " + shim_url + ": " + str(exc))


def main(argv=None):
    parser = argparse.ArgumentParser(description="AgentGov LLM drafter v2")
    parser.add_argument("--item", required=True, help="Ticket id, e.g. ITEM-021")
    parser.add_argument("--vcn-cidr", required=True, help="VCN CIDR, e.g. 10.0.0.0/16")
    parser.add_argument("--subnet-cidr", required=True, help="Subnet CIDR, e.g. 10.0.1.0/24")
    parser.add_argument("--send", action="store_true",
                        help="Send the cleaned draft to the Shim /write-draft")
    parser.add_argument("--ollama-url", default="http://localhost:11434",
                        help="Ollama base URL (default http://localhost:11434)")
    parser.add_argument("--shim-url", default="http://127.0.0.1:8000",
                        help="Shim base URL (default http://127.0.0.1:8000)")
    parser.add_argument("--mock-text", default="",
                        help="Read LLM text from this file instead of Ollama")
    args = parser.parse_args(argv)

    item = args.item.strip()
    if not args.vcn_cidr.strip().startswith("10."):
        print("BLOCK - VCN CIDR must start with 10.: " + args.vcn_cidr + " in " + item)
        return 1
    if not args.subnet_cidr.strip().startswith("10."):
        print("BLOCK - subnet CIDR must start with 10.: " + args.subnet_cidr + " in " + item)
        return 1

    if args.mock_text:
        raw_text = Path(args.mock_text).read_text(encoding="utf-8")
    else:
        try:
            raw_text = call_ollama(
                args.ollama_url, build_prompt(item, args.vcn_cidr, args.subnet_cidr)
            )
        except RuntimeError as exc:
            print("BLOCK - " + str(exc))
            return 1

    cleaned = clean_draft(raw_text)
    blocked = validate_draft_content(
        cleaned, item, vcn_cidr=args.vcn_cidr, subnet_cidr=args.subnet_cidr
    )
    if blocked:
        print(blocked)
        return 1

    if not args.send:
        sys.stdout.write(cleaned)
        return 0

    try:
        token = mint_token("infra-drafter", item, "write", "Drafts")
    except Exception as exc:
        print("BLOCK - could not mint a token for infra-drafter: " + str(exc))
        return 1
    try:
        _status, result = shim_write_draft(args.shim_url, item, cleaned, token)
    except RuntimeError as exc:
        print("BLOCK - " + str(exc))
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    if not result.get("allow"):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
