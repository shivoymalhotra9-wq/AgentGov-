AgentGov — Agent Identity Governance Platform
AI agents that draft infrastructure code should not also check and ship their own work.
If one agent can draft, approve, and deploy, one hallucination or one injected instruction can reach production unchecked — with no clear proof of who did what, or who allowed it.
AgentGov fixes that. It treats every AI agent as a first-class identity: each agent has an owner, a group, a status, and only the access its compartment allows. The agent that makes a change is never the agent that checks it, and never the agent that ships it to production.
Status — working local lab, Dec 1, 2026. Enforcement Shim v6, token service v2, dashboard v27, and LLM drafter v2 are built and on GitHub (HEAD c9fb618). An LLM agent has drafted real Terraform, the Shim allowed it, and the fingerprint verified. No users yet, no production use, no real cloud deployed. What is built and what is still design are kept separate in this README, on purpose.
>
Repo: https://github.com/shivoymalhotra9-wq/AgentGov- · Licence: MIT
Why this exists
Teams are giving agents real access — drafting Terraform, changing cloud resources, touching data — often on a shared key or a borrowed human account. When something goes wrong, there is no clean answer to three basic questions:
Which agent did this?
What was it allowed to do?
Who approved it?
Human identity governance solved this years ago with a registry, least-privilege groups, separation of duties, short-lived credentials, and an audit log. Agents need the same controls, enforced at the moment of the tool call — not in a prompt, and not after the fact.
AgentGov is that control layer, built vendor-neutral and in the open, so a small team can run it without buying a whole identity platform.
What it does, in plain words
Every agent is listed in a registry with an owner, a group, and a status.
Every call goes through one guard — the Shim. Nothing writes directly.
The Shim checks the caller's token, group, policy, and history before it allows anything.
Drafts, audit results, and deployments live in separate compartments, so evidence never overwrites the work it checked.
Production is human-only, for every deployment — low risk and high risk alike.
Every allow and every block is written to a hash-chained audit log. Edit a line and the chain breaks.
The model never sees a token, and never makes a security decision. The model proposes. Deterministic code decides.
Architecture — how everything flows
Read this top to bottom. It is the whole system.
flowchart TB
    Human["Human requester<br/>creates a ticket<br/>an agent never creates its own ticket"]
    Drafter["infra-drafter (agent)<br/>LLM proposes Terraform<br/>from the ticket — proposer only"]
    Token["Token service<br/>5-minute RS256 JWT<br/>holds the private key"]
    Shim["Enforcement Shim — the guard<br/>FastAPI, port 8000<br/>reads registry + policy fresh<br/>on every call, decides ALLOW / BLOCK<br/>and writes the file itself on ALLOW"]
    Log["Hash-chained audit log<br/>audit_log.jsonl<br/>every ALLOW and BLOCK"]

    subgraph Compartments["Compartments — four separate stores"]
        Drafts["Drafts<br/>infra-drafter writes"]
        Audit["Audit-Results<br/>security-auditor writes"]
        NonProd["Non-Production<br/>deployer-nonprod writes<br/>only after AUDIT_PASSED"]
        Prod["Production (simulated)<br/>human prod-deployer only<br/>no agent, ever"]
    end

    Human --> Drafter
    Token -.->|"mints a 5-minute token<br/>for the agent"| Drafter
    Drafter -->|"asks, with token"| Shim
    Shim --> Drafts
    Shim --> Audit
    Shim --> NonProd
    Shim --> Prod
    Shim --> Log
How to read it:
A human starts the work. A ticket is a human request — for example, "create a private VCN, 10.0.0.0/16, with a private subnet, 10.0.1.0/24, no public IP." An agent never invents its own ticket.
The drafter proposes. The LLM drafter reads the ticket fields and proposes Terraform. It has no token of its own in the model, it writes no file, and it decides nothing.
The token service issues a short pass. When the drafter is ready to submit, it gets a signed token that lives for about five minutes. The token service holds the private key. The Shim holds only the public key, so the Shim can verify a token but can never create one.
The Shim decides. Every write — draft, audit result, deploy — is a request to the Shim with a token attached. The Shim runs its checks (next section), and only on ALLOW does the Shim itself write the file, atomically, and verify what landed.
Compartments keep jobs apart. A draft lives in Drafts. Its audit lives in Audit-Results, in a different store. A deployment to Non-Production is a third store. Production is a fourth, and no agent can write there.
The log records both outcomes. An ALLOW and a BLOCK are both logged, with the reason. If the log write fails, the action fails — there is no silent, unlogged write.
Human login in this lab is a local YAML identity file, with the role logged on every action. Microsoft Entra ID with OIDC and MFA is the designed path for a real deployment. It is not built yet, and this README does not claim it is.
Does the Shim read the ticket?
No — and that split is deliberate.
The drafter reads the ticket and builds the draft from it, so the CIDRs and the request in the draft have to match what the human asked for. The Shim never opens the ticket. It receives the draft request — who is calling, with what token, to write what resource, in which compartment, for which item — and checks that request against the registry, policies.oci, and the item's history.
So if a ticket asks for production, or for high-priority work in production, the work still has to pass the Shim — and the Shim will block an agent from Production on the compartment and policy rule, not because it read the ticket. The ticket decides what was asked for. The Shim decides whether this caller may do it.
The Shim's seven checks, in order
These checks run inside the Shim the moment a drafter, auditor, or deployer sends a request with its token. The first failure is a BLOCK. There is no partial pass, and no override in code.
#
Check
What it asks
If it fails
1
Fresh files
Load agents.yaml and policies.oci fresh from disk on this call
Fail closed — a stale or unreadable rulebook grants nothing
2
Shape
Do action, compartment, and resource match? Drafts takes drafts, Audit-Results takes audit-results, Non-Production and Production take deployments
BLOCK — wrong shape for that compartment
3
Registry
Does this agent exist, and is its status active?
BLOCK — unknown agent, or suspended agent, even inside a valid token window
4
Token
Is there a token? Is the signature valid, is it unexpired, and do its subject, group, and capability match the registry right now?
BLOCK — no token, forged token, or expired token
5
Separation of duties + history
What already happened to this item? Who drafted it, who audited it, did it pass?
BLOCK — for example SD-01, SD-02, SD-03, SD-05 below
6
Fingerprint
For a deploy, does the fingerprint presented match the SHA-256 of the exact draft that was audited?
BLOCK — no fingerprint, or the draft changed after audit
7
Policy
Does a line in policies.oci allow this group to do this verb on this resource in this compartment?
BLOCK — anything not listed is denied by default
Check five is the one people ask about most. It does not read the ticket. It reads the item's history — the draft file, the audit file, and who wrote each one — together with the caller's group from the registry. That is how the Shim can say "you drafted this, so you cannot deploy it" without trusting anything the agent claims about itself.
After ALLOW, the Shim writes the file itself, verifies the written fingerprint, and appends the decision to the hash-chained log. After BLOCK, nothing is written, and the block is still logged.
Ticket to production — the full flow
flowchart LR
    Ticket["1. Ticket<br/>human requester"] --> Draft["2. Draft<br/>infra-drafter<br/>writes Drafts only"]
    Draft --> AuditStep["3. Audit<br/>security-auditor<br/>deterministic checks"]
    AuditStep -->|FAIL| Stop["STOP<br/>no human override"]
    AuditStep -->|PASS| NonProd["4. Non-Production<br/>deployer-nonprod<br/>exact fingerprint only"]
    NonProd --> Review["5. Human review<br/>approve exact fingerprint"]
    Review --> ProdStep["6. Production<br/>human prod-deployer only"]
    ProdStep --> Verify["7. Verify<br/>auditor read-only<br/>then human review"]
    Verify -->|VERIFIED| Done["Done"]
    Verify -->|FLAGGED| Draft
A human creates the ticket.
infra-drafter writes the draft to Drafts only.
security-auditor checks the Terraform itself — private VCN, private subnet with no public IP, no public ingress, only allowed resource types — and writes PASS or FAIL, LOW or HIGH, with the draft fingerprint, to Audit-Results.
A FAIL stops the item. No human can bypass a failed audit.
A PASS lets infra-deployer-nonprod deploy that exact audited version to Non-Production. It can read Drafts. It cannot write Drafts, and it cannot write Production.
A human reviews the Non-Production result and approves that exact fingerprint.
A human prod-deployer — a separate role from approver and from platform-admin — deploys that exact version to Production.
Verification runs twice: the auditor in read-only mode compares what landed in Production to the approved fingerprint and writes VERIFIED or FLAGGED, then a human reviews that result. A flagged item goes through the full cycle again. The deployer cannot clear its own flag.
Who can do what
Agents
Agent
Group
Can do
Can never do
infra-drafter
infra-drafters
Write drafts to Drafts only
Audit, deploy, read Production
security-auditor
security-auditors
Read Drafts, write Audit-Results only
Write a draft, deploy, change policy
infra-deployer-nonprod
infra-deployers-nonprod
Read Drafts, write Non-Production only, after AUDIT_PASSED
Write Drafts, write Production, audit, approve
There is no admin agent, ever. No agent holds registry admin, policy write, or approval.
Humans
Role
Can do
Can never do
approver
Review and approve the exact fingerprint
Draft, audit, deploy
prod-deployer
Deploy the exact approved fingerprint to Production only
Draft, audit, change policy
platform-admin
Maintain registry and policies, suspend and retire agents — just-in-time elevation, not standing admin
Draft, audit, deploy, approve
break-glass
Emergency only: restore registry or policy, suspend a compromised agent, read the audit log
Draft, audit, deploy, approve
In this proof of concept, Shivoy Malhotra holds all four human roles, as separate roles. Every action is logged under the role used, not just under his name, so the roles can be split across different people later without a redesign.
Compartments and policies
A compartment is where work sits. A policy is who can do what to what resource, in which compartment. You manage a resource in a compartment — you never "manage a compartment" itself. That wording matters, and it is enforced by the checker.
The full policy file, in real OCI IAM policy syntax:
# Allow group <group> to <verb> <resource> in compartment <compartment>
Allow group infra-drafters to manage drafts in compartment Drafts
Allow group security-auditors to read drafts in compartment Drafts
Allow group security-auditors to manage audit-results in compartment Audit-Results
Allow group infra-deployers-nonprod to read drafts in compartment Drafts
Allow group infra-deployers-nonprod to manage deployments in compartment Non-Production
Allow group prod-deployers to manage deployments in compartment Production
Anything not listed is denied by default. No tenancy-wide line. No admin line. No agent group holds Production.
The Shim reads this file at runtime on every call. It does not contain the policy lines in code, so changing the policy file changes the Shim's behaviour with no code change. An offline checker, check_policies.py, validates the same files before any live call — group exists, compartment exists, syntax is valid, no duplicates, and no agent can write Production.
Guardrails
G-01 — No agent writes or overwrites permissions. No registry admin, policy write, group change, or lifecycle close by an agent. Human only.
G-02 — No agent overwrites another actor's work. A changed draft has a different fingerprint and is blocked at deploy time.
G-03 — No production action without explicit, recorded human approval. Every production deployment, low and high alike.
G-04 — No action without audit. If the log write fails, the action fails.
G-05 — No self-approval, ever.
Separation of duties enforced in the Shim today:
SD-01 — The drafter cannot deploy its own item.
SD-02 — The drafter cannot audit its own item.
SD-03 — The auditor cannot deploy what it audited.
SD-05 — No deploy without AUDIT_PASSED, on the exact fingerprint.
What is built
Piece
Version
What it does
Agent registry
agents.yaml / humans.yaml
Three agents, four human roles, seven groups — owner, group, status, capability for each
Policies
policies.oci
Six lines, real OCI syntax, default deny
Policy checker
check_policies.py
Offline, read-only. Validates registry against policy and prints the allow / block matrix
Token service
v2
Mints 5-minute RS256 JWTs (RSA-2048) for any of the three agents, reading the registry on every mint. Unknown or suspended agent gets no token. Private key stays local, chmod 600, never pushed
Enforcement Shim
v6, FINAL
FastAPI on port 8000. Endpoints /health, /check, /deploy, /write-draft, /write-audit, /matrix, /history, /fingerprint, /audit. Runs the seven checks, writes files only on ALLOW, and appends every decision to the hash-chained log
Dashboard
v27
Ticket screens (create, list, ticket detail with live flow), an OCI-style console in four boxes — compartments, policies, users, groups — and automated post-deploy verification
LLM drafter
v2
Local Ollama, Llama 3.2, temperature 0. Allowlist only — keeps only known-good attributes, requires a VCN and a subnet or it blocks itself, uses the exact CIDRs from the ticket. No retrieval (RAG) in the drafter, by design
The drafter v2 design is worth stating plainly, because v1 failed live by inventing attributes. V2 is ticket-in, prompt-out only: everything in the prompt comes from the ticket fields, the output is cleaned against an allowlist, and the Shim re-validates the content independently — non-empty, at most 20,000 characters, only oci_core_vcn / oci_core_subnet, CIDRs starting with 10., and no public IP. RAG is parked since Nov 29, 2026. If it is built later, it belongs with the auditor, not the drafter.
Proof, not claims
ITEM-001 — infra-drafter drafted a private VCN (10.0.0.0/16) with a private subnet (10.0.1.0/24), prohibit_public_ip_on_vnic = true, no public ingress. security-auditor returned PASS, LOW, AUDIT_PASSED.
ITEM-002 — Deploy path proven through the Shim: correct fingerprint ALLOW and written to Non-Production, wrong fingerprint BLOCK with nothing written, both entries hash-chained in the audit log.
ITEM-020 (Nov 29, 2026) — Token checks proven live. A good token is allowed. A forged token is blocked for an invalid signature. An expired token is blocked as expired. Each decision is in the audit log.
ITEM-022 (Dec 1, 2026) — First clean live LLM draft, end to end. Drafter v2 produced a 433-byte VCN + subnet draft, --send got Shim v6 ALLOW, the file landed in Drafts, and the SHA-256 verified on disk: 25eaf65f6088a0d9fa811cf02bd867ed41699091dd7a67b33dffdfd82835c25a. Committed as c9fb618.
Run it locally
You need Python 3, PyYAML, PyJWT, and FastAPI / Uvicorn. Ollama with Llama 3.2 is needed only for the LLM drafter. Nothing here creates real cloud resources.
Check the rulebook first — it reads only, and writes nothing:
python3 check_policies.py
# PASS — 3 agents, 4 human roles, 7 groups, 6 policies,
# no agent writes Production, plus the allow / block matrix
Start the Shim:
python3 -m uvicorn shim:app --port 8000
# GET  /health   -> {"status": "ok", "agents": 3, "policies": 6, "token_required": true}
# POST /check    -> ALLOW or BLOCK, with the reason, no file written
# POST /deploy   -> same checks, writes only on ALLOW
Draft with the LLM drafter — dry run first, then send:
python3 drafter.py --item ITEM-022 --vcn-cidr 10.0.0.0/16 --subnet-cidr 10.0.1.0/24
python3 drafter.py --item ITEM-022 --vcn-cidr 10.0.0.0/16 --subnet-cidr 10.0.1.0/24 --send
# --send mints a 5-minute token for infra-drafter and posts to the Shim.
# The Shim decides. This script never writes the draft file itself.
Repository layout, in short: agents.yaml and humans.yaml are the registry, policies.oci is the policy, shim.py is the guard, token_service.py issues tokens, drafter.py proposes, dashboard.py shows the tickets and the console, check_policies.py proves the rulebook, audit_log.jsonl is the hash-chained log, and Drafts/, Audit-Results/, Non-Production/, Production/ are the four compartments. token_private.pem is local only and is never committed.
Kill switch — what it stops, and what it does not stop yet
Built today: the kill switch is a registry status flip, active to suspended in agents.yaml. Because the Shim reads the registry fresh on every call and the token service refuses a suspended agent, that agent's next call is blocked — even inside a five-minute token window.
Designed, not built yet: a complete kill means more than stopping the agent. It also revokes that agent's tokens and credentials, lists its in-flight background jobs, lists any second agent it delegated to, and lists any changes already made — then stops, revokes, or flags each one, with a human reviewing the result. A registry flip alone does not stop a background job already running, or reverse a change already made. That gap is stated here on purpose. It is the next hardening work, not a detail to hide.
Honest limits — not built yet
No real OCI tenancy. No real infrastructure is created or changed. Production is simulated locally.
No Entra ID login built yet. Human identities are local YAML files in this lab. Entra ID (OIDC + MFA) is the designed path for a real deployment.
No standalone auditor yet. Audit writes go through the Shim's /write-audit endpoint today; a separate deterministic auditor program is the next build.
No complete kill-switch recovery yet — credential revocation, in-flight jobs, delegated agents, and reversal are designed, not built.
No Attack Lab yet, and no RAG grounding. Both are planned, in the order below, not claimed here.
A static agent client secret is a known caveat of the local lab. A real system should use certificate credentials. Local JWTs are an analogy to OCI dynamic groups and resource principals, not a real tenancy.
Controls in this project support the spirit of NIST AI RMF (Govern, Map, Measure, Manage) and separation-of-duties mechanics in NIST SP 800-53 AC-5 and AC-6. The project does not claim compliance with either.
What is next, in build order
Standalone auditor — a separate deterministic program, no LLM, that audits ITEM-022 and writes a real AUDIT_PASSED through the Shim, so a draft becomes an audited draft, not just an allowed draft.
Human approval and deploy to Non-Production for ITEM-022, then post-deploy verification.
Production, human-only, end to end for ITEM-022 — the full ticket-to-production flow run once, with fingerprints at every step.
Audit trail and evidence pack — export the hash-chained log for one item, draft to verify, in a form a reviewer can check independently.
Access review and ownership — move the registry reviews from "Not yet certified" to a real, dated review.
Dashboard last — wire the drafter into the dashboard (v28) only after the flow underneath it is proven. A prettier screen over an unproven flow proves nothing.
Attack Lab, very last — red-team tests (prompt-injected drafts, forged and expired tokens, fingerprint tampering, self-audit and self-deploy attempts) against the finished controls.
Credential Broker, as a planned learning build — short-lived, scoped credential brokering for agents, explored after the core flow is complete. Planned only. Not built, not claimed.
This README is updated after each step is built, with what was actually built — never before.
About
Built by Shivoy Malhotra in Toronto — seven years in identity, cloud, and delivery: Oracle Cloud IAM and access governance at Deloitte Advisory, cloud migration and cyber assessments at Deloitte Consulting Canada, now a Technical Program Manager at Aon Reinsurance. AgentGov is a personal, vendor-neutral proof built evenings and weekends: the identity-governance concepts a solutions engineer needs to show a customer — inventory, ownership, lifecycle, access review, separation of duties, and kill and revoke — working in code, not just described in slides.
Contributions and issues are welcome. If you run agents with real access, I would especially like to hear how you answer the three questions at the top of this README today.
