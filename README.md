# AgentGov — Agent Identity Governance Platform

AI agents should not draft, check, and ship their own work.

AgentGov treats every agent as an identity — with an owner, a group, and limited access. The agent that drafts a change never audits it, and never deploys it. Production is human-only.

> **Status:** Working local lab. Shim v6, token service v2, dashboard v27, drafter v2 — HEAD `c9fb618`. No real cloud, no production use yet.

Repo: https://github.com/shivoymalhotra9-wq/AgentGov- · Licence: MIT

## Why

Teams give agents real access on shared keys, with no clear answer to: which agent did this, what was it allowed to do, and who approved it?

AgentGov adds the same controls humans have — a registry, least-privilege access, separation of duties, short-lived tokens, and an audit log — enforced when the agent acts, not after.

## How it works

```mermaid
flowchart TB
    Human["Human creates a ticket"]
    Drafter["infra-drafter<br/>LLM proposes Terraform"]
    Token["Token service<br/>5-minute signed token"]
    Shim["Shim — the guard<br/>checks every request<br/>ALLOW or BLOCK"]
    Log["Hash-chained audit log"]

    subgraph Compartments["Separate compartments"]
        Drafts["Drafts"]
        Audit["Audit-Results"]
        NonProd["Non-Production"]
        Prod["Production — human only"]
    end

    Human --> Drafter
    Token -.-> Drafter
    Drafter --> Shim
    Shim --> Drafts
    Shim --> Audit
    Shim --> NonProd
    Shim --> Prod
    Shim --> Log
```

1. A human creates a ticket. An agent never creates its own.
2. The drafter proposes Terraform from the ticket. It decides nothing.
3. The token service gives it a token that lasts about 5 minutes.
4. The Shim checks the request and decides ALLOW or BLOCK. Only the Shim writes files.
5. Drafts, audit results, and deployments stay in separate compartments.
6. Every ALLOW and BLOCK is logged. If the log fails, the action fails.

The Shim does not read the ticket. The drafter builds the draft from the ticket — the Shim checks the draft request against the registry, the policies, and the item's history.

## The Shim's 7 checks

In order, first fail = BLOCK:

1. Fresh files — load registry and policies fresh
2. Shape — right action for that compartment
3. Registry — agent exists and is `active`
4. Token — valid, unexpired, matches the registry
5. Separation of duties + history — e.g. the drafter cannot audit or deploy its own item, and no deploy without a passed audit
6. Fingerprint — deploy must match the exact audited draft
7. Policy — a policy line must allow it, otherwise denied

## Who can do what

**Agents:** `infra-drafter` writes Drafts only · `security-auditor` writes Audit-Results only · `infra-deployer-nonprod` writes Non-Production only, after a passed audit. No agent writes Production. There is no admin agent.

**Humans:** approver, prod-deployer, platform-admin, and break-glass are separate roles. Only a human prod-deployer can deploy to Production, and only the exact approved fingerprint.

**Guardrails:** No agent changes permissions (G-01), overwrites another's work (G-02), deploys to Production without recorded human approval (G-03), acts without an audit log (G-04), or approves its own work (G-05).

## What's built

- Registry (`agents.yaml` / `humans.yaml`) and 6 policy lines in `policies.oci` — anything not listed is denied
- `check_policies.py` — offline check of the registry and policies
- Token service v2 — 5-minute RS256 tokens, suspended agents get none
- Shim v6 — runs the 7 checks, writes only on ALLOW
- Drafter v2 — local Ollama / Llama 3.2, temperature 0, allowlist only, no RAG
- Dashboard v27 — tickets and a simple console view

**Proof:** ITEM-001 passed audit (PASS / LOW) · ITEM-020 forged and expired tokens blocked · ITEM-022 live LLM draft allowed by the Shim, fingerprint verified (`25eaf65f…`)

## Run it

```bash
python3 check_policies.py
python3 -m uvicorn shim:app --port 8000
python3 drafter.py --item ITEM-022 --vcn-cidr 10.0.0.0/16 --subnet-cidr 10.0.1.0/24 --send
```

Nothing here creates real cloud resources.

## Not built yet

No real OCI, no Entra ID login (local YAML in the lab), no standalone auditor yet, no Attack Lab, no RAG.

## Next

1. Standalone auditor
2. ITEM-022 through approval → Non-Production → Production, human-only
3. Dashboard last, Attack Lab very last
4. Credential Broker — planned only, not built

## About

Built by Shivoy Malhotra in Toronto. A personal, vendor-neutral proof that agent identity governance works in code — registry, least privilege, separation of duties, and audit — not just in slides.
