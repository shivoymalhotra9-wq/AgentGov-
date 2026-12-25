# AgentGov — Agent Identity Governance Platform

AI agents should not draft, check, and ship their own work.

AgentGov treats every agent as an identity — with an owner, a group, and limited access. The agent that drafts a change never audits it, and never deploys it. Production is human-only.

> **Status:** Working local proof. Dashboard LLM wiring live 15 Dec 2026 (ITEM-001, commit `dd0f776`); Shim hardening live 19 Dec 2026 (commit `bd7f9e8`); mini-IVIP visibility live 24 Dec 2026 (commit `7c628f3`); Claude-review hardening live 25 Dec 2026. No real cloud, no production use, nothing applied to OCI. "Production" is a local folder.

Repo: https://github.com/shivoymalhotra9-wq/AgentGov- · Licence: MIT · Portfolio: https://shivoy-portfolio.vercel.app

## Why

Teams give agents real access on shared keys, with no clear answer to: which agent did this, what was it allowed to do, and who approved it?

AgentGov adds the same controls humans have — a registry, least-privilege access, separation of duties, short-lived tokens, and an audit log — enforced when the agent acts, not after.

## How it works

```mermaid
flowchart TB
    Human["Human creates ticket"]
    Dashboard["Dashboard<br/>strict structured fields only"]
    LLM["Local LLM<br/>Ollama / Llama 3.2<br/>proposes Terraform"]
    Clean["Allowlist + validation<br/>fixed code"]
    Shim["Shim — the gate<br/>7 checks, ALLOW or BLOCK<br/>writes agent files itself"]
    Log["Hash-chained audit log"]
    Drafts["Drafts"]
    Audit["Audit-Results"]
    NonProd["Non-Production"]
    Prod["Production — human only"]
    IVIP["Mini-IVIP — read-only visibility<br/>architecture, effective access<br/>ticket story, timeline, flags"]

    Human --> Dashboard --> LLM --> Clean --> Shim
    Shim --> Drafts
    Shim --> Audit
    Shim --> NonProd
    Shim --> Log
    NonProd -. "human preview + approve<br/>exact fingerprint" .-> Prod
    Log -. reads .-> IVIP
    Drafts -. reads .-> IVIP
    Audit -. reads .-> IVIP
    NonProd -. reads .-> IVIP
    Prod -. reads .-> IVIP
```

1. A human creates a ticket. An agent never creates its own. Before drafting, dashboard checks Shim alive (`GET /health`) and fails closed — gate confirmed before model called.
2. For a VCN/subnet ticket, the dashboard builds a strict prompt from structured fields only — item, VCN CIDR, subnet CIDR. No free-text description, no token reaches the model.
3. The local LLM proposes Terraform text. It decides nothing, writes nothing.
4. Fixed code cleans the text with an allowlist (only permitted VCN/subnet attributes survive) and validates exact ticket CIDRs. Failure stops the run — no silent fallback.
5. The dashboard mints a 5-minute RS256 token server-side for one agent, item, action and compartment. It is single-use. The browser and the model never see it.
6. The Shim checks every agent request and decides ALLOW or BLOCK. On ALLOW it logs first, then writes the file itself.
7. Draft, audit, and non-production deploy are three different identities. An agent attempt to write Production is BLOCKED by policy and logged.
8. A human previews the draft, audit result and fingerprint, then approves the exact fingerprint into Production.

The Shim reads the frozen ticket intent. Dashboard registers its hash in the Shim audit log; Shim blocks changed ticket intent and drafts whose CIDRs/public-IP setting differ from that intent.

## The Shim's 7 checks

In order, first fail = BLOCK:

1. Shape — right action for that compartment
2. Fresh files — registry and policies read fresh
3. Registry — agent exists and is `active`
4. Token — RS256 signature, expiry, issuer, audience, registry claims, item/action/compartment binding, and single-use `jti`
5. Separation of duties + history — the drafter cannot audit or deploy its own item; no deploy without `AUDIT_PASSED`
6. Fingerprint — deploy must present fingerprint matching current draft and audited fingerprint; draft changed after audit BLOCKED (SD-05)
7. Policy — a policy line must allow it, otherwise denied

## Who can do what

**Agents:** `infra-drafter` writes Drafts only · `security-auditor` writes Audit-Results only · `infra-deployer-nonprod` writes Non-Production only, after a passed audit. No agent writes Production. There is no admin agent.

**Humans:** approver, prod-deployer, platform-admin, and break-glass are separate roles in `humans.yaml`. Only a human prod-deployer pushes to Production, and only the exact approved fingerprint.

**Guardrails:** No agent changes permissions (G-01), overwrites another's work (G-02), takes a production action without human approval (G-03), acts without an audit log entry (G-04), or approves its own work (G-05).

## What's built

- Registry (`agents.yaml` / `humans.yaml`) and 6 policy lines in `policies.oci` — anything not listed is denied
- `agentgov-day2-check-policies.py` — offline static check of registry and policies (C1–C7)
- Short-lived RS256 tokens — private key signs server-side, Shim verifies with the public key only, algorithm pinned
- Shim v6 — 7 checks, hash-chained audit log, writes agent files only on ALLOW
- Drafter v2 — local Ollama / Llama 3.2, temperature 0, allowlist only, exact-CIDR validation, no RAG
- Dashboard — ticket flow, wired LLM Run for VCN/subnet tickets, approval preview with live fingerprint re-check
- Shim hardening (19 Dec 2026) — audited-fingerprint check at deploy, drafter-strength validation (VCN + subnet blocks, `prohibit_public_ip_on_vnic = true` required), health check before LLM
- Mini-IVIP (24 Dec 2026) — read-only identity visibility at `/ivip` and `python3 ivip.py`: architecture, agent/human effective access, ticket dropdown story, ticket/draft/audit content, journey fingerprints with click-to-copy, timeline, risk flags, hash-chain replay. IVIP reads, Shim enforces; no writes, no tokens
- Ticket-intent verification (25 Dec 2026) — frozen intent hash registered in Shim audit log; changed ticket or wrong-CIDR draft BLOCKED
- Hardening (25 Dec 2026) — strict item IDs/path containment, POST + CSRF dashboard actions, auditor verdict bound to exact draft fingerprint, strict Shim Terraform allowlist, XSS escaping, strict CIDR before LLM, exact subnet audit, bound single-use tokens, locked/anchored audit log, calculated IVIP Production/chain status, automated tests

**Proof:** ITEM-001 wired dashboard run, 15 Dec 2026 — LLM draft, audit PASS / LOW / `AUDIT_PASSED`, agent BLOCKED from Production, human approved, fingerprint `99936435…` identical in Drafts, Non-Production and Production · ITEM-022 live LLM draft allowed by the Shim (`25eaf65f…`) · forged and expired tokens BLOCKED · 19 Dec hardening: tampered-after-audit draft `db040200…` BLOCKED, subnet-only draft BLOCKED, clean ITEM-001 VERIFIED `99936435…` · 24 Dec mini-IVIP: chain VALID, fingerprints ALL SAME, risk flags incl Production attempt/tamper/invalid draft/known gap

## Run it

```bash
python3 -m pip install -r requirements.txt
python3 token_service.py mint infra-drafter ITEM-001 write Drafts
python3 agentgov-day2-check-policies.py
python3 -m unittest discover -s tests -v
python3 -m uvicorn shim:app --port 8000
python3 -m uvicorn dashboard:app --port 8001
```

The token command creates local keys on a fresh copy; do not share its output. Then open http://127.0.0.1:8001, create a private VCN ticket, run it, preview, and approve. Open http://127.0.0.1:8001/ivip for identity visibility, or run `python3 ivip.py`. Requires local Ollama with `llama3.2` pulled. Nothing here creates real cloud resources.

## Separation-of-duties definitions

- SD-01: drafter cannot deploy its own draft.
- SD-02: drafter cannot audit its own draft.
- SD-03: auditor cannot deploy what it audited.
- SD-04: same-owner agents should not draft and deploy the same item. One-person proof exception: Shivoy owns all three agents, so separation is by identity/role, not owner.
- SD-05: no deploy without `AUDIT_PASSED` and exact audited fingerprint.
- SD-06: no agent deploys Production.
- SD-07: approver should not own the drafting/deploying agent. One-person proof exception: Shivoy holds human roles and owns agents, so separation is by role, not person.

## Known gaps

Stated plainly, because they are the next work:

- The human Production push is a dashboard direct copy — it does not go through the Shim or the audit log yet, and `/approve` has no real human sign-in yet. The Shim is the sole gate for **agent** writes.
- One person holds all human roles and owns all three agents in this proof; separation is by identity and role, not by owner. Dashboard holds agent identities and the private signing key in one local process; separate issuer/agent processes are future work.
- Human sign-in and human Production through Shim/audit are deliberately parked next hardening work, not built yet.
- No real OCI, no Entra ID / Okta / SAML / LDAP, no compliance claim.

## Next

2. Playbook Governance — identity bound to approved playbook version/hash/tools, Shim enforces
3. Proposal Cache (G-06) — cache proposals, never approvals; hit still validation, Shim, audit, human
4. Credential Broker — local encrypted vault, agent sees results, never raw credentials
5. RAG, auditor-side only — explains verdicts, never decides them
6. Attack Lab — red-team tests, last

## About

Built by Shivoy Malhotra in Toronto, AI-assisted, explained and owned by hand. A personal, vendor-neutral proof that agent identity governance works in code — registry, least privilege, separation of duties, short-lived tokens, and audit — not just in slides.
