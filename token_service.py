#!/usr/bin/env python3
"""AgentGov Day 2 - token service, version 2.

Two keys, two jobs:
  token_private.pem - mints tokens. Token service only. Never share,
      never push to GitHub. File permission 600.
  token_public.pem  - verifies tokens. Shim only, later. Public, safe
      to share inside the project, it cannot mint a token.

A token is a RS256 JWT, 5 minutes only:
  sub  = agent id, e.g. infra-drafter
  group = agent's group, from agents.yaml, e.g. infra-drafters
  capability = from agents.yaml, e.g. DRAFT_WRITE
  iss  = agentgov-token-service
  iat  = issued now, exp = now + 5 minutes

v2 change over v1: mint reads agents.yaml, it does not hard-code
the drafter. Any of the 3 agents can be minted for, with the group
and capability from the registry. Unknown agent = no token.
Suspended agent (status != active) = no token. That is the kill
switch at mint time - the shim also re-checks status on every call.

The language model never sees a token. The shim never mints one.

Usage, from inside the AgentGov folder:
  python3 token_service.py mint infra-drafter
  python3 token_service.py mint security-auditor
  python3 token_service.py mint infra-deployer-nonprod
  python3 token_service.py verify <token>
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
import yaml

BASE = Path(__file__).parent
PRIVATE_KEY_FILE = BASE / "token_private.pem"
PUBLIC_KEY_FILE = BASE / "token_public.pem"
AGENTS_FILE = BASE / "agents.yaml"


def load_or_create_keys():
    """Return (private_pem, public_pem). Create once, reuse after."""
    if PRIVATE_KEY_FILE.exists() and PUBLIC_KEY_FILE.exists():
        return PRIVATE_KEY_FILE.read_bytes(), PUBLIC_KEY_FILE.read_bytes()
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_pem = key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    PRIVATE_KEY_FILE.write_bytes(private_pem)
    PUBLIC_KEY_FILE.write_bytes(public_pem)
    try:
        PRIVATE_KEY_FILE.chmod(0o600)
    except Exception:
        pass
    print("Keys created: token_private.pem (600, private) + token_public.pem")
    return private_pem, public_pem


def load_agents():
    """Return {agent_id: entry} from agents.yaml."""
    with open(AGENTS_FILE, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    agents = {}
    for entry in data.get("agents", []):
        agents[str(entry.get("id"))] = entry
    return agents


def mint(agent_id, group, capability, item, action, compartment, minutes=5):
    private_pem, _public_pem = load_or_create_keys()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": agent_id,
        "group": group,
        "capability": capability,
        "iss": "agentgov-token-service",
        "aud": "agentgov-shim",
        "jti": uuid.uuid4().hex,
        "item": str(item).strip().upper(),
        "action": action,
        "compartment": compartment,
        "iat": now,
        "exp": now + timedelta(minutes=minutes),
    }
    return jwt.encode(payload, private_pem, algorithm="RS256")


def mint_for_agent(agent_id, item, action, compartment):
    """Mint for one agent from the registry. Returns (token, error)."""
    try:
        agents = load_agents()
    except Exception as e:
        return None, "BLOCK - cannot read agents.yaml: " + str(e)
    agent = agents.get(agent_id)
    if agent is None:
        return None, "BLOCK - unknown agent: " + agent_id
    if str(agent.get("status")) != "active":
        return None, "BLOCK - agent is not active: " + agent_id
    group = str(agent.get("group"))
    capability = str(agent.get("capability"))
    if not group or not capability:
        return None, "BLOCK - agent has no group/capability in registry: " + agent_id
    return mint(agent_id, group, capability, item, action, compartment, minutes=5), None


def verify(token):
    _private_pem, public_pem = load_or_create_keys()
    return jwt.decode(
        token, public_pem, algorithms=["RS256"],
        issuer="agentgov-token-service",
        audience="agentgov-shim",
        options={"require": ["exp", "iat", "iss", "aud", "jti"]},
    )


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 token_service.py mint <agent_id> | verify <token>")
        return 1
    if sys.argv[1] == "mint":
        if len(sys.argv) != 6:
            print("Usage: python3 token_service.py mint <agent_id> <ITEM-001> <read|write> <compartment>")
            return 1
        agent_id, item, action, compartment = sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]
        token, err = mint_for_agent(agent_id, item, action, compartment)
        if err:
            print(err)
            return 1
        print(token)
        return 0
    if sys.argv[1] == "verify":
        if len(sys.argv) < 3:
            print("Usage: python3 token_service.py verify <token>")
            return 1
        try:
            decoded = verify(sys.argv[2])
        except jwt.ExpiredSignatureError:
            print("BLOCK - token expired")
            return 1
        except Exception as e:
            print("BLOCK - invalid token: " + str(e))
            return 1
        print("OK - verified:")
        for k in ("sub", "group", "capability", "iss", "aud", "jti", "item", "action", "compartment", "exp"):
            print("  " + k + ": " + str(decoded.get(k)))
        return 0
    print("Usage: python3 token_service.py mint <agent_id> | verify <token>")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
