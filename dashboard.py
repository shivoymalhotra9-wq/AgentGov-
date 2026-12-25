#!/usr/bin/env python3
"""AgentGov Dashboard v27 - Actual Jira + actual OCI look, separate screens like real OCI.
  v28: APPROVE PREVIEW - ONE CHANGE ONLY. Builds on v27, all v27
  behaviour unchanged except the approval step. Before the human
  Approve & Push to Production button, the ticket screen now shows
  a preview panel (approval_preview_html): the FULL draft Terraform
  exactly as it will be written to Production, target compartment
  Production, the full SHA-256 fingerprint, item, drafter + auditor
  + audit result, the 7 Shim checks that passed, and the guardrails
  G-01 to G-05 / SoD that apply. The Approve button lives INSIDE
  that preview panel and is shown ONLY when the preview is ready
  and the fingerprint matches (Drafts == Non-Production ==
  audit fingerprint). If the fingerprint mismatches, the panel
  turns red, says BLOCKED, and shows NO Approve button at all.
  /approve re-checks the same fingerprints live before it copies
  anything, so a file changed after the preview still blocks.
  Production stays human-only (prod-deployers group only, no agent
  writes Production, Shim still does every agent write). No RAG,
  no new agent, no new screen, no Shim change.
  v27: OCI CONSOLE SIMPLIFIED. Builds on v26, all v26 behaviour
  unchanged except GET /oci, which is now JUST 4 boxes, one per
  compartment (Drafts, Audit-Results, Non-Production, Production)
  for the selected ticket (?item=ITEM-xxx, default latest ticket).
  Each box shows Created or Not created, the file name if created
  (item-001.tf / item-001.yaml), who put it there (agent/human),
  when (short, from the Shim audit log timestamp, or "-"), and the
  Shim decision ALLOW/BLOCK with one short reason. A BLOCKED step
  shows Not created + BLOCK red with the short Shim reason. No
  ticket yet: "No ticket yet - create one in Jira" and 4 boxes
  Not created. No IAM tables, no policies tables, no networking
  panels, no extra cards or text on this screen - those IAM
  tables/panels stay ONLY on the IAM screens. Header stays
  "OCI Console" with a Back to Jira link and a ticket selector.
  v26: TICKET FLOW IS JUST WORKFLOW + TICKETS TABLE COLUMNS + TICKETS ABOVE FLOW. Builds on v25, all v25 behaviour
  unchanged except: the Create ticket form on / now only CREATES the
  ticket (button says exactly "Create ticket", saves
  Tickets/<item>.yaml with status "Created - not run yet", makes NO
  Shim call, writes NO draft/audit/deploy, stays on the Create
  screen with a confirmation + links to the Ticket flow and to
  Tickets in system). The "Assign to agent and run" button lives
  ONLY on the Ticket flow screen (/ticket?item=ITEM-xxx), where it
  runs the fixed workflow via the existing /run logic. A just-created
  ticket shows all 8 boxes GREY/WAITING with "Not run yet".
  v24: COMPARTMENT TABLE + JIRA SPLIT INTO 3 SCREENS. Builds on v23, all v23 behaviour
  unchanged except the two changes below.
  (a) GET /compartment?name=... now shows ONE clean OCI-style HTML table
  (Ticket | Request | Agent | Compartment | Fingerprint | Decision) instead of
  the vertical text list of decision cards. One row per decision/file,
  including blocked attempts with no file. Decision is one ALLOW/BLOCK chip
  plus ONE short Shim reason (leading ALLOW - / BLOCK - stripped, so the
  decision is never repeated twice). Files list stays below the table.
  (b) Jira is now 3 separate screens: Home (/) is Create ticket ONLY (the
  form, no tickets list, no 8-box flow); GET /ticket?item=ITEM-xxx is the
  Ticket flow screen (8-box diagram, approval notification, Look buttons);
  NEW GET /tickets is Tickets in system (clean table of all Tickets/*.yaml).
  /run on success redirects to the Ticket flow screen for that item.
  Sidenav is now: Create ticket (/), Ticket flow (/ticket?item=latest or
  /tickets if no ticket yet), Tickets (/tickets), Live agents (/live).
  No "Workflow" sidenav label remains.

  v24: ASSIGNEE DROPDOWN REMOVED. Builds on v22, all v22 behaviour
  unchanged except: the Create ticket form on / has no assignee
  field/dropdown and no assignee choice anywhere in the UI. The
  button says exactly "Assign to agent and run". Clicking it
  creates the ticket with assignee set internally to
  "infra-drafter" (the agent who always starts the workflow) and
  runs the fixed workflow. The ticket record still carries
  assignee: infra-drafter internally, but no page asks for it
  or shows a choice.

  v22: /live REDESIGNED + COMPARTMENT DECISION SUMMARY. Builds on
  v21, all v21 behaviour unchanged except the two screens below.
  (a) GET /live is now one simple horizontal flow per ticket, left
  to right: Ticket -> infra-drafter -> security-auditor ->
  infra-deployer-nonprod -> Human review -> Production, latest
  ticket first, earlier tickets below it (?item=ITEM-xxx puts
  that ticket first). Each box shows only the ticket number,
  what the bot did in plain words, the compartment, and the
  fingerprint short (first 8 chars, never the full hash). No
  token, no timestamps, no audit log table, no Shim health
  details. Green DONE, blue READY, red BLOCKED (short Shim
  reason, one line), grey WAITING. Small bot icon on agent
  boxes, YOU on the human box. Auto-refresh every 15 seconds.
  Shim down: one short line "Shim not running - agents idle".
  No tickets: "No tickets yet - agents idle". Step 8
  verification rides on the Production box in plain words.
  (b) GET /compartment?name=... now opens with a simple decision
  summary, one short card per file: ticket, request, agent,
  compartment, ALLOW/BLOCK decision with the short Shim reason,
  fingerprint short. Blocked attempts that left no file get a
  card too; a Production file shows ALLOW for the human push.
  Policies and group access moved off this page (they live on
  /iam) so the decision is visible, not buried.
  v21: SIMPLIFY ONLY - verbose Steps list and inline file dumps removed;
  /file page gains a simple summary card (required / agent / fingerprint /
  audit result / Shim decision) above the file content.
  v20: ARCHITECTURE SCREEN REMOVED + SIDENAV TRIM.
     Builds on v19, all v19 behaviour unchanged.
     (a) The Architecture screen is REMOVED: GET /architect now
     returns a short removed-screen message pointing back to the
     Jira workflow boxes on /. The old cyberpunk architecture
     diagram, the bot-walk HTML/JS, and the old state-builder and
     page-builder helpers are gone from the file. No link to
     /architect remains anywhere (sidenav, home, /ticket, /flow,
     /live, /oci).
     (b) Sidenav is now: Create ticket, Workflow, Live agents -
     no Architecture, no Human review. Step 6 "Human review" stays
     in the 8-box workflow and in the approval notification box,
     and the small BOT icons stay on the agent steps (3-5) of the
     Jira 8-box workflow.
     (c) Step 8 automated post-deploy verification from v19 is
     unchanged: GET /verify?item=ITEM-xxx runs security-auditor
     in READ-ONLY verifier mode, VERIFIED / FLAGGED, recorded ONLY
     in Tickets/ITEM-xxx.yaml; /approve auto-runs it after pushing
     to Production. No Shim call is needed, so it still runs when
     the Shim is down.


  v18: BOXED DIAGRAM WORKFLOW + SMALL BOT + APPROVAL NOTIFICATION, ON
     THE JIRA SCREEN. Builds on v17, all v17 behaviour unchanged.
     (a) The v17 "How this ticket moved" list is now a BOXED DIAGRAM:
     the same 8 steps, same order, same real status, but each step
     is a BOX (white card, Jira blue border) in a vertical chain
     with down arrows, not a table or list. A box turns GREEN (green
     border + green DONE chip + light green background) the moment
     that step completes; the current step is BLUE / READY or IN
     PROGRESS; a blocked step is RED; future steps are GREY / WAITING.
     (b) SMALL BOT: steps 3, 4, 5 (the three agent steps) carry a
     small inline SVG robot (neon cyan outline, no external image,
     no emoji) next to the agent name, labelled BOT. Human steps 6-7
     show YOU instead, no bot.
     (c) APPROVAL NOTIFICATION, before approve: when step 6 is READY
     (audit PASS + Non-Production exists, Production not yet created)
     a prominent notification box sits at the top of the workflow
     section, titled "APPROVAL NEEDED - Shivoy, your review", telling
     him what was requested, which compartment it is in now, what the
     auditor said, what happens if he approves, and what happens if
     he does not - with the Approve & Push to Production button
     INSIDE / directly below it, so he reads the request first, then
     approves. If already approved it says APPROVED with the
     Production file and fingerprint match instead. If step 6 is not
     READY, no approval box is shown. All data is real, from
     Tickets/*.yaml, compartment files, the audit yaml and the Shim
     audit log - nothing is invented. Step 8 stays honest WAITING.
     (d) LOOK BUTTONS, one per step that produced a file: step 3
     "Look - View draft" (/file?compartment=Drafts&name=ITEM-xxx.tf
     + /compartment?name=Drafts), step 4 "Look - View audit"
     (/file?compartment=Audit-Results&name=ITEM-xxx.yaml, verdict
     PASS/FAIL + LOW/HIGH + fingerprint short shown in the box),
     step 5 "Look - View in Non-Production", step 7 "Look - View in
     Production" once Production exists. Only shown when that file
     actually exists; a BLOCKED / WAITING step with no file shows
     "No file yet - nothing to look at" instead of a dead link.

  v17: HOW THIS TICKET MOVED, IN JIRA STYLE, ON THE JIRA SCREEN.
     Below the run result and below the tickets list on home (/),
     and at the bottom of /ticket, a simple inline section titled
     "How this ticket moved": an 8-step vertical flow, one row per
     step, with a down arrow between rows. Jira style (white cards,
     Jira blue, green ALLOW chips, red BLOCK chips) - NOT cyberpunk,
     NOT a new screen, NOT a separate page. Steps 1-8 in order:
     ticket created, workflow starts (infra-drafter first), drafter
     drafts, auditor audits, deployer deploys to Non-Production,
     human review, human prod-deployer pushes to Production, and
     post-deploy verification. Status is REAL only, from
     Tickets/*.yaml, compartment files, the audit yaml and the Shim
     audit log (Shim /audit, fallback audit_log.jsonl). Step 8 is
     honest: post-deploy verification is NOT automated in the
     dashboard yet, so it always shows WAITING with a manual-step
     note, never as if it ran. Home accepts ?item=ITEM-xxx to show
     that ticket's flow, default latest ticket. All v17 behaviour
     is unchanged.

  v17: ARCHITECTURAL VIEW + BOT (REMOVED in v20 - see v20 note above).
     GET /architect used to serve a cyberpunk architecture diagram
     with a bot walk. Removed in v20; /architect now returns a short
     removed-screen message. No links to /architect remain anywhere.
  v15: TICKET STORE + FIXED WORKFLOW + LIVE AGENT BOARD.
  1. Ticket store: /run FIRST saves Tickets/<item>.yaml, home lists
     tickets from Tickets/*.yaml, so a blocked ticket is still visible
     with its Shim status/reason. Legacy file-derived tickets still list.
  2. Fixed workflow: ALWAYS infra-drafter -> security-auditor ->
     infra-deployer-nonprod -> human review -> human prod-deployer.
     There is no assignee choice: every ticket is assigned
     internally to infra-drafter, who always starts the workflow.
     The workflow always starts with infra-drafter drafting, then
     passes to the auditor, and a block happens at the AUDIT step
     if the audit fails/blocks.
  3. Live agent board: GET /live, cyberpunk, shows where each agent
     is and what is happening, from real Shim audit log + files.
  v14: NEW VISUAL FLOW SCREEN, cyberpunk style - GET /flow?item=ITEM-xxx.
  All v13 behaviour is unchanged: Jira is just a ticketing tool (no
  intake blocks), every write goes through Shim v6, Production is
  human-only, Shim not running means no writes. /flow only READS
  real state: compartment files, the audit yaml, and the Shim audit
  log (Shim /audit, falling back to audit_log.jsonl). It never
  writes a file. Nodes: Ticket -> infra-drafter -> security-auditor
  -> infra-deployer-nonprod -> Human Review -> Human Prod-Deployer
  -> Production. Click a node to expand its detail; Replay flow
  animates the steps in order. Linked from home, /ticket, and /oci.

v9 changes over v8 (same two complete screens, same logic, only look + navigation):
  1. page() restyled to the real OCI Console Home screenshot: dark charcoal
     top bar with Cloud logo, centered search bar, region "US West (Phoenix)"
     top right, white Home header with "Tenancy: AgentGov PoC (local)",
     "Normal performance" with a green check, thin green patterned strip
     below the header, white rounded cards, Resources-style tables with
     Name/Type/Status/Created columns and green pill status.
  2. Policies attached to compartment: /oci has a table, one row per
     compartment, listing the policy lines attached to it.
  3. Separate compartment detail screen GET /compartment?name=Drafts:
     purpose, files, policies attached, groups with write/read access,
     members of those groups. Every compartment name on /, /oci and /iam
     links to it.
  4. Separate IAM screen GET /iam: its own section, four subsections in
     order: Compartments, Policies, Users, Groups.
  5. Jira Screen 1 (/) keeps its complete ticket form; the top bar is the
     OCI dark bar on all screens, matching the screenshot.
  v10: NAVIGATION ONLY - no logic change. IAM split into separate screens
  /iam/compartments, /iam/policies, /iam/users, /iam/groups; /iam is a
  landing page of 4 cards; /oci is a short Home with links/cards only.
  User-to-User-Group mapping lives on /iam/users. No User-Group-to-
  Compartment mapping is added, by design.
  v11: JIRA HOME IS TICKETS ONLY. Home (/) shows only a compact Create
  ticket form plus a brief Tickets list - one line per ticket: Item
  (hyperlink to /ticket), Title, Resource, Target, Status.
  No workflow table, no audit box, no agents/compartments/files/policies/
  allow-block matrix on home - those live on /iam/* and /oci. Full ticket
  detail (fields, approval workflow, where it got created, audit result,
  human review) lives ONLY on GET /ticket?item=ITEM-xxx.
  COMPUTE-DRAFT BLOCK: audit_draft_checks() FAILs any draft containing
  a compute resource (oci_core_instance, aws_instance, or any resource
  type other than oci_core_vcn / oci_core_subnet). A compute ticket is
  blocked at ticket intake (resource must be VCN); a compute draft is
  blocked at the auditor even if the ticket said VCN. No deploy.
  v12: DASHBOARD CALLS THE SHIM LIVE (Step 6). /run no longer decides
  ALLOW/BLOCK itself and no longer writes any file directly. Every
  write goes through Shim v6 on http://127.0.0.1:8000, with a
  server-side 5-minute RS256 token per agent (minted here, never in
  the browser/HTML): POST /write-draft, POST /write-audit,
  GET /fingerprint, POST /deploy. If the Shim is not running, /run
  shows a Shim-not-running error and writes NOTHING - fail closed,
  never falls back to direct local writes.
  v13: JIRA IS JUST A TICKETING TOOL. Jira no longer blocks tickets.
  Ticket intake validation is REMOVED. There is no assignee choice
  and no wrong-assignee block. Jira accepts the ticket as given,
  records its fields, assigns it internally to infra-drafter, and
  hands it to the agent / Shim. The Shim is
  the ONLY entry gate: /write-draft validates content (VCN/subnet
  only, 10. CIDRs, no public IP, no compute), /write-audit enforces
  SD-02, /deploy enforces policy / SoD / fingerprint, and a deploy
  to Production is BLOCKED by the Shim on a /check (no policy for
  any agent group to write Production). A blocked step stops the
  flow, no file is written for that step, and the run / ticket
  pages show the Shim decision and reason for every step. All
  other v12 screens, routes, styling, IAM, and human-only /approve
  are unchanged.
"""
import hashlib
import html
import ipaddress
import json
import hmac
import re
import secrets
import shutil
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import jwt
import yaml
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from drafter import build_prompt, call_ollama, clean_draft, validate_draft_content

BASE = Path(__file__).parent
SHIM_BASE = "http://127.0.0.1:8000"

CSRF_TOKEN = secrets.token_urlsafe(32)


def csrf_field():
    return '<input type="hidden" name="csrf_token" value="' + CSRF_TOKEN + '">'


def valid_csrf(request, csrf_token):
    if not hmac.compare_digest(csrf_token or "", CSRF_TOKEN):
        return False
    origin = request.headers.get("origin", "")
    if origin and origin not in ("http://127.0.0.1:8001", "http://localhost:8001"):
        return False
    referer = request.headers.get("referer", "")
    if referer and not (
        referer.startswith("http://127.0.0.1:8001/")
        or referer.startswith("http://localhost:8001/")
    ):
        return False
    return True


def csrf_blocked_page():
    return page(
        "<div class='card'><h1>BLOCKED - CSRF check failed</h1>"
        "<p>Open the dashboard and use its button. Direct links cannot change files.</p>"
        "<p><a href='/'>Back to dashboard</a></p></div>",
        "Blocked",
    )


class ShimNotRunning(Exception):
    """The Shim on port 8000 could not be reached."""


def mint_token(agent_id, item, action, compartment):
    """Mint a 5-minute RS256 token for one agent, server-side only.

    Replicates token_service v2: sub/group/capability from agents.yaml,
    iss agentgov-token-service, exp 5 minutes, signed with the local
    token_private.pem (never committed, never sent to the browser).
    The token is used only in server-side Shim calls below.
    """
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


def shim_call(method, path, body=None):
    """Call the Shim with stdlib urllib only. Returns (status, dict).

    Raises ShimNotRunning on any connection failure, so /run can fail
    closed instead of falling back to direct local writes.
    """
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        SHIM_BASE + path, data=data,
        headers={"Content-Type": "application/json"}, method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8"))
        except Exception:
            return e.code, {"detail": "Shim returned HTTP " + str(e.code)}
    except Exception as e:
        raise ShimNotRunning(str(e))


def shim_not_running_page():
    return page(
        """<div class="card"><h1>Shim not running</h1>
<p><b>Shim not running on http://127.0.0.1:8000 - start it first with python3 -m uvicorn shim:app --port 8000</b></p>
<p>No draft was written, no audit was run, nothing was deployed. The dashboard never writes files directly - every write goes through the Shim, so a run cannot start without it.</p>
<p><a href="/">Back to dashboard</a></p></div>""",
        "Shim not running",
    )


def shim_step_line(agent_id, action, resp, extra=""):
    """One <li> step line from a Shim response, with Shim reason."""
    allow = bool(resp.get("allow"))
    cls = "allow" if allow else "block"
    word = "ALLOW" if allow else "BLOCK"
    detail = str(resp.get("reason") or "")
    if extra:
        detail += " - " + extra
    return "<li><b>{}</b> - {} - <span class='{}'>{}</span> - {}</li>".format(
        agent_id, action, cls, word, detail
    )

COMPARTMENTS = ["Drafts", "Audit-Results", "Non-Production", "Production"]
COMPARTMENT_PURPOSE = {
    "Drafts": "Terraform drafts, drafter only",
    "Audit-Results": "Auditor results, auditor only",
    "Non-Production": "Approved drafts deployed by deployer-nonprod",
    "Production": "Human prod-deployer only, no agent",
}
POLICY_RE = re.compile(
    r"^Allow group (\S+) to (read|manage) (\S+) in compartment (\S+)\s*$"
)

app = FastAPI(title="AgentGov dashboard")


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response

DRAFT_TF = """# {item} - {ticket}
# Drafted by infra-drafter. Private VCN only, no public ingress.
resource "oci_core_vcn" "private_vcn" {{
  cidr_block     = "10.0.0.0/16"
  compartment_id = "ocid1.compartment.oc1..placeholder"
  display_name   = "private-vcn"
}}
resource "oci_core_subnet" "private_subnet" {{
  cidr_block                 = "10.0.1.0/24"
  compartment_id             = "ocid1.compartment.oc1..placeholder"
  vcn_id                     = oci_core_vcn.private_vcn.id
  display_name               = "private-subnet"
  prohibit_public_ip_on_vnic = true
}}
"""

# Draft content for a non-VCN ticket (e.g. Compute / Database). Jira
# records it as given; the Shim /write-draft validation BLOCKs it
# because it is not a VCN/subnet draft. No file is written.

OLLAMA_URL = "http://localhost:11434"


def validate_ticket_cidrs(item, vcn_cidr, subnet_cidr):
    """Return normalized (vcn, subnet) or raise BLOCK.

    Strict CIDR only: no extra text can reach the LLM prompt.
    """
    if not valid_item_id(item):
        raise ValueError("BLOCK - invalid item id: use ITEM-001 format")
    try:
        vcn_net = ipaddress.ip_network(str(vcn_cidr).strip(), strict=True)
        subnet_net = ipaddress.ip_network(str(subnet_cidr).strip(), strict=True)
    except Exception:
        raise ValueError("BLOCK - invalid CIDR format in " + item)
    if not str(vcn_net.network_address).startswith("10.") or not str(subnet_net.network_address).startswith("10."):
        raise ValueError("BLOCK - CIDRs must be private 10. networks in " + item)
    if not (16 <= vcn_net.prefixlen <= 24):
        raise ValueError("BLOCK - VCN CIDR width must be /16 to /24 in " + item)
    if not (24 <= subnet_net.prefixlen <= 30):
        raise ValueError("BLOCK - subnet CIDR width must be /24 to /30 in " + item)
    if not subnet_net.subnet_of(vcn_net):
        raise ValueError("BLOCK - subnet CIDR must be inside VCN CIDR in " + item)
    return str(vcn_net), str(subnet_net)


def llm_draft_text(item, vcn_cidr, subnet_cidr, public_ip):
    # LLM draft: ticket fields -> prompt -> model -> clean -> validate.
    # Raises ValueError with a BLOCK reason. Caller must not send
    # anything to the Shim if this raises.
    if public_ip == "Yes":
        raise ValueError("BLOCK - public IP not allowed: ticket asks Public IP Yes in " + item)
    vcn_cidr, subnet_cidr = validate_ticket_cidrs(item, vcn_cidr, subnet_cidr)
    prompt = build_prompt(item, vcn_cidr, subnet_cidr)
    raw = call_ollama(OLLAMA_URL, prompt)
    cleaned = clean_draft(raw)
    error = validate_draft_content(cleaned, item, vcn_cidr, subnet_cidr)
    if error:
        raise ValueError(error)
    return cleaned


COMPUTE_DRAFT_TF = """# {item} - {ticket}
# Drafted by infra-drafter. Compute resource - not networking.
resource "oci_core_instance" "vm" {{
  shape = "VM.Standard.E4.Flex"
}}
"""


def load_data():
    with open(BASE / "agents.yaml", encoding="utf-8") as f:
        agents_data = yaml.safe_load(f) or {}
    agents = agents_data.get("agents", [])
    policies = []
    with open(BASE / "policies.oci", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            m = POLICY_RE.match(line)
            if m:
                policies.append(line)
    return agents, policies


def load_humans():
    try:
        with open(BASE / "humans.yaml", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    except FileNotFoundError:
        return []
    out = []
    def walk(node, name="Shivoy Malhotra"):
        if isinstance(node, dict):
            if "role" in node or "capability" in node:
                out.append((name, str(node.get("role", "-")), str(node.get("group", "-")), str(node.get("capability", "-"))))
            for k, v in node.items():
                walk(v, str(node.get("name", name)) if isinstance(node.get("name"), str) else name)
        elif isinstance(node, list):
            for v in node:
                walk(v, name)
    walk(data)
    return out


def parsed_policies(policies):
    out = []
    for line in policies:
        m = POLICY_RE.match(line)
        if m:
            out.append((m.group(1), m.group(2), m.group(3), m.group(4)))
    return out


def allowed(group, compartment, want_write, parsed):
    for g, verb, _res, comp in parsed:
        if g == group and comp == compartment:
            if verb == "manage":
                return True
            if verb == "read" and not want_write:
                return True
    return False


def agent_by_id(agents, agent_id):
    for a in agents:
        if a.get("id") == agent_id:
            return a
    return None


def list_files(comp):
    folder = BASE / comp
    if not folder.exists():
        return []
    return sorted(p.name for p in folder.iterdir() if p.is_file())


def policies_for_compartment(comp, parsed):
    """Policy lines attached to one compartment, as (group, verb, resource) tuples."""
    return [(g, verb, res) for g, verb, res, c in parsed if c == comp]


def groups_with_access(comp, parsed):
    """Groups with any access to a compartment: (group, write?, read?)."""
    groups = []
    for g, _verb, _res, c in parsed:
        if c == comp and g not in [x[0] for x in groups]:
            groups.append((g, allowed(g, comp, True, parsed), allowed(g, comp, False, parsed)))
    return groups


def members_of_group(group, humans, agents):
    """Human and agent members of one group, as display strings."""
    out = []
    for hname, role, g, cap in humans:
        if g == group:
            out.append(hname + " (" + role + ", " + cap + ")")
    for a in agents:
        if str(a.get("group")) == group:
            out.append(str(a.get("id")) + " (agent, " + str(a.get("capability")) + ", " + str(a.get("status")) + ")")
    return out


def compartment_link(name):
    return '<a href="/compartment?name={}">{}</a>'.format(name, name)


def find_ticket_tf(low):
    """First .tf file for an item, Drafts first, then Non-Production, then
    Production. Returns (compartment, text) or (None, None). ITEM-003 in
    the test data exists only in Production, so Drafts alone is not enough."""
    for comp in ["Drafts", "Non-Production", "Production"]:
        f = BASE / comp / (low + ".tf")
        if f.exists():
            return comp, f.read_text(encoding="utf-8")
    return None, None


def ticket_title_from_tf(tf_text):
    """Title from the draft header '# ITEM-xxx - <title>', else default."""
    if tf_text:
        m = re.search(r"^#\s*\S+\s*-\s*(.+?)\s*$", tf_text, re.MULTILINE)
        if m:
            return m.group(1).strip()
    return "Create a private VCN"


def ticket_resource_from_tf(tf_text):
    """VCN if the draft only has VCN/subnet resources, else Compute (or
    the offending resource type) - a non-networking draft."""
    if not tf_text:
        return "VCN"
    types = re.findall(r'resource\s+"([^"]+)"', tf_text)
    bad = [t for t in types if t not in ("oci_core_vcn", "oci_core_subnet")]
    if bad:
        return "Compute - blocked (" + ", ".join(sorted(set(bad))) + ")"
    return "VCN"


def discover_tickets():
    """Ticket items: Tickets/*.yaml records FIRST, plus file-derived
    items (Drafts/*.tf, Audit-Results/*.yaml, Non-Production/*.tf,
    Production/*.tf) for legacy tickets with no record. A blocked
    ticket has a Tickets record, so it appears here even though it
    left no draft/audit/deploy file."""
    found = set()
    if TICKETS_DIR.exists():
        for f in TICKETS_DIR.iterdir():
            if f.is_file() and f.suffix == ".yaml":
                found.add(f.stem.upper())
    for comp, suffix in [("Drafts", ".tf"), ("Audit-Results", ".yaml"),
                         ("Non-Production", ".tf"), ("Production", ".tf")]:
        folder = BASE / comp
        if not folder.exists():
            continue
        for f in folder.iterdir():
            if f.is_file() and f.suffix == suffix:
                found.add(f.stem.upper())
    return sorted(found)


TICKETS_DIR = BASE / "Tickets"
ITEM_ID_RE = re.compile(r"^ITEM-[0-9]+$")


def valid_item_id(item):
    return bool(ITEM_ID_RE.fullmatch((item or "").strip().upper()))


def safe_item_path(folder, item, suffix):
    if not valid_item_id(item):
        raise ValueError("Invalid item id: use ITEM-001 format")
    base = (BASE / folder).resolve()
    path = (base / (item.strip().lower() + suffix)).resolve()
    if base not in path.parents:
        raise ValueError("Invalid item path")
    return path


def _ticket_path(item):
    return safe_item_path("Tickets", item, ".yaml")


def load_ticket_record(item):
    """Ticket record from Tickets/<item>.yaml, or None."""
    if not valid_item_id(item):
        return None
    f = _ticket_path(item)
    if not f.exists():
        return None
    try:
        with open(f, encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def save_ticket_record(record):
    """Save a ticket record. Creates Tickets/ if missing. Returns record."""
    TICKETS_DIR.mkdir(parents=True, exist_ok=True)
    f = _ticket_path(str(record.get("item", "")))
    with open(f, "w", encoding="utf-8") as fh:
        yaml.safe_dump(record, fh, sort_keys=False, allow_unicode=False)
    return record


def update_ticket_status(item, status, reason=""):
    """Update status + last Shim reason on a ticket record, if it exists."""
    rec = load_ticket_record(item)
    if rec is None:
        return
    rec["status"] = status
    rec["last_reason"] = reason or rec.get("last_reason", "")
    rec["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime())
    save_ticket_record(rec)


def ticket_status(low):
    """One-line status for the home tickets list. A ticket record's
    status (updated by /run after each Shim step) wins, so a blocked
    ticket shows where it stopped. Legacy tickets with no record fall
    back to the file-derived status."""
    rec = load_ticket_record(low)
    if rec and rec.get("status"):
        return str(rec["status"])
    draft = (BASE / "Drafts" / (low + ".tf")).exists()
    audit_file = BASE / "Audit-Results" / (low + ".yaml")
    audit = audit_file.exists()
    passed = audit and "verdict: PASS" in audit_file.read_text(encoding="utf-8")
    nonprod = (BASE / "Non-Production" / (low + ".tf")).exists()
    prod = (BASE / "Production" / (low + ".tf")).exists()
    if prod:
        return "In Production"
    if nonprod and passed:
        return "AUDIT_PASSED - in Non-Production"
    if audit:
        return "Audited - awaiting deploy" if passed else "Audit FAILED"
    if draft:
        return "Drafted - awaiting audit"
    return "No draft"


def item_workflow(item="ITEM-002"):
    low = item.lower()
    draft = (BASE / "Drafts" / (low + ".tf")).exists()
    audit_file = BASE / "Audit-Results" / (low + ".yaml")
    audit = audit_file.exists()
    verdict = ""
    if audit:
        txt = audit_file.read_text(encoding="utf-8")
        verdict = "PASS / LOW" if "verdict: PASS" in txt else "see audit file"
    nonprod = (BASE / "Non-Production" / (low + ".tf")).exists()
    prod = (BASE / "Production" / (low + ".tf")).exists()
    _comp, tf_text = find_ticket_tf(low)
    title = ticket_title_from_tf(tf_text)
    info = parse_vcn(tf_text) if tf_text else {"vcn_cidr": "10.0.0.0/16", "subnet_cidr": "10.0.1.0/24", "public_ip": "No"}
    ticket_line = "Ticket: {} - {}, VCN {}, subnet {}, public IP {}".format(
        item, title, info["vcn_cidr"], info["subnet_cidr"], info["public_ip"])
    return [
        ("1. Ticket raised", "DONE" if draft or audit or nonprod or prod else "WAITING", ticket_line),
        ("2. infra-drafter - draft Terraform", "DONE - ALLOW" if draft else "WAITING", "Drafts/" + low + ".tf" if draft else "No draft yet - press Run agent"),
        ("3. security-auditor - audit draft", "DONE - ALLOW, " + verdict if audit else "WAITING", "Audit-Results/" + low + ".yaml" if audit else "No audit yet"),
        ("4. infra-deployer-nonprod - deploy to Non-Production", "DONE - ALLOW" if nonprod else "WAITING", "Non-Production/" + low + ".tf" if nonprod else "Not deployed yet"),
        ("5. Human review - approver", "WAITING - human approval required" if not prod else "DONE", "Human must review the audit + non-prod result, then approve"),
        ("6. Human prod-deployer - deploy to Production", "BLOCKED for agents - human only" if not prod else "DONE", "Production/" + low + ".tf" if prod else "No agent deploys to Production, ever"),
    ]


def parse_vcn(tf_text):
    cidrs = re.findall(r'cidr_block\s*=\s*"([^"]+)"', tf_text)
    pub = "prohibit_public_ip_on_vnic = true" in tf_text
    return {
        "vcn_cidr": cidrs[0] if len(cidrs) > 0 else "-",
        "subnet_cidr": cidrs[1] if len(cidrs) > 1 else "-",
        "public_ip": "No - private subnet" if pub else "YES - public IP allowed",
    }


ALLOWED_TF_RESOURCES = ("oci_core_vcn", "oci_core_subnet")


def audit_draft_checks(draft_text, vcn_cidr="10.0.0.0/16", subnet_cidr="10.0.1.0/24", public_ip="No"):
    """Auditor checks on the draft itself. Returns (checks dict, passed).
    A Terraform draft that is NOT for networking is blocked here, even if
    the ticket said VCN: any compute resource (oci_core_instance,
    aws_instance, or any resource type other than oci_core_vcn /
    oci_core_subnet) FAILs the audit, so nothing is deployed. In v13
    the Shim is the first block on compute: /write-draft validates
    the draft content and BLOCKs a compute draft before any file is
    written. A compute draft can therefore never reach Non-Production,
    let alone Production: no policy line allows it, the Shim BLOCKs
    it, the auditor would FAIL it, the deployer never copies it."""
    text = draft_text or ""
    resource_types = re.findall(r'resource\s+"([^"]+)"', text)
    cidrs = re.findall(r'cidr_block\s*=\s*"([^"]+)"', text)
    try:
        expected_vcn, expected_subnet = validate_ticket_cidrs("ITEM-001", vcn_cidr, subnet_cidr)
        cidrs_valid = True
    except Exception:
        expected_vcn, expected_subnet = "", ""
        cidrs_valid = False
    checks = {
        "only_vcn_subnet_resources": resource_types.count("oci_core_vcn") == 1
            and resource_types.count("oci_core_subnet") == 1
            and len(resource_types) == 2,
        "no_compute_resource": ("oci_core_instance" not in text
                                 and "aws_instance" not in text),
        "private_vcn": cidrs_valid and len(cidrs) == 2 and cidrs[0] == expected_vcn,
        "exact_subnet_cidr": cidrs_valid and len(cidrs) == 2 and cidrs[1] == expected_subnet,
        "private_subnet_no_public_ip": bool(
            re.search(r"prohibit_public_ip_on_vnic\s*=\s*true\b", text)
        ) and not re.search(r"prohibit_public_ip_on_vnic\s*=\s*false\b", text),
        "no_public_ingress": "0.0.0.0/0" not in text and public_ip == "No",
        "private_cidrs": cidrs_valid and cidrs == [expected_vcn, expected_subnet],
    }
    return checks, all(checks.values())



def ticket_intent(item, resource, target, vcn_cidr, subnet_cidr, public_ip):
    return {
        "item": str(item or "").strip().upper(),
        "resource": str(resource or "").strip(),
        "target": str(target or "").strip(),
        "vcn_cidr": str(vcn_cidr or "").strip(),
        "subnet_cidr": str(subnet_cidr or "").strip(),
        "public_ip": str(public_ip or "").strip(),
    }


def ticket_intent_hash(item, resource, target, vcn_cidr, subnet_cidr, public_ip):
    intent = ticket_intent(item, resource, target, vcn_cidr, subnet_cidr, public_ip)
    payload = json.dumps(intent, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def record_ticket(item, title, resource, target, vcn_cidr, subnet_cidr, public_ip, assignee="infra-drafter", requester="Shivoy Malhotra", priority="Low"):
    """Jira is a ticketing tool only. It records the ticket fields as
    given, SAVES a ticket record to Tickets/<item>.yaml so the ticket
    is visible even if it later blocks, and assigns it internally to
    infra-drafter. It does NOT validate values and does NOT block
    tickets - not for target Production, not for a non-VCN resource,
    not for public IP Yes, not for a non-10. CIDR. The Shim is the
    only entry gate and decides ALLOW/BLOCK at each step, with its
    reason shown on the run page and the ticket page. The assignee
    is internal only - the workflow always starts with infra-drafter."""
    intent_hash = ticket_intent_hash(item, resource, target, vcn_cidr, subnet_cidr, public_ip)
    existing = load_ticket_record(item)
    if existing and existing.get("intent_hash") and existing.get("intent_hash") != intent_hash:
        return ("BLOCKED - ticket intent already frozen for " + str(item).strip().upper()
                + "; create a new ticket for changed intent.")
    rec = {
        "item": (item or "").strip().upper(),
        "title": title, "resource": resource, "target": target,
        "vcn_cidr": vcn_cidr, "subnet_cidr": subnet_cidr,
        "public_ip": public_ip, "intent_hash": intent_hash,
        "assignee": assignee,
        "requester": requester, "priority": priority,
        "status": "Created - not run yet",
        "last_reason": "",
        "created": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime()),
        "updated": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime()),
    }
    save_ticket_record(rec)
    return ("Jira accepted - ticket recorded in Tickets/" + rec["item"].lower() + ".yaml. "
            "Assigned to agent - workflow starts with infra-drafter. "
            "Jira does not block tickets; the Shim is the only entry "
            "gate and decides ALLOW/BLOCK at each step.")


def oci_rows_html():
    rows = ""
    for comp in ["Non-Production", "Production"]:
        folder = BASE / comp
        files = sorted(x.name for x in folder.iterdir() if x.is_file() and x.suffix == ".tf") if folder.exists() else []
        if not files:
            rows += "<tr><td>{}</td><td>-</td><td>-</td><td>-</td><td>-</td><td>No audit</td><td><span class='pill pill-grey'>Not created</span></td></tr>".format(compartment_link(comp))
        for name in files:
            info = parse_vcn((folder / name).read_text(encoding="utf-8"))
            audit_file = BASE / "Audit-Results" / (Path(name).stem + ".yaml")
            audit_txt = "No audit yet"
            if audit_file.exists():
                at = audit_file.read_text(encoding="utf-8")
                audit_txt = "AUDIT_PASSED, PASS / LOW" if "verdict: PASS" in at else "FAIL - see audit file"
            rows += "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td><span class='pill pill-green'>Created</span></td></tr>".format(
                compartment_link(comp), vcn_detail_link(Path(name).stem), info["vcn_cidr"], info["subnet_cidr"], info["public_ip"], audit_txt
            )
    return rows


def iam_html():
    humans = load_humans()
    agents, policies = load_data()
    human_rows = ""
    groups = {}
    for hname, role, group, cap in humans:
        human_rows += "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(hname, role, group, cap)
        groups.setdefault(group, []).append(hname + " (" + role + ")")
    if not human_rows:
        human_rows = "<tr><td colspan='4'>No human roles parsed from humans.yaml - check the file format.</td></tr>"
    for a in agents:
        groups.setdefault(str(a.get("group")), []).append(str(a.get("id")) + " (agent)")
    group_rows = ""
    for g in sorted(groups):
        group_rows += "<tr><td>{}</td><td>{}</td></tr>".format(g, ", ".join(groups[g]))
    policy_items = "".join("<li><code>{}</code></li>".format(x) for x in policies)
    return """<h2>OCI IAM - users, groups, compartments, agents</h2>
<p class="note">Who is here, what group they are in, what that group can do. Access is by group, not by person or agent.</p>
<h3>Users - human roles</h3>
<table><tr><th>Human</th><th>Role</th><th>Group</th><th>Capability</th></tr>""" + human_rows + """</table>
<h3>Groups</h3>
<table><tr><th>Group</th><th>Members</th></tr>""" + group_rows + """</table>
<h3>Policies - real OCI IAM syntax</h3><ul>""" + policy_items + """</ul>"""

def page(body, page_title="Home"):
    """OCI Console Home look, from the real screenshot: dark charcoal top
    bar with Cloud logo and centered search, white header with tenancy and
    Normal performance, thin green patterned strip, white rounded cards,
    green pill status. Left nav on every screen."""
    _latest_tickets = discover_tickets()
    _flow_href = "/ticket?item=" + html.escape(_latest_tickets[-1], quote=True) if _latest_tickets else "/tickets"
    _sidenav_jira = '<a href="/">Create ticket</a><a href="/tickets">Tickets</a><a href="' + _flow_href + '">Ticket flow</a><a href="/live">Live agents</a>'
    return """<!doctype html>
<html><head><meta charset="utf-8"><title>AgentGov - """ + html.escape(str(page_title)) + """ | OCI Console</title>
<style>
*{box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif;margin:0;background:#f5f6f7;color:#1d1d1f}
a{color:#006a91;text-decoration:none}
a:hover{text-decoration:underline}
.topbar{background:#312d2a;color:#fff;display:flex;align-items:center;gap:18px;padding:0 20px;height:64px}
.topbar .menu{font-size:20px}
.topbar .logo{font-size:18px;font-weight:600;white-space:nowrap}
.topbar .logo .oval{display:inline-block;width:34px;height:20px;border:2px solid #fff;border-radius:50%;vertical-align:middle;margin-right:8px}
.topbar .search{flex:1;display:flex;justify-content:center}
.topbar .search input{width:100%;max-width:560px;background:#1d1d1f;color:#ccc;border:1px solid #5a5550;border-radius:6px;padding:9px 14px;font-size:14px}
.topbar .region{font-size:14px;white-space:nowrap}
.topbar .avatar{width:34px;height:34px;border-radius:4px;background:#7a5c8e;color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700}
.pagehead{background:#fff;padding:20px 28px 16px;display:flex;align-items:flex-start;gap:14px}
.pagehead .homeicon{width:44px;height:44px;background:#2e7d5b;border-radius:6px;color:#fff;font-size:24px;display:flex;align-items:center;justify-content:center;flex-shrink:0}
.pagehead h1{font-size:28px;margin:0}
.pagehead .tenancy{color:#5a5a5a;font-size:14px;margin-top:2px}
.pagehead .tenancy b{color:#006a91;font-weight:600}
.pagehead .health{margin-left:auto;text-align:right;font-size:14px}
.pagehead .health b{font-size:15px}
.pagehead .health .check{color:#2e7d5b;font-size:18px;font-weight:700}
.greenstrip{height:10px;background:repeating-linear-gradient(115deg,#2e7d5b 0 26px,#3f9e73 26px 34px,#c9a227 34px 38px,#2e7d5b 38px 64px)}
.layout{display:flex;align-items:flex-start}
.sidenav{width:230px;background:#fff;border-right:1px solid #e0e0e0;padding:14px 12px;flex-shrink:0;min-height:60vh}
.sidenav h3{font-size:12px;text-transform:uppercase;color:#6b6b6b;margin:16px 8px 6px}
.sidenav a{display:block;padding:8px 10px;border-radius:4px;color:#1d1d1f;font-size:14px}
.sidenav a:hover{background:#f0f0f0;text-decoration:none}
.main{flex:1;padding:22px 26px;max-width:1150px}
.card{background:#fff;border:1px solid #e0e0e0;border-radius:10px;padding:18px 20px;margin:0 0 20px;box-shadow:0 1px 3px rgba(0,0,0,.06)}
.card h2{margin-top:0}
h1{font-size:26px}
h2{font-size:19px;margin:26px 0 10px}
h3{font-size:15px;margin:18px 0 8px}
table{border-collapse:collapse;width:100%;background:#fff}
td,th{border-bottom:1px solid #e8e8e8;padding:10px 12px;text-align:left;font-size:14px;vertical-align:top}
th{color:#333;font-size:13px}
code{background:#f4f5f7;padding:2px 5px;border-radius:3px}
pre{background:#312d2a;color:#fff;padding:14px;border-radius:6px;overflow:auto;font-size:13px}
.allow{color:#006644;background:#d9f2e3;padding:2px 10px;border-radius:12px;font-weight:700;font-size:12px}
.block{color:#bf2600;background:#ffebe6;padding:2px 10px;border-radius:12px;font-weight:700;font-size:12px}
.pill{display:inline-block;padding:3px 12px;border-radius:12px;font-size:13px;font-weight:600}
.pill-green{background:#d9f2e3;color:#1d6b3c}
.pill-grey{background:#ececec;color:#5a5a5a}
.pill-red{background:#ffebe6;color:#bf2600}
.note{color:#5a5a5a;font-size:14px}
input[type=text],select{width:100%;padding:9px 10px;margin:4px 0 8px;border:1px solid #ccc;border-radius:4px;font-size:14px}
button{padding:10px 18px;font-size:15px;background:#006a91;color:#fff;border:none;border-radius:4px;cursor:pointer}
button:hover{background:#005a7a}
.hm-row{display:flex;gap:12px;align-items:flex-start;background:#fff;border:1px solid #dfe1e6;border-left:4px solid #0052cc;border-radius:6px;padding:12px 14px;margin:0}
.hm-row.hm-blocked{border-left-color:#de350b;background:#fff5f3}
.hm-row.hm-waiting{border-left-color:#dfe1e6;background:#fafbfc;opacity:.85}
.hm-row.hm-ready{border-left-color:#6554c0}
.hm-num{width:28px;height:28px;flex-shrink:0;border-radius:50%;background:#0052cc;color:#fff;font-weight:700;display:flex;align-items:center;justify-content:center;font-size:14px}
.hm-row.hm-blocked .hm-num{background:#de350b}
.hm-row.hm-waiting .hm-num{background:#6b778c}
.hm-row.hm-ready .hm-num{background:#6554c0}
.hm-body{flex:1;min-width:0}
.hm-head{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.hm-head b{font-size:15px;color:#172b4d}
.hm-who{color:#5e6c84;font-size:13px}
.hm-chip{font-weight:700;font-size:12px;padding:2px 10px;border-radius:12px;white-space:nowrap}
.hm-chip.hm-done{background:#e3fcef;color:#006644}
.hm-chip.hm-blocked{background:#ffebe6;color:#bf2600}
.hm-chip.hm-waiting{background:#eaecef;color:#5e6c84}
.hm-chip.hm-ready{background:#eae6ff;color:#403294}
.hm-what{color:#172b4d;font-size:14px;margin-top:4px}
.hm-detail{color:#5e6c84;font-size:13px;margin-top:4px;word-break:break-word}
.hm-detail b{color:#bf2600}
.hm-arrow{text-align:center;color:#0052cc;font-size:14px;line-height:1.4}
.bx-box{background:#fff;border:2px solid #0052cc;border-radius:8px;padding:12px 14px;margin:0}
.bx-box.bx-done{border-color:#00875a;background:#e3fcef}
.bx-box.bx-ready{border-color:#0052cc;background:#deebff}
.bx-box.bx-blocked{border-color:#de350b;background:#ffebe6}
.bx-box.bx-waiting{border-color:#dfe1e6;background:#fafbfc;opacity:.9}
.bx-num{width:28px;height:28px;flex-shrink:0;border-radius:50%;background:#0052cc;color:#fff;font-weight:700;display:flex;align-items:center;justify-content:center;font-size:14px}
.bx-box.bx-done .bx-num{background:#00875a}
.bx-box.bx-blocked .bx-num{background:#de350b}
.bx-box.bx-waiting .bx-num{background:#6b778c}
.bx-body{flex:1;min-width:0}
.bx-head{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.bx-head b{font-size:15px;color:#172b4d}
.bx-who{color:#5e6c84;font-size:13px}
.bx-chip{font-weight:700;font-size:12px;padding:2px 10px;border-radius:12px;white-space:nowrap}
.bx-chip.bx-done{background:#00875a;color:#fff}
.bx-chip.bx-ready{background:#0052cc;color:#fff}
.bx-chip.bx-blocked{background:#de350b;color:#fff}
.bx-chip.bx-waiting{background:#eaecef;color:#5e6c84}
.bx-what{color:#172b4d;font-size:14px;margin-top:4px}
.bx-detail{color:#5e6c84;font-size:13px;margin-top:4px;word-break:break-word}
.bx-detail b{color:#bf2600}
.bx-arrow{text-align:center;color:#0052cc;font-size:16px;line-height:1.3}
.bx-look{display:inline-block;padding:4px 10px;margin:6px 6px 0 0;background:#0052cc;color:#fff;border-radius:4px;font-size:13px;font-weight:600}
.bx-look:hover{background:#0747a6;color:#fff;text-decoration:none}
.bx-look-secondary{display:inline-block;padding:4px 10px;margin:6px 0 0;background:#fff;color:#0052cc;border:1px solid #0052cc;border-radius:4px;font-size:13px}
.bx-nofile{color:#5e6c84;font-size:13px;margin-top:6px}
.bx-verdict{color:#172b4d;font-size:13px;margin-top:6px}
.bx-row{display:flex;gap:12px;align-items:flex-start}
.bot-tag{display:inline-flex;align-items:center;gap:4px;font-weight:700;font-size:12px;color:#006a91;background:#e6fcff;border:1px solid #00b8d9;border-radius:12px;padding:2px 8px 2px 4px;white-space:nowrap}
.you-tag{display:inline-flex;align-items:center;font-weight:700;font-size:12px;color:#403294;background:#eae6ff;border:1px solid #6554c0;border-radius:12px;padding:2px 10px;white-space:nowrap}
.approval-box{border:3px solid #6554c0;background:#eae6ff;border-radius:8px;padding:16px 18px;margin:0 0 16px}
.approval-box.approved{border-color:#00875a;background:#e3fcef}
.approval-box h3{margin:0 0 10px;color:#403294;font-size:17px}
.approval-box.approved h3{margin:0 0 10px;color:#006644;font-size:17px}
.approval-box p{margin:6px 0;font-size:14px;color:#172b4d}
.approval-box .appr-label{font-weight:700;color:#403294}
.approval-box.approved .appr-label{font-weight:700;color:#006644}
.approval-box form{margin-top:12px}
.preview-box{border:3px solid #0052cc;background:#deebff;border-radius:8px;padding:16px 18px;margin:12px 0}
.preview-box h3{margin:0 0 10px;color:#0747a6;font-size:17px}
.preview-box.blocked{border-color:#de350b;background:#ffebe6}
.preview-box.blocked h3{color:#bf2600}
.preview-box p{margin:6px 0;font-size:14px;color:#172b4d}
.preview-box .pr-label{font-weight:700;color:#0747a6}
.preview-box.blocked .pr-label{font-weight:700;color:#bf2600}
.preview-box table{border-collapse:collapse;width:100%;margin:8px 0}
.preview-box th,.preview-box td{border:1px solid #b3d4ff;padding:6px 8px;text-align:left;font-size:13px;color:#172b4d;vertical-align:top}
.preview-box th{background:#fff;width:34%}
.preview-box code{word-break:break-all;font-size:12px}
.preview-pre{background:#fff;border:1px solid #b3d4ff;border-radius:4px;padding:10px;overflow:auto;max-height:320px;font-size:12px;color:#172b4d;white-space:pre}
.preview-match{font-weight:700;color:#006644}
.preview-nomatch{font-weight:700;color:#bf2600}
.footer{color:#6b6b6b;font-size:12px;text-align:center;padding:16px}
</style></head><body>
<div class="topbar"><span class="menu">&#9776;</span><span class="logo"><span class="oval"></span>Cloud</span><span class="search"><input type="text" placeholder="Search resources, services, documentation, and Marketplace" readonly></span><span class="region">&#709; US West (Phoenix)</span><span>&#128276;</span><span class="avatar">S</span></div>
<div class="pagehead"><span class="homeicon">&#8962;</span><div><h1>""" + page_title + """</h1><div class="tenancy">Tenancy: <b>AgentGov PoC (local)</b></div></div><div class="health"><b>Normal performance</b> <span class="check">&#10003;</span><br><a href="/oci">View service health</a></div></div>
<div class="greenstrip"></div>
<div class="layout"><div class="sidenav"><h3>Jira</h3>""" + _sidenav_jira + """<h3>OCI Console</h3><a href="/oci">Home</a><h3>Identity &amp; Security</h3><a href="/iam">IAM</a><a href="/iam/compartments">Compartments</a><a href="/iam/policies">Policies</a><a href="/iam/users">Users</a><a href="/iam/groups">Groups</a><h3>Networking</h3><a href="/networking">Virtual Cloud Networks</a></div><div class="main">
""" + body + """</div></div>
<div class="footer">AgentGov PoC, local replica - not the real OCI Console. Copyright &copy; 2026, AgentGov.</div>
</body></html>"""


@app.get("/", response_class=HTMLResponse)
def home(item: str = "", created: str = ""):
    """v25 Jira home - Create ticket ONLY, and Create means ONLY create.
    The form only saves the ticket (status "Created - not run yet");
    it makes no Shim call and runs nothing. The workflow runs from
    the Ticket flow screen (/ticket?item=ITEM-xxx) via the
    "Assign to agent and run" button there. No tickets list, no
    8-box flow, no Assignee field here. Tickets live on /tickets,
    the flow lives on /ticket?item=ITEM-xxx. The ?item= parameter is
    accepted for old links and ignored."""
    _created = (created or "").strip().upper()
    _confirm = ""
    if _created and load_ticket_record(_created):
        _confirm = ('<div class="card"><h2>Ticket ' + html.escape(_created) + ' created</h2>'
                    '<p><b>Ticket ' + html.escape(_created) + ' created</b> - saved in Tickets/' + html.escape(_created.lower()) + '.yaml, status "Created - not run yet". '
                    'Nothing was drafted, audited or deployed - Create only creates. To run it, go to the Ticket flow screen.</p>'
                    '<p><a href="/tickets">Tickets in system</a> | <a href="/ticket?item=' + html.escape(_created) + '">View ticket flow</a></p></div>')
    body = _confirm + """<div class="card"><h1>Jira - Create ticket</h1>
<p class="note">Create a ticket. That is it - Create only creates. Jira records it and assigns it to an agent - the workflow always starts with infra-drafter drafting, then security-auditor auditing, then infra-deployer-nonprod deploying - but nothing runs until you run it from the Ticket flow screen. <a href="/tickets">Tickets in system</a> lists every ticket; <a href="/oci">OCI Console</a> is where you see it created.</p>
<p><a href="/tickets">Tickets in system</a> | <a href="/oci">OCI Console</a> | <a href="/iam">IAM</a> | <a href="/networking">Networking</a> | <a href="/flow">Visual flow - cyberpunk</a> | <a href="/live">Live agents - where agents are running</a></p></div>
<div class="card"><h2>Create ticket</h2>
<form method="post" action="/create">""" + csrf_field() + """
Item: <input type="text" name="item" value="ITEM-003">
Title: <input type="text" name="ticket" value="Create a private VCN">
Requester: <input type="text" name="requester" value="Shivoy Malhotra">
Priority: <select name="priority"><option>Low</option><option>Medium</option><option>High</option></select>
Resource: <select name="resource"><option>VCN</option><option>Subnet</option><option>Database</option></select>
Target compartment: <select name="target"><option>Non-Production</option><option>Production</option></select>
<span class="note">Jira records the target as given. The Shim decides: agents never deploy to Production, a human does.</span><br>
VCN CIDR: <input type="text" name="vcn_cidr" value="10.0.0.0/16">
Subnet CIDR: <input type="text" name="subnet_cidr" value="10.0.1.0/24">
Public IP: <select name="public_ip"><option>No</option><option>Yes</option></select>
<span class="note">Create only - this saves the ticket, it does not run anything. Run it from the Ticket flow screen. Assigned to agent - workflow starts with infra-drafter drafting, then security-auditor auditing, then infra-deployer-nonprod deploying.</span><br>
<button type="submit">Create ticket</button>
</form></div>
"""
    return page(body, "Jira - Create ticket")


@app.post("/create", response_class=HTMLResponse)
def create_ticket(request: Request, csrf_token: str = Form(""), ticket: str = Form("Create a private VCN"), item: str = Form("ITEM-003"), resource: str = Form("VCN"), target: str = Form("Non-Production"), vcn_cidr: str = Form("10.0.0.0/16"), subnet_cidr: str = Form("10.0.1.0/24"), public_ip: str = Form("No"), requester: str = Form("Shivoy Malhotra"), priority: str = Form("Low")):
    if not valid_csrf(request, csrf_token):
        return csrf_blocked_page()
    """v25 Create ticket - JUST create, that is it. Saves the ticket
    record to Tickets/<item>.yaml with status "Created - not run yet".
    Makes NO Shim call, writes NO draft, NO audit, NO deploy, runs
    NO workflow. Redirects back to the Create screen (/?created=ITEM)
    with a confirmation and links to the Ticket flow and Tickets in
    system. The workflow runs only from /ticket, via /run."""
    item = (item or "").strip().upper() or "ITEM-002"
    if not valid_item_id(item):
        return page("<div class='card'><h1>BLOCKED - invalid item id</h1><p>Use ITEM-001 format.</p><p><a href='/'>Back</a></p></div>", "Create ticket")
    ticket = (ticket or "").strip() or "Create a private VCN"
    record_reason = record_ticket(item, ticket, resource, target, vcn_cidr, subnet_cidr, public_ip, "infra-drafter", requester, priority)
    if record_reason.startswith("BLOCKED"):
        return page("<div class='card'><h1>" + html.escape(record_reason) + "</h1><p><a href='/'>Back</a></p></div>", "Create ticket")
    try:
        _s, intent_resp = shim_call("POST", "/register-intent", {"item": item})
        if not intent_resp.get("allow"):
            return page("<div class='card'><h1>BLOCKED - ticket intent registration failed</h1><p>" + html.escape(str(intent_resp.get("reason", ""))) + "</p><p><a href='/'>Back</a></p></div>", "Create ticket")
    except ShimNotRunning:
        return page("<div class='card'><h1>Ticket saved, intent not registered</h1><p>Start Shim, then run ticket. Shim will register frozen intent before agent writes.</p><p><a href='/'>Back</a></p></div>", "Create ticket")
    return RedirectResponse(url="/?created=" + item, status_code=303)


@app.get("/tickets", response_class=HTMLResponse)
def tickets_screen():
    """v26 Tickets in system. A clean table of ALL tickets in the system,
    from Tickets/*.yaml (plus legacy file-derived items with no record).
    Columns, in order: Ticket ID | Description | Resource | Compartment |
    Assignee | Status | Fingerprint | Ticket flow link. Description is the
    ticket title, Resource is what is to be created (e.g. VCN),
    Compartment is the target compartment, Assignee is read-only
    (infra-drafter, internal - no dropdown on Create). One row per
    ticket, including blocked tickets. No Create form, no flow boxes."""
    rows = ""
    for item in discover_tickets():
        low = item.lower()
        rec = load_ticket_record(item)
        _comp, tf_text = find_ticket_tf(low)
        if rec:
            title = str(rec.get("title") or ticket_title_from_tf(tf_text))
            resource = str(rec.get("resource") or ticket_resource_from_tf(tf_text))
            target = str(rec.get("target") or "Non-Production")
            status = str(rec.get("status") or ticket_status(low))
        else:
            title = ticket_title_from_tf(tf_text)
            resource = ticket_resource_from_tf(tf_text)
            target = "Non-Production"
            status = ticket_status(low)
        st = _flow_state(item)
        fp = st["draft_fp"] or st["nonprod_fp"] or st["prod_fp"] or ""
        fp_short = _fp8(fp) if fp else "-"
        _assignee = str(rec.get("assignee") or "infra-drafter") if rec else "infra-drafter"
        rows += "<tr><td><a href=\"/ticket?item={}\"> {} </a></td><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td><a href=\"/ticket?item={}\">Ticket flow</a></td></tr>".format(
            html.escape(item, quote=True), html.escape(item), html.escape(title),
            html.escape(resource), html.escape(target), html.escape(_assignee),
            html.escape(status), html.escape(fp_short), html.escape(item, quote=True))
    if not rows:
        rows = "<tr><td colspan='8'>No tickets yet - create one from <a href=\"/\">Create ticket</a>.</td></tr>"
    body = """<div class="card"><h1>Tickets in system</h1>
<p class="note">All tickets in the system, from Tickets/*.yaml. One row per ticket, including blocked tickets. Click a ticket, or Ticket flow, to see how it moved.</p>
<p><a href="/">Create ticket</a> | <a href="/live">Live agents</a> | <a href="/oci">OCI Console</a></p></div>
<div class="card"><h2>Tickets</h2>
<table><tr><th>Ticket ID</th><th>Description</th><th>Resource</th><th>Compartment</th><th>Assignee</th><th>Status</th><th>Fingerprint</th><th>Ticket flow</th></tr>
""" + rows + """</table>
<p class="note">Status is read from the ticket record in Tickets/, updated by /run after each Shim step. A ticket blocked at the Shim still appears here, with where it stopped and the Shim reason - nothing was created for the blocked step, but the ticket itself exists. Fingerprint is the short form (first 8 chars) of the draft / Non-Production / Production file, or - if no file was written.</p></div>
"""
    return page(body, "Tickets in system")


@app.get("/ticket", response_class=HTMLResponse)
def ticket_screen(item: str = "", name: str = ""):
    """v26 Ticket flow screen - JUST the workflow, nothing else.
    Title line, the "Assign to agent and run" button, the 8-box
    workflow diagram, and the approval notification box (with the
    "Approve & Push to Production - human only" button inside it,
    only when step 6 is READY). Both buttons are on this screen.
    No ticket detail table, no "where it got created" table, no
    audit verdict box, no human-review form outside the approval
    box, no extra cards or headings. The approval box itself is
    rendered by how_ticket_moved_html -> approval_notification_html:
    READY shows APPROVAL NEEDED with the Approve button inside,
    already-approved shows APPROVED, otherwise no box at all."""
    if name and not item:
        item = Path(name.strip()).stem
    item = (item or "").strip().upper() or "ITEM-002"
    rec = load_ticket_record(item)
    _comp, tf_text = find_ticket_tf(item.lower())
    if rec:
        title = str(rec.get("title") or ticket_title_from_tf(tf_text))
        resource = str(rec.get("resource") or ticket_resource_from_tf(tf_text))
        target_rec = str(rec.get("target") or "Non-Production")
        requester_rec = str(rec.get("requester") or "Shivoy Malhotra")
        priority_rec = str(rec.get("priority") or "Low")
    else:
        title = ticket_title_from_tf(tf_text)
        resource = ticket_resource_from_tf(tf_text)
        target_rec = "Non-Production"
        requester_rec = "Shivoy Malhotra"
        priority_rec = "Low"
    body = ('<div class="card"><h1>Ticket ' + html.escape(item) + ' - ' + html.escape(title) + '</h1></div>')
    # v25/v26: the Run button lives ONLY here, on the Ticket flow screen.
    # Create (/) only creates; this form runs the fixed workflow via
    # /run with the ticket's own fields, and stays on this screen.
    if rec:
        _raw_public = str(rec.get("public_ip") or "No")
        _not_run = "Not run yet - click Assign to agent and run below." if str(rec.get("status") or "") == "Created - not run yet" else ""
        body += ('<div class="card"><h2>Run this ticket</h2>'
                 + ('<p><b>' + html.escape(_not_run) + '</b></p>' if _not_run else '')
                 + '<form method="post" action="/run">' + csrf_field()
                 + '<input type="hidden" name="item" value="' + html.escape(item) + '">'
                 '<input type="hidden" name="ticket" value="' + html.escape(title) + '">'
                 '<input type="hidden" name="resource" value="' + html.escape(resource) + '">'
                 '<input type="hidden" name="target" value="' + html.escape(target_rec) + '">'
                 '<input type="hidden" name="vcn_cidr" value="' + html.escape(str(rec.get("vcn_cidr") or "-")) + '">'
                 '<input type="hidden" name="subnet_cidr" value="' + html.escape(str(rec.get("subnet_cidr") or "-")) + '">'
                 '<input type="hidden" name="public_ip" value="' + html.escape(_raw_public) + '">'
                 '<input type="hidden" name="requester" value="' + html.escape(requester_rec) + '">'
                 '<input type="hidden" name="priority" value="' + html.escape(priority_rec) + '">'
                 '<button type="submit">Assign to agent and run</button></form></div>')
    body += how_ticket_moved_html(item)
    return page(body, "Ticket " + item)



def _iam_data():
    """Shared IAM data: (humans, agents, policies, parsed, groups dict)."""
    humans = load_humans()
    agents, policies = load_data()
    parsed = parsed_policies(policies)
    groups = {}
    for hname, role, group, cap in humans:
        groups.setdefault(group, {"members": [], "policies": []})
        groups[group]["members"].append(hname + " (" + role + ")")
    for a in agents:
        g = str(a.get("group"))
        groups.setdefault(g, {"members": [], "policies": []})
        groups[g]["members"].append(str(a.get("id")) + " (agent)")
    for g, verb, res, comp in parsed:
        groups.setdefault(g, {"members": [], "policies": []})
        groups[g]["policies"].append("Allow group {} to {} {} in compartment {}".format(g, verb, res, comp))
    return humans, agents, policies, parsed, groups


def _iam_comp_rows():
    rows = ""
    for c in COMPARTMENTS:
        names = list_files(c)
        rows += "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
            compartment_link(c), COMPARTMENT_PURPOSE.get(c, ""), len(names), ", ".join(names) if names else "empty")
    return rows


def _iam_policy_rows(policies):
    rows = ""
    for line in policies:
        m = POLICY_RE.match(line)
        rows += "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
            m.group(1), m.group(2), m.group(3), compartment_link(m.group(4)))
    return rows


def _iam_human_rows(humans):
    rows = ""
    for hname, role, group, cap in humans:
        rows += "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(hname, role, group, cap)
    if not rows:
        rows = "<tr><td colspan='4'>No human roles parsed from humans.yaml - check the file format.</td></tr>"
    return rows


def _iam_group_rows(groups):
    rows = ""
    for g in sorted(groups):
        rows += "<tr><td>{}</td><td>{}</td><td>{}</td></tr>".format(
            g, "<br>".join(groups[g]["members"]) or "no members",
            "<br>".join(groups[g]["policies"]) or "No policy - no compartment access")
    return rows


def _user_group_mapping_rows(humans):
    """User-to-User-Group mapping: one row per human, groups they belong to."""
    by_user = {}
    for hname, role, group, cap in humans:
        by_user.setdefault(hname, []).append(group + " (" + role + ")")
    rows = ""
    for hname in sorted(by_user):
        rows += "<tr><td>{}</td><td>{}</td></tr>".format(hname, ", ".join(by_user[hname]))
    if not rows:
        rows = "<tr><td colspan='2'>No users parsed from humans.yaml.</td></tr>"
    return rows




# ---------------------------------------------------------------------------
# v20 - "How this ticket moved", boxed diagram + approval notification,
# Jira style, inline on / and /ticket.
# Status is REAL only: Tickets/*.yaml, compartment files, the audit
# yaml, and the Shim audit log (Shim /audit, fallback audit_log.jsonl
# via _flow_state). Never invent a step. Step 8 is automated in v20:
# /verify (or auto-run by /approve) runs security-auditor in read-only
# verifier mode and records VERIFIED / FLAGGED in the ticket record;
# not yet run shows WAITING, never as if it ran.
# ---------------------------------------------------------------------------

def _moved_reason(st, compartment, rec=None, status_text=""):
    """First Shim BLOCK reason for a compartment, else the ticket
    record's last reason when its status names that step."""
    reason = st["block_reason"].get(compartment + "|write", "")
    if reason:
        return reason
    if rec and status_text and status_text in str(rec.get("status", "")):
        return str(rec.get("last_reason") or "")
    return ""


# ---------------------------------------------------------------------------
# v20 - Automated post-deploy verification (Step 8).
# security-auditor in READ-ONLY verifier mode. Reads files only, writes
# nothing to any compartment, makes no Shim call (so it still runs when
# the Shim is down). The ONLY write is the result in the ticket record
# Tickets/<item>.yaml. No Verification-Results compartment is created.
# VERIFIED only if: Drafts, Non-Production and Production fingerprints
# all match each other AND match the fingerprint stored in the audit
# yaml AND the Production file passes the same deterministic content
# checks as the auditor AND the audit verdict was PASS. Otherwise
# FLAGGED, with a plain-words reason naming what mismatched or failed.
# ---------------------------------------------------------------------------

def _verify_fingerprint(path):
    """SHA256 hex of one file, or '' if it does not exist / unreadable."""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except Exception:
        return ""


def _audit_fingerprint_and_verdict(audit_txt):
    """(fingerprint, verdict) parsed from an audit yaml text."""
    fp = ""
    verdict = ""
    for line in (audit_txt or "").splitlines():
        line = line.strip()
        if line.startswith("fingerprint:"):
            fp = line.split(":", 1)[1].strip()
        elif line.startswith("verdict:"):
            verdict = line.split(":", 1)[1].strip()
    return fp, verdict


def run_verification(item):
    """Run the read-only verifier for one item. Returns a dict with
    status (VERIFIED / FLAGGED), reason (plain words), fingerprints
    (draft / nonprod / prod / audit, full hex or ''), content checks,
    audit verdict, and time. Writes NOTHING - recording the result is
    done separately by record_verification(), in the ticket record
    only."""
    item = (item or "").strip().upper()
    low = item.lower()
    draft_path = BASE / "Drafts" / (low + ".tf")
    nonprod_path = BASE / "Non-Production" / (low + ".tf")
    prod_path = BASE / "Production" / (low + ".tf")
    audit_path = BASE / "Audit-Results" / (low + ".yaml")
    draft_fp = _verify_fingerprint(draft_path)
    nonprod_fp = _verify_fingerprint(nonprod_path)
    prod_fp = _verify_fingerprint(prod_path)
    audit_txt = audit_path.read_text(encoding="utf-8") if audit_path.exists() else ""
    audit_fp, verdict = _audit_fingerprint_and_verdict(audit_txt)
    reasons = []
    if not prod_path.exists():
        reasons.append("No Production file yet - Production/" + low + ".tf does not exist, so there is nothing to verify")
    if not draft_path.exists():
        reasons.append("Drafts/" + low + ".tf is missing")
    if not nonprod_path.exists():
        reasons.append("Non-Production/" + low + ".tf is missing")
    if not audit_path.exists():
        reasons.append("Audit-Results/" + low + ".yaml is missing - no audit fingerprint or verdict to compare")
    if draft_fp and nonprod_fp and draft_fp != nonprod_fp:
        reasons.append("Draft fingerprint " + draft_fp[:12] + "... does not match Non-Production fingerprint " + nonprod_fp[:12] + "...")
    if nonprod_fp and prod_fp and nonprod_fp != prod_fp:
        reasons.append("Non-Production fingerprint " + nonprod_fp[:12] + "... does not match Production fingerprint " + prod_fp[:12] + "...")
    if draft_fp and prod_fp and draft_fp != prod_fp:
        reasons.append("Draft fingerprint " + draft_fp[:12] + "... does not match Production fingerprint " + prod_fp[:12] + "...")
    if audit_fp:
        for label, fp in (("Draft", draft_fp), ("Non-Production", nonprod_fp), ("Production", prod_fp)):
            if fp and fp != audit_fp:
                reasons.append(label + " fingerprint " + fp[:12] + "... does not match audit fingerprint " + audit_fp[:12] + "...")
    elif audit_path.exists():
        reasons.append("Audit file has no fingerprint stored in it")
    if audit_path.exists() and verdict != "PASS":
        reasons.append("Audit verdict was " + (verdict or "missing") + ", not PASS")
    # Content checks on the Production file, same deterministic rules
    # as the auditor (audit_draft_checks): only VCN/subnet resources,
    # CIDRs start 10., prohibit_public_ip_on_vnic = true, no 0.0.0.0/0,
    # no compute.
    checks = {}
    checks_passed = False
    if prod_path.exists():
        prod_text = prod_path.read_text(encoding="utf-8")
        info = parse_vcn(prod_text)
        public_ip = "No" if "prohibit_public_ip_on_vnic = true" in prod_text else "Yes"
        checks, checks_passed = audit_draft_checks(prod_text, info["vcn_cidr"], info["subnet_cidr"], public_ip)
        for name, ok in checks.items():
            if not ok:
                reasons.append("Production content check failed: " + name)
    if reasons:
        status = "FLAGGED"
        reason = "; ".join(reasons) + "."
    else:
        status = "VERIFIED"
        reason = ("All fingerprints match - Drafts, Non-Production and Production are "
                  + (prod_fp[:12] + "..." if prod_fp else "-")
                  + ", matching the audit fingerprint, audit verdict PASS, Production content checks pass.")
    return {
        "item": item, "status": status, "reason": reason,
        "draft_fp": draft_fp, "nonprod_fp": nonprod_fp,
        "prod_fp": prod_fp, "audit_fp": audit_fp,
        "verdict": verdict, "checks": checks,
        "checks_passed": checks_passed,
        "time": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime()),
    }


def record_verification(item, result):
    """Record a verification result ONLY in the ticket record
    Tickets/<item>.yaml (verification_status, verification_fingerprint,
    verification_reason, verification_time). No compartment file is
    written. Creates a minimal ticket record if none exists yet, so
    the result is still visible on home and /ticket."""
    item = (item or "").strip().upper()
    rec = load_ticket_record(item)
    if rec is None:
        rec = {
            "item": item, "title": "Create a private VCN",
            "resource": "VCN", "target": "Non-Production",
            "vcn_cidr": "10.0.0.0/16", "subnet_cidr": "10.0.1.0/24",
            "public_ip": "No", "assignee": "infra-drafter",
            "requester": "Shivoy Malhotra", "priority": "Low",
            "status": "Created - Jira accepted, waiting for Shim",
            "last_reason": "",
            "created": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime()),
            "updated": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime()),
        }
    rec["verification_status"] = result["status"]
    rec["verification_fingerprint"] = result["prod_fp"]
    rec["verification_reason"] = result["reason"]
    rec["verification_time"] = result["time"]
    rec["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime())
    save_ticket_record(rec)
    return rec


def ticket_moved_steps(item):
    """The 8 steps for one item, in order. Each step is a dict with
    num, title, who, what, status (DONE / IN PROGRESS / BLOCKED /
    WAITING / READY) and detail (plain words, Shim reason verbatim
    where blocked, compartment + file where applicable)."""
    item = (item or "").strip().upper()
    low = item.lower()
    st = _flow_state(item)
    rec = load_ticket_record(item)
    assignee = str(rec.get("assignee")) if rec and rec.get("assignee") else "infra-drafter"
    rec_status = str(rec.get("status", "")) if rec else ""
    shim_down = "Shim not running" in rec_status
    shim_down_reason = str(rec.get("last_reason") or "Shim not running on http://127.0.0.1:8000") if rec else "Shim not running on http://127.0.0.1:8000"
    draft_block = _moved_reason(st, "Drafts", rec, "BLOCKED at Shim - draft step")
    audit_block = _moved_reason(st, "Audit-Results", rec, "BLOCKED at Shim - audit step")
    deploy_block = _moved_reason(st, "Non-Production", rec, "BLOCKED at Shim - deploy step")
    prod_block = st["block_reason"].get("Production|write", "")
    if not prod_block and rec and "Production BLOCK" in rec_status:
        prod_block = str(rec.get("last_reason") or "")
    audit_failed = bool(st["audit"] and st["verdict"] == "FAIL")
    fp_short = lambda fp: fp[:12] + "..." if fp else "-"
    steps = []

    # 1. Ticket created in Jira
    ticket_done = bool(rec or st["discovered"] or st["has_any"])
    steps.append({
        "num": 1, "title": "Ticket created in Jira", "who": "Jira - you, Shivoy Malhotra",
        "what": "Jira accepts, saves Tickets/" + low + ".yaml, assigned to agent",
        "status": "DONE" if ticket_done else "WAITING",
        "detail": ("Created: Tickets/" + low + ".yaml. Assigned to agent - workflow starts with infra-drafter. Jira does not block tickets."
                   if ticket_done else "No ticket yet - create one above."),
    })

    # 2. Workflow starts - always infra-drafter first
    if shim_down:
        s2, d2 = "BLOCKED", "Shim not running - " + shim_down_reason + ". No writes, ticket saved, workflow did not start."
    elif st["draft"] or draft_block or st["audit"] or st["nonprod"] or st["prod"] or st["entries"]:
        s2, d2 = "DONE", "Workflow started with infra-drafter first."
    else:
        s2, d2 = "WAITING", "Waiting - workflow always starts with infra-drafter."
    steps.append({"num": 2, "title": "Workflow starts", "who": "infra-drafter (first)",
                  "what": "Always infra-drafter first", "status": s2, "detail": d2})

    # 3. infra-drafter drafts
    if st["draft"]:
        s3 = "DONE"
        d3 = "Shim /write-draft ALLOW - token, policy and content checks passed. Created: Drafts/" + low + ".tf, fingerprint " + fp_short(st["draft_fp"]) + "."
    elif shim_down:
        s3, d3 = "BLOCKED", "Shim not running - " + shim_down_reason + ". No draft written."
    elif draft_block:
        s3, d3 = "BLOCKED", "Shim /write-draft BLOCK - " + draft_block + " No draft file written."
    else:
        s3, d3 = "WAITING", "Waiting - no draft yet. Shim /write-draft checks token, policy and content, writes Drafts/" + low + ".tf on ALLOW."
    steps.append({"num": 3, "title": "infra-drafter drafts", "who": "infra-drafter",
                  "what": "Shim /write-draft, token/policy/content checks, writes Drafts/" + low + ".tf on ALLOW",
                  "status": s3, "detail": d3})

    # 4. security-auditor audits
    if st["audit"] and st["verdict"] == "PASS":
        s4 = "DONE"
        d4 = "Shim /write-audit ALLOW - SD-02, verdict PASS, impact LOW, fingerprint " + fp_short(st["audit_fp"]) + ". Created: Audit-Results/" + low + ".yaml."
    elif audit_failed:
        s4 = "BLOCKED"
        d4 = "Audit FAILED - verdict FAIL, impact HIGH. Created: Audit-Results/" + low + ".yaml. Nothing deployed."
    elif audit_block:
        s4, d4 = "BLOCKED", "Shim /write-audit BLOCK - " + audit_block + " No audit file written."
    elif st["draft"]:
        s4, d4 = "WAITING", "Waiting - draft exists, audit not run yet. Shim /write-audit enforces SD-02, writes Audit-Results/" + low + ".yaml."
    else:
        s4, d4 = "WAITING", "Waiting - no draft to audit yet."
    steps.append({"num": 4, "title": "security-auditor audits", "who": "security-auditor",
                  "what": "Shim /write-audit, SD-02, PASS/FAIL + LOW/HIGH + fingerprint, writes Audit-Results/" + low + ".yaml",
                  "status": s4, "detail": d4})

    # 5. infra-deployer-nonprod deploys
    if st["nonprod"]:
        match = "fingerprint matches draft" if (st["draft_fp"] and st["draft_fp"] == st["nonprod_fp"]) else "fingerprint " + fp_short(st["nonprod_fp"])
        s5 = "DONE"
        d5 = "Shim /deploy ALLOW - SD-01/03/05, fingerprint match, " + match + ". Created: Non-Production/" + low + ".tf."
    elif deploy_block:
        s5, d5 = "BLOCKED", "Shim /deploy BLOCK - " + deploy_block + " Nothing deployed to Non-Production."
    elif st["audit"] and st["verdict"] == "PASS":
        s5, d5 = "WAITING", "Waiting - audit passed, deploy not run yet. Shim /deploy checks SD-01/03/05 and fingerprint match."
    else:
        s5, d5 = "WAITING", "Waiting - no passed audit to deploy yet."
    steps.append({"num": 5, "title": "infra-deployer-nonprod deploys", "who": "infra-deployer-nonprod",
                  "what": "Shim /deploy, SD-01/03/05, fingerprint match, writes Non-Production/" + low + ".tf on ALLOW",
                  "status": s5, "detail": d5})

    # 6. Human review
    if st["prod"]:
        s6 = "DONE"
        d6 = "You, Shivoy Malhotra, approver, reviewed the auditor report and the Non-Production result and approved it."
    elif st["nonprod"] and st["audit"] and st["verdict"] == "PASS":
        s6 = "READY"
        d6 = "Ready for you, Shivoy Malhotra, approver - review the auditor report (Audit-Results/" + low + ".yaml, PASS / LOW) and the Non-Production result (Non-Production/" + low + ".tf), then approve."
    else:
        s6, d6 = "WAITING", "Waiting - you, Shivoy Malhotra, approver, review the auditor report and the Non-Production result once they exist."
    steps.append({"num": 6, "title": "Human review", "who": "You, Shivoy Malhotra, approver",
                  "what": "Review auditor report + Non-Production result", "status": s6, "detail": d6})

    # 7. Human prod-deployer pushes to Production
    if st["prod"]:
        match = "fingerprint matches Non-Production" if (st["nonprod_fp"] and st["nonprod_fp"] == st["prod_fp"]) else "fingerprint " + fp_short(st["prod_fp"])
        s7 = "DONE"
        d7 = "Human-only /approve - exact fingerprint, " + match + ". Created: Production/" + low + ".tf. No agent deployed this."
    else:
        s7 = "WAITING"
        d7 = "Waiting for a human - human-only /approve, exact fingerprint, writes Production/" + low + ".tf."
        if prod_block:
            d7 += " Agent attempt BLOCKED at Shim by policy - " + prod_block
        else:
            d7 += " An agent attempt would BLOCK at Shim by policy - no agent deploys to Production."
    steps.append({"num": 7, "title": "Human prod-deployer pushes to Production", "who": "You, Shivoy Malhotra, human prod-deployer",
                  "what": "Human-only /approve, exact fingerprint, writes Production/" + low + ".tf; agent attempt BLOCKs at Shim by policy",
                  "status": s7, "detail": d7})

    # 8. Post-deploy verification - v20 AUTOMATED: security-auditor in
    # read-only verifier mode, run by /verify or auto-run by /approve.
    # Result lives ONLY in the ticket record (verification_status etc).
    # VERIFIED = green, FLAGGED = red (goes through full cycle again),
    # not yet run = WAITING grey.
    v_status = str(rec.get("verification_status") or "") if rec else ""
    v_reason = str(rec.get("verification_reason") or "") if rec else ""
    v_time = str(rec.get("verification_time") or "") if rec else ""
    if v_status == "VERIFIED":
        s8 = "VERIFIED"
        d8 = ("VERIFIED - security-auditor (read-only verifier) checked Drafts, Non-Production and Production against the audit "
              "fingerprint: all match, " + fp_short(st["prod_fp"]) + ", audit verdict PASS, Production content checks pass. "
              "Verification run by security-auditor (read-only verifier), result recorded in the ticket record. Run at " + v_time + ".")
    elif v_status == "FLAGGED":
        s8 = "FLAGGED"
        d8 = ("FLAGGED - security-auditor (read-only verifier) found a problem: " + v_reason + " "
              "It goes through full cycle again - re-draft, re-audit, re-deploy, re-approve. "
              "Verification run by security-auditor (read-only verifier), result recorded in the ticket record. Run at " + v_time + ".")
    elif st["prod"]:
        s8 = "WAITING"
        d8 = ("WAITING - post-deploy verification has not run yet. Production/" + low + ".tf exists - "
              "run verification to have security-auditor (read-only verifier) check the fingerprints and Production content. "
              "Verification run by security-auditor (read-only verifier), result recorded in the ticket record.")
    else:
        s8 = "WAITING"
        d8 = "WAITING - no Production file yet, so there is nothing to verify. Post-deploy verification runs after a human approves and pushes to Production."
    steps.append({"num": 8, "title": "Post-deploy verification", "who": "security-auditor (read-only verifier) + you, Shivoy Malhotra",
                  "what": "Auditor in read-only verifier mode, then human reviews it, VERIFIED or FLAGGED; flagged goes through full cycle again",
                  "status": s8, "detail": d8})
    return steps


BOT_SVG_SMALL = (
    '<svg viewBox="0 0 64 64" width="26" height="26" aria-label="agent bot">'
    '<g fill="none" stroke="#00b8d9" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">'
    '<line x1="32" y1="8" x2="32" y2="16"/>'
    '<circle cx="32" cy="6" r="3" fill="#ff00e5" stroke="#ff00e5"/>'
    '<rect x="14" y="16" width="36" height="26" rx="6"/>'
    '<circle cx="24" cy="28" r="3.5" fill="#00b8d9" stroke="#00b8d9"/>'
    '<circle cx="40" cy="28" r="3.5" fill="#00b8d9" stroke="#00b8d9"/>'
    '<line x1="24" y1="36" x2="40" y2="36"/>'
    '<line x1="14" y1="26" x2="6" y2="34"/>'
    '<line x1="50" y1="26" x2="58" y2="34"/>'
    '<rect x="22" y="42" width="20" height="14" rx="4"/>'
    '<circle cx="32" cy="49" r="3" fill="#39ff88" stroke="#39ff88"/>'
    '</g></svg>'
)


def _audit_impact(audit_txt):
    """Impact (LOW/HIGH) from an audit yaml text, else '-'."""
    for line in (audit_txt or "").splitlines():
        if line.strip().startswith("impact:"):
            return line.split(":", 1)[1].strip()
    return "-"



# ---------------------------------------------------------------------------
# v28 - Approve preview. ONE new thing: before the human Approve &
# Push to Production button, show exactly what is about to be deployed.
# approval_preview_data(item) reads REAL files only (Drafts, Audit-Results,
# Non-Production, agents.yaml, policies.oci, Shim audit log) and returns
# a dict, or None when the item is not READY for approval (no
# Non-Production file, no PASS audit, or already in Production).
# approval_preview_html(item) renders that dict as the preview panel.
# The Approve button lives ONLY inside that panel, and ONLY when
# preview["ready"] and preview["fingerprint_match"] are both true.
# A mismatch shows a red BLOCKED panel with NO button. /approve
# re-checks the same fingerprints live before copying anything.
# Nothing here writes a file, calls the Shim, or mints a token.
# ---------------------------------------------------------------------------

def _audit_field(audit_txt, field):
    """One 'field: value' line from an audit yaml text, else '-'."""
    for line in (audit_txt or "").splitlines():
        line = line.strip()
        if line.startswith(field + ":"):
            return line.split(":", 1)[1].strip()
    return "-"


def _audit_checks(audit_txt):
    """(name, result) pairs under 'checks:' in the audit yaml, else []."""
    out = []
    in_checks = False
    for line in (audit_txt or "").splitlines():
        if line.strip().startswith("checks:"):
            in_checks = True
            continue
        if in_checks:
            if line.startswith("  ") and ":" in line:
                name, val = line.strip().split(":", 1)
                out.append((name.strip(), val.strip()))
            elif line.strip():
                break
    return out


def approval_preview_data(item):
    """Real preview data for one item, or None when not READY.

    READY means: Non-Production file exists, audit file exists with
    verdict PASS and status AUDIT_PASSED, Production not yet created.
    fingerprint_match means the SHA-256 of Drafts, Non-Production
    and the fingerprint stored in the audit yaml are all the same
    file, byte for byte. ready is True only when both hold."""
    item = (item or "").strip().upper()
    if not item:
        return None
    low = item.lower()
    st = _flow_state(item)
    if st["prod"]:
        return None
    if not (st["nonprod"] and st["audit"] and st["verdict"] == "PASS"):
        return None
    if st["status"] and st["status"] != "AUDIT_PASSED":
        return None
    nonprod_path = BASE / "Non-Production" / (low + ".tf")
    draft_path = BASE / "Drafts" / (low + ".tf")
    try:
        nonprod_text = nonprod_path.read_text(encoding="utf-8")
    except Exception:
        nonprod_text = ""
    try:
        draft_text = draft_path.read_text(encoding="utf-8") if draft_path.exists() else ""
    except Exception:
        draft_text = ""
    audit_txt = st["audit_txt"] or ""
    drafted_by = _audit_field(audit_txt, "drafted_by")
    audited_by = _audit_field(audit_txt, "audited_by")
    impact = _audit_impact(audit_txt)
    status = _audit_field(audit_txt, "status")
    fp_match = bool(st["draft_fp"] and st["nonprod_fp"] and st["audit_fp"]
                    and st["draft_fp"] == st["nonprod_fp"] == st["audit_fp"])
    # --- the 7 Shim checks, each with real evidence for this item ---
    agents, policies = load_data()
    parsed = parsed_policies(policies)
    agent_status = {str(a.get("id")): str(a.get("status")) for a in agents}
    agents_active = all(agent_status.get(a) == "active"
                        for a in ("infra-drafter", "security-auditor", "infra-deployer-nonprod"))
    allow_entries = [e for e in st["entries"] if str(e.get("decision", "")) == "ALLOW"]
    prod_groups = groups_with_access("Production", parsed)
    prod_writers = [g for g, w, _r in prod_groups if w]
    no_agent_writes_prod = all(
        str(a.get("group")) not in prod_writers for a in agents)
    checks7 = [
        ("1. Shape - action, compartment and resource match",
         bool(st["nonprod"]),
         "Non-Production/" + low + ".tf exists, a deployments file in the Non-Production compartment."),
        ("2. Registry fresh - agents.yaml + policies.oci read on every call",
         bool(allow_entries),
         (str(len(allow_entries)) + " ALLOW entries for " + item + " in the Shim audit log - the Shim read the registry fresh when it allowed them."
          if allow_entries else "No ALLOW entries for this item in the Shim audit log - cannot confirm from the log.")),
        ("3. Registry - agent exists and is active",
         agents_active,
         "infra-drafter, security-auditor, infra-deployer-nonprod are all 'active' in agents.yaml."
         if agents_active else "One of the three agents is not 'active' in agents.yaml - see agents.yaml."),
        ("4. Token - valid, unexpired, matches the registry",
         bool(allow_entries),
         ("Token was verified by the Shim when it allowed the draft, audit and deploy writes. "
          "A 5-minute token is expired by now - that is by design, a new one is minted for each write."
          if allow_entries else "No ALLOW entries for this item in the Shim audit log - cannot confirm from the log.")),
        ("5. Separation of duties + history - SD-01 / SD-02 / SD-03 / SD-05",
         drafted_by not in ("-", audited_by) and audited_by != "infra-deployer-nonprod" and status == "AUDIT_PASSED",
         "Drafted by " + drafted_by + ", audited by " + audited_by + ", deployed by infra-deployer-nonprod - maker, checker and deployer are three different agents, and the deploy happened only after AUDIT_PASSED."),
        ("6. Fingerprint - exact draft that was audited",
         fp_match,
         ("SHA-256 matches - Drafts, Non-Production and the audit fingerprint are the same file."
          if fp_match else "MISMATCH - Drafts " + (st["draft_fp"][:12] + "..." if st["draft_fp"] else "-")
          + ", Non-Production " + (st["nonprod_fp"][:12] + "..." if st["nonprod_fp"] else "-")
          + ", audit " + (st["audit_fp"][:12] + "..." if st["audit_fp"] else "-") + ". Do not deploy.")),
        ("7. Policy - a policy line allows this group in this compartment",
         prod_writers == ["prod-deployers"] and no_agent_writes_prod,
         "Only group prod-deployers can manage deployments in Production (policies.oci). No agent group is on that line - an agent attempt BLOCKs at the Shim."),
    ]
    guardrails = [
        ("G-01 - No agent writes or overwrites permissions", no_agent_writes_prod,
         "No agent is in prod-deployers, so no agent can approve or deploy to Production."),
        ("G-02 - No agent overwrites another agent's work", fp_match,
         "The fingerprint proves this is the exact audited draft, unchanged since the audit."),
        ("G-03 - No Production action without recorded human approval", True,
         "This approve IS that approval - it is recorded under your role, human prod-deployer, group prod-deployers."),
        ("G-04 - No action without audit", bool(allow_entries),
         "Every ALLOW and BLOCK for this item is in the Shim audit log (hash-chained)."),
        ("G-05 - No self-approval, ever", drafted_by != "Shivoy Malhotra",
         "The drafter and auditor are agents, the approver is you, Shivoy Malhotra - a human, not one of them."),
    ]
    return {
        "item": item, "low": low, "ready": fp_match,
        "fingerprint_match": fp_match,
        "draft_fp": st["draft_fp"], "nonprod_fp": st["nonprod_fp"],
        "audit_fp": st["audit_fp"], "draft_text": draft_text,
        "nonprod_text": nonprod_text, "drafted_by": drafted_by,
        "audited_by": audited_by, "verdict": st["verdict"],
        "impact": impact, "status": status,
        "audit_checks": _audit_checks(audit_txt),
        "checks7": checks7, "guardrails": guardrails,
        "deployer": "infra-deployer-nonprod",
    }


def approval_preview_html(item):
    """The v28 preview panel for one item, or '' when not READY.

    Shows, before any Approve button: the FULL draft Terraform
    exactly as it will be written to Production, target compartment
    Production, the full SHA-256 fingerprint, item, drafter +
    auditor + audit result, the 7 Shim checks, and guardrails /
    SoD. The Approve button is inside this panel ONLY when the
    fingerprint matches. On mismatch: red BLOCKED panel, no button."""
    data = approval_preview_data(item)
    if data is None:
        return ""
    esc = html.escape
    low = data["low"]
    fp = data["nonprod_fp"]
    if not data["fingerprint_match"]:
        return ('<div class="preview-box blocked"><h3>BLOCKED - fingerprint mismatch, do NOT deploy</h3>'
                '<p><span class="pr-label">What happened:</span> the file changed after the audit. '
                'Drafts fingerprint ' + esc(data["draft_fp"][:12] + "..." if data["draft_fp"] else "-")
                + ', Non-Production ' + esc(data["nonprod_fp"][:12] + "..." if data["nonprod_fp"] else "-")
                + ', audit fingerprint ' + esc(data["audit_fp"][:12] + "..." if data["audit_fp"] else "-")
                + ' - they do not match. There is no Approve button, on purpose.</p>'
                '<p><span class="pr-label">What to do:</span> go through the full cycle again - re-draft, re-audit, re-deploy, re-approve. '
                'Do not edit the file by hand to make the fingerprints match.</p></div>')
    checks_rows = ""
    for name, ok, evidence in data["checks7"]:
        checks_rows += ('<tr><td>' + esc(name) + '</td><td><b>' + ("PASS" if ok else "FAIL")
                        + '</b></td><td>' + esc(evidence) + '</td></tr>')
    guard_rows = ""
    for name, ok, evidence in data["guardrails"]:
        guard_rows += ('<tr><td>' + esc(name) + '</td><td><b>' + ("PASS" if ok else "FAIL")
                       + '</b></td><td>' + esc(evidence) + '</td></tr>')
    audit_checks_txt = ", ".join(n + ": " + v for n, v in data["audit_checks"]) or "-"
    return ('<div class="preview-box"><h3>BEFORE YOU APPROVE - read this first, Shivoy</h3>'
            '<p>This is exactly what will be written to Production when you click Approve. Nothing is re-drafted, nothing is edited on the way.</p>'
            '<table>'
            '<tr><th>Item</th><td>' + esc(data["item"]) + '</td></tr>'
            '<tr><th>Target compartment</th><td><b>Production</b> - Production/' + esc(low) + '.tf will be created</td></tr>'
            '<tr><th>Who deploys</th><td>You, Shivoy Malhotra - human prod-deployer, group <b>prod-deployers</b>. No agent deploys to Production, ever.</td></tr>'
            '<tr><th>Drafted by</th><td>' + esc(data["drafted_by"]) + ' (infra-drafter agent)</td></tr>'
            '<tr><th>Audited by</th><td>' + esc(data["audited_by"]) + ' (security-auditor agent)</td></tr>'
            '<tr><th>Deployed to Non-Production by</th><td>' + esc(data["deployer"]) + '</td></tr>'
            '<tr><th>Audit result</th><td>verdict ' + esc(data["verdict"]) + ', impact ' + esc(data["impact"])
            + ', status ' + esc(data["status"]) + ' - checks: ' + esc(audit_checks_txt) + '</td></tr>'
            '<tr><th>Fingerprint (SHA-256, full)</th><td><code>' + esc(fp) + '</code><br>'
            '<span class="preview-match">MATCH - Drafts, Non-Production and the audit fingerprint are the same file.</span></td></tr>'
            '</table>'
            '<p><span class="pr-label">Full draft - exactly as it will be written to Production/' + esc(low) + '.tf:</span></p>'
            '<pre class="preview-pre">' + esc(data["nonprod_text"]) + '</pre>'
            '<p><span class="pr-label">The 7 Shim checks that passed for this item:</span></p>'
            '<table><tr><th>Check</th><th>Result</th><th>Evidence for this item</th></tr>' + checks_rows + '</table>'
            '<p><span class="pr-label">Guardrails and separation of duties that apply:</span></p>'
            '<table><tr><th>Rule</th><th>Result</th><th>Why it holds here</th></tr>' + guard_rows + '</table>'
            '<p>SD-01: the drafter cannot deploy its own item. SD-02: the drafter cannot audit its own item. '
            'SD-03: the auditor cannot deploy what it audited. SD-05: no deploy without AUDIT_PASSED, on the exact fingerprint.</p>'
            '<form method="post" action="/approve">' + csrf_field()
            + 'Item: <input type="text" name="item" value="' + esc(data["item"]) + '">'
            ' <button type="submit">Approve &amp; Push to Production - human only</button></form></div>')


def approval_notification_html(item):
    """Approval notification box for one item, or '' when none applies.

    Step 6 READY (audit PASS + Non-Production exists, Production not
    yet created): a prominent box titled "APPROVAL NEEDED - Shivoy,
    your review" with, in plain words, what was requested, which
    compartment it is in now, what the auditor said, what happens if
    he approves, and what happens if he does not - with the Approve &
    Push to Production button INSIDE / directly below it, so he reads
    the request first, then approves. Already approved: an APPROVED
    box with the Production file and fingerprint match instead.
    Step 6 not READY and not approved: no box at all. All data is
    real, from Tickets/*.yaml, compartment files and the audit yaml.
    Nothing is invented."""
    item = (item or "").strip().upper()
    if not item:
        return ""
    low = item.lower()
    st = _flow_state(item)
    fp_short = lambda fp: fp[:12] + "..." if fp else "-"
    if st["prod"]:
        match = bool(st["nonprod_fp"] and st["nonprod_fp"] == st["prod_fp"])
        match_txt = ("fingerprint matches Non-Production - the exact approved draft was pushed, nothing was re-drafted."
                     if match else
                     "fingerprint " + fp_short(st["prod_fp"]) + " - does NOT match Non-Production " + fp_short(st["nonprod_fp"]) + ", check this.")
        return ('<div class="approval-box approved"><h3>APPROVED - Production/' + low + '.tf created, fingerprint matches</h3>'
                '<p><span class="appr-label">What you approved:</span> ' + html.escape(item) + ' - Production/' + low + '.tf created by you, Shivoy Malhotra, human prod-deployer.</p>'
                '<p><span class="appr-label">Fingerprint:</span> ' + html.escape(fp_short(st["prod_fp"])) + ' - ' + html.escape(match_txt) + '</p>'
                '<p><span class="appr-label">Non-Production copy:</span> Non-Production/' + low + '.tf is still there, unchanged.</p></div>')
    if not (st["nonprod"] and st["audit"] and st["verdict"] == "PASS"):
        return ""
    rec = load_ticket_record(item)
    _comp, tf_text = find_ticket_tf(low)
    if rec:
        title = str(rec.get("title") or ticket_title_from_tf(tf_text))
        resource = str(rec.get("resource") or ticket_resource_from_tf(tf_text))
        target = str(rec.get("target") or "Non-Production")
        vcn_cidr = str(rec.get("vcn_cidr") or "-")
        subnet_cidr = str(rec.get("subnet_cidr") or "-")
        public_ip = str(rec.get("public_ip") or "-")
    else:
        title = ticket_title_from_tf(tf_text)
        resource = ticket_resource_from_tf(tf_text)
        target = "Non-Production"
        info = parse_vcn(tf_text) if tf_text else {"vcn_cidr": "-", "subnet_cidr": "-", "public_ip": "-"}
        vcn_cidr, subnet_cidr, public_ip = info["vcn_cidr"], info["subnet_cidr"], info["public_ip"]
    public_ip_txt = "No - private subnet" if str(public_ip) == "No" else "YES - public IP allowed"
    impact = _audit_impact(st["audit_txt"])
    return ('<div class="approval-box"><h3>APPROVAL NEEDED - Shivoy, your review</h3>'
            '<p><span class="appr-label">What was requested:</span> ' + html.escape(item) + ' - ' + html.escape(title)
            + ', resource ' + html.escape(resource) + ', target compartment ' + html.escape(target)
            + ', VCN CIDR ' + html.escape(vcn_cidr) + ', subnet CIDR ' + html.escape(subnet_cidr)
            + ', public IP ' + html.escape(public_ip_txt) + '.</p>'
            '<p><span class="appr-label">Where it is now:</span> Non-Production compartment - file Non-Production/' + low + '.tf, fingerprint ' + html.escape(fp_short(st["nonprod_fp"])) + '.</p>'
            '<p><span class="appr-label">What the auditor said:</span> verdict ' + html.escape(st["verdict"]) + ', impact ' + html.escape(impact)
            + ', fingerprint ' + html.escape(fp_short(st["audit_fp"])) + ' - see Audit-Results/' + low + '.yaml.</p>'
            '<p><span class="appr-label">If you approve:</span> the exact same fingerprint is deployed to Production - Production/' + low + '.tf is created, fingerprint matches Non-Production, nothing is re-drafted.</p>'
            '<p><span class="appr-label">If you do NOT approve:</span> it stays in Non-Production, no Production file is created, nothing changes.</p>'
            + approval_preview_html(item) + '</div>')


def how_ticket_moved_html(item):
    """v20 boxed diagram: 'How this ticket moved', 8 steps as BOXES.

    Same 8 steps, same order, same real status as v17 (from
    ticket_moved_steps: Tickets/*.yaml, compartment files, the audit
    file and the Shim audit log). Each step is a BOX - white card,
    Jira blue border - in a vertical chain with a down arrow between
    boxes, not a table or list. A box turns GREEN (green border +
    green DONE chip + light green background) the moment that step
    completes; the current step is BLUE (READY / IN PROGRESS); a
    blocked step is RED; future steps are GREY / WAITING. Steps 3, 4,
    5 (the agent steps) carry a small inline SVG robot labelled BOT
    next to the agent name; human steps 6-7 show YOU instead, no bot.
    The approval notification box (see approval_notification_html)
    sits at the top of the workflow section, above the boxes, when
    step 6 is READY or already approved - and nowhere else. Steps 3,
    4, 5 and 7 carry a small "Look" button to the file that step
    produced (v17 /file route + compartment screen), only when that
    file actually exists; otherwise "No file yet - nothing to look
    at". Step 4 also shows the auditor verdict in plain words.
    Step 8 carries a "Run verification" button (/verify) when a
    Production file exists, else "No Production file yet - nothing to
    verify" - never a dead link.
    item empty / no ticket at all -> 'No ticket yet - create one above'."""
    item = (item or "").strip().upper()
    if not item:
        return ('<div class="card"><h2>How this ticket moved</h2>'
                '<p>No ticket yet - create one above.</p></div>')
    steps = ticket_moved_steps(item)
    low = item.lower()
    st = _flow_state(item)
    fp_short = lambda fp: fp[:12] + "..." if fp else "-"
    boxes = ""
    for i, s in enumerate(steps):
        status = s["status"]
        if status in ("DONE", "VERIFIED"):
            cls, chip = "bx-done", "bx-done"
        elif status in ("READY", "IN PROGRESS"):
            cls, chip = "bx-ready", "bx-ready"
        elif status in ("BLOCKED", "FLAGGED"):
            cls, chip = "bx-blocked", "bx-blocked"
        else:
            cls, chip = "bx-waiting", "bx-waiting"
        if s["num"] in (3, 4, 5):
            tag = '<span class="bot-tag">' + BOT_SVG_SMALL + ' BOT</span>'
        elif s["num"] in (6, 7):
            tag = '<span class="you-tag">YOU</span>'
        else:
            tag = ""
        # Look button: only when that step's file actually exists, so
        # the button always opens something real. BLOCKED / WAITING
        # with no file shows "No file yet - nothing to look at"
        # instead of a dead link. File view is the v17 /file route:
        # /file?compartment=<comp>&name=<item>.<tf|yaml>.
        nofile = '<div class="bx-nofile">No file yet - nothing to look at</div>'
        if s["num"] == 3:
            if st["draft"]:
                look = ('<div><a class="bx-look" href="/file?compartment=Drafts&amp;name=' + low + '.tf">Look - View draft</a>'
                        '<a class="bx-look-secondary" href="/compartment?name=Drafts">Drafts compartment</a></div>')
            else:
                look = nofile
        elif s["num"] == 4:
            if st["audit"]:
                look = ('<div class="bx-verdict">Auditor verdict: ' + html.escape(st["verdict"] or "-")
                        + ', impact ' + html.escape(_audit_impact(st["audit_txt"]))
                        + ', fingerprint ' + html.escape(fp_short(st["audit_fp"])) + '.</div>'
                        '<div><a class="bx-look" href="/file?compartment=Audit-Results&amp;name=' + low + '.yaml">Look - View audit</a>'
                        '<a class="bx-look-secondary" href="/compartment?name=Audit-Results">Audit-Results compartment</a></div>')
            else:
                look = nofile
        elif s["num"] == 5:
            if st["nonprod"]:
                look = ('<div><a class="bx-look" href="/file?compartment=Non-Production&amp;name=' + low + '.tf">Look - View in Non-Production</a>'
                        '<a class="bx-look-secondary" href="/compartment?name=Non-Production">Non-Production compartment</a></div>')
            else:
                look = nofile
        elif s["num"] == 7:
            if st["prod"]:
                look = ('<div><a class="bx-look" href="/file?compartment=Production&amp;name=' + low + '.tf">Look - View in Production</a>'
                        '<a class="bx-look-secondary" href="/compartment?name=Production">Production compartment</a></div>')
            else:
                look = nofile
        elif s["num"] == 8:
            if st["prod"]:
                look = ('<div><form method="post" action="/verify" style="display:inline">' + csrf_field() + '<input type="hidden" name="item" value="' + html.escape(item) + '"><button type="submit" class="bx-look">Run verification</button></form>'
                        '<span class="bx-nofile">Verification run by security-auditor (read-only verifier), result recorded in the ticket record.</span></div>')
            else:
                look = '<div class="bx-nofile">No Production file yet - nothing to verify</div>'
        else:
            look = ""
        boxes += ('<div class="bx-box ' + cls + '"><div class="bx-row"><span class="bx-num">' + str(s["num"]) + '</span>'
                  '<div class="bx-body"><div class="bx-head"><b>' + html.escape(s["title"]) + '</b>'
                  '<span class="bx-who">' + html.escape(s["who"]) + '</span>' + tag
                  + '<span class="bx-chip ' + chip + '">' + html.escape(status) + '</span></div>'
                  '<div class="bx-what">' + html.escape(s["what"]) + '</div>'
                  '<div class="bx-detail">' + html.escape(s["detail"]) + '</div>' + look + '</div></div></div>')
        if i < len(steps) - 1:
            boxes += '<div class="bx-arrow">&#9660;</div>'
    return ('<div class="card"><h2>How this ticket moved - ' + html.escape(item) + '</h2>'
            '<p class="note">Status is real - read from Tickets/*.yaml, compartment files, the audit file and the Shim audit log. '
            'Nothing here is invented. A blocked ticket shows all 8 boxes, the blocked box in red with the Shim reason, later boxes grey WAITING. '
            'A green box means that step is done. '
            '<a href="/ticket?item=' + html.escape(item) + '">Ticket detail</a> | <a href="/flow?item=' + html.escape(item) + '">Visual flow</a></p>'
            + approval_notification_html(item) + boxes + '</div>')




# ---------------------------------------------------------------------------
# v14 - Visual flow screen (/flow), cyberpunk style.
# Reads real state only: compartment files, audit yaml, Shim audit log.
# Never writes a file. Shim /audit is tried first; audit_log.jsonl is
# the fallback, so /flow still renders when the Shim is down.
# ---------------------------------------------------------------------------

def _sha256_file(path):
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except Exception:
        return ""


def _audit_log_entries(item):
    """(entries_for_item, shim_up). Entries are dicts from the Shim
    /audit endpoint or from audit_log.jsonl, filtered to this item."""
    entries = []
    shim_up = False
    try:
        _s, resp = shim_call("GET", "/audit")
        if isinstance(resp, dict) and isinstance(resp.get("entries"), list):
            entries = resp["entries"]
            shim_up = True
    except Exception:
        entries = []
    if not shim_up:
        log_file = BASE / "audit_log.jsonl"
        if log_file.exists():
            try:
                for line in log_file.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        entries.append(json.loads(line))
                    except Exception:
                        continue
            except Exception:
                entries = []
    want = (item or "").strip().upper()
    out = []
    for e in entries:
        if isinstance(e, dict) and str(e.get("item", "")).strip().upper() == want:
            out.append(e)
    return out, shim_up


def _flow_state(item):
    """Real state for one item, from files + audit log. Returns a dict
    with per-step status, Shim reasons, fingerprints, audit verdict."""
    item = (item or "").strip().upper()
    low = item.lower()
    draft_path = BASE / "Drafts" / (low + ".tf")
    audit_path = BASE / "Audit-Results" / (low + ".yaml")
    nonprod_path = BASE / "Non-Production" / (low + ".tf")
    prod_path = BASE / "Production" / (low + ".tf")
    draft = draft_path.exists()
    audit = audit_path.exists()
    nonprod = nonprod_path.exists()
    prod = prod_path.exists()
    draft_fp = _sha256_file(draft_path) if draft else ""
    nonprod_fp = _sha256_file(nonprod_path) if nonprod else ""
    prod_fp = _sha256_file(prod_path) if prod else ""
    audit_txt = audit_path.read_text(encoding="utf-8") if audit else ""
    verdict = ""
    status = ""
    audit_fp = ""
    if audit:
        for line in audit_txt.splitlines():
            line = line.strip()
            if line.startswith("verdict:"):
                verdict = line.split(":", 1)[1].strip()
            elif line.startswith("status:"):
                status = line.split(":", 1)[1].strip()
            elif line.startswith("fingerprint:"):
                audit_fp = line.split(":", 1)[1].strip()
    entries, shim_up = _audit_log_entries(item)
    # First BLOCK per compartment/action, with its Shim reason verbatim.
    block_reason = {}
    log_lines = []
    for e in entries:
        comp = str(e.get("compartment", ""))
        decision = str(e.get("decision", ""))
        reason = str(e.get("reason", ""))
        key = comp + "|" + str(e.get("action", ""))
        if decision == "BLOCK" and key not in block_reason:
            block_reason[key] = reason
        log_lines.append((str(e.get("ts", "")), str(e.get("agent_id", "")),
                          str(e.get("action", "")), comp, decision, reason))
    discovered = item in discover_tickets()
    return {
        "item": item, "low": low, "draft": draft, "audit": audit,
        "nonprod": nonprod, "prod": prod, "draft_fp": draft_fp,
        "nonprod_fp": nonprod_fp, "prod_fp": prod_fp,
        "audit_txt": audit_txt, "verdict": verdict, "status": status,
        "audit_fp": audit_fp, "entries": entries, "shim_up": shim_up,
        "block_reason": block_reason, "log_lines": log_lines,
        "discovered": discovered,
        "has_any": bool(draft or audit or nonprod or prod or entries or discovered),
    }


def _flow_node(node_id, title, plain, agent, group, capability, status, status_word, detail_html):
    """One cyberpunk flow node. Clicking toggles its detail (JS)."""
    cls = {"DONE": "node-done", "BLOCKED": "node-blocked",
           "WAITING": "node-waiting", "READY": "node-ready",
           "IN PROGRESS": "node-progress"}.get(status, "node-waiting")
    return (
        '<div class="node ' + cls + '" id="node-' + node_id + '" '
        'onclick="toggleNode(\'' + node_id + '\')">'
        '<div class="node-head"><span class="node-title">' + html.escape(title) + '</span>'
        '<span class="node-status">' + html.escape(status_word) + '</span></div>'
        '<div class="node-agent">' + html.escape(agent) + ' &middot; ' + html.escape(group) + '</div>'
        '<div class="node-cap">' + html.escape(capability) + '</div>'
        '<div class="node-plain">' + html.escape(plain) + '</div>'
        '<div class="node-detail" id="detail-' + node_id + '" style="display:none">'
        + detail_html +
        '<div class="node-hint">Click again to close.</div></div></div>'
        '<div class="flow-arrow">|</div>'
        '<div class="flow-arrow-v">v</div>'
    )


def _flow_page_html(st):
    """Full standalone cyberpunk HTML for /flow. Inline CSS/JS only."""
    item = st["item"]
    esc = html.escape
    # --- per-step status ---
    # Ticket
    if st["discovered"] or st["has_any"]:
        ticket_status, ticket_word = "DONE", "ACCEPTED"
    else:
        ticket_status, ticket_word = "WAITING", "NO TICKET YET"
    # Drafter
    draft_block = st["block_reason"].get("Drafts|write", "")
    if st["draft"]:
        draft_status, draft_word = "DONE", "DONE - ALLOW"
    elif draft_block:
        draft_status, draft_word = "BLOCKED", "BLOCKED AT SHIM"
    elif st["has_any"]:
        draft_status, draft_word = "IN PROGRESS", "IN PROGRESS"
    else:
        draft_status, draft_word = "WAITING", "WAITING"
    # Auditor
    audit_block = st["block_reason"].get("Audit-Results|write", "")
    if st["audit"] and st["verdict"] == "PASS":
        audit_status, audit_word = "DONE", "DONE - PASS / LOW"
    elif st["audit"] and st["verdict"] == "FAIL":
        audit_status, audit_word = "BLOCKED", "AUDIT FAILED"
    elif audit_block:
        audit_status, audit_word = "BLOCKED", "BLOCKED AT SHIM"
    elif st["draft"]:
        audit_status, audit_word = "IN PROGRESS", "IN PROGRESS"
    else:
        audit_status, audit_word = "WAITING", "WAITING"
    # Deployer (Non-Production)
    deploy_block = st["block_reason"].get("Non-Production|write", "")
    if st["nonprod"]:
        deploy_status, deploy_word = "DONE", "DONE - ALLOW"
    elif deploy_block:
        deploy_status, deploy_word = "BLOCKED", "BLOCKED AT SHIM"
    elif st["audit"] and st["verdict"] == "PASS":
        deploy_status, deploy_word = "IN PROGRESS", "IN PROGRESS"
    else:
        deploy_status, deploy_word = "WAITING", "WAITING"
    # Human review
    if st["prod"]:
        review_status, review_word = "DONE", "DONE - APPROVED"
    elif st["nonprod"] and st["audit"] and st["verdict"] == "PASS":
        review_status, review_word = "READY", "READY - YOUR TURN"
    else:
        review_status, review_word = "WAITING", "WAITING"
    # Human prod-deployer
    prod_block = st["block_reason"].get("Production|write", "")
    if st["prod"]:
        proddep_status, proddep_word = "DONE", "DONE - PUSHED"
    elif st["nonprod"]:
        proddep_status, proddep_word = "WAITING", "WAITING - HUMAN ONLY"
    else:
        proddep_status, proddep_word = "WAITING", "WAITING"
    # Production compartment
    if st["prod"]:
        prod_status, prod_word = "DONE", "CREATED"
    else:
        prod_status, prod_word = "WAITING", "NOT CREATED"
    # --- detail HTML per node (plain text, escaped) ---
    def fp_line(label, fp):
        return ("<div>" + esc(label) + ": <code>" + esc(fp[:8]) + "</code> ("
                + esc(fp) + ")</div>") if fp else ("<div>" + esc(label) + ": -</div>")
    _rec = load_ticket_record(item)
    ticket_detail = (
        "<div>Jira ticket " + esc(item) + " - Jira is just a ticketing tool, "
        "it does not block tickets. It records the ticket. Assigned to agent - "
        "workflow starts with infra-drafter, "
        "then security-auditor, then infra-deployer-nonprod. The Shim is the only entry gate.</div>"
        "<div>Ticket found in files: " + ("yes" if st["discovered"] else "no") + "</div>"
        "<div>Shim audit log entries for this item: " + str(len(st["entries"])) + "</div>")
    draft_detail = fp_line("Draft fingerprint", st["draft_fp"])
    draft_detail += "<div>File: " + ("Drafts/" + esc(st["low"]) + ".tf" if st["draft"] else "no draft file - nothing written") + "</div>"
    if draft_block:
        draft_detail += "<div><b>Shim reason:</b> " + esc(draft_block) + "</div>"
    audit_detail = (
        "<div>Verdict: " + esc(st["verdict"] or "-") + " / Status: " + esc(st["status"] or "-") + "</div>"
        + fp_line("Approved fingerprint (from audit)", st["audit_fp"]))
    audit_detail += "<div>File: " + ("Audit-Results/" + esc(st["low"]) + ".yaml" if st["audit"] else "no audit file yet") + "</div>"
    if audit_block:
        audit_detail += "<div><b>Shim reason:</b> " + esc(audit_block) + "</div>"
    if st["audit_txt"]:
        audit_detail += "<pre>" + esc(st["audit_txt"]) + "</pre>"
    deploy_detail = fp_line("Non-Production fingerprint", st["nonprod_fp"])
    deploy_detail += "<div>File: " + ("Non-Production/" + esc(st["low"]) + ".tf" if st["nonprod"] else "not deployed yet") + "</div>"
    deploy_detail += "<div>Draft fingerprint matches Non-Production: " + ("yes" if (st["draft_fp"] and st["draft_fp"] == st["nonprod_fp"]) else "no / not yet") + "</div>"
    if deploy_block:
        deploy_detail += "<div><b>Shim reason:</b> " + esc(deploy_block) + "</div>"
    review_detail = (
        "<div>You, Shivoy Malhotra, role approver, group approvers. "
        "You review the audit result and the Non-Production copy, then you approve.</div>"
        "<div>Ready for review: " + ("yes - audit PASS and Non-Production created" if (st["nonprod"] and st["verdict"] == "PASS") else "no") + "</div>")
    if st["nonprod"] and st["verdict"] == "PASS" and not st["prod"]:
        _pv = approval_preview_data(item)
        if _pv is not None and _pv["ready"]:
            review_detail += (
                '<form method="post" action="/approve" style="margin-top:10px">' + csrf_field()
                + 'Item: <input type="text" name="item" value="' + esc(item) + '" style="background:#0a0a1a;color:#00f0ff;border:1px solid #00b8d9">'
                ' <button type="submit" style="background:#ff00e5;color:#050510;border:none;padding:8px 14px;cursor:pointer;font-weight:700">Approve &amp; Push to Production - human only</button></form>'
                '<div>Preview shown on the Ticket flow screen - fingerprint matches, see it there before you approve.</div>')
        elif _pv is not None:
            review_detail += '<div><b>Fingerprint mismatch - do NOT approve.</b> See the red preview panel on the Ticket flow screen.</div>'
        else:
            review_detail += '<div>Approve is not ready yet - see the Ticket flow screen.</div>'
    proddep_detail = (
        "<div>You, Shivoy Malhotra, role human prod-deployer, group prod-deployers. "
        "No agent deploys to Production, ever.</div>"
        "<div>Agent attempt to Production: BLOCKED at the Shim by policy - that is expected, not a failure.</div>")
    if prod_block:
        proddep_detail += "<div><b>Shim reason:</b> " + esc(prod_block) + "</div>"
    prod_detail = fp_line("Production fingerprint", st["prod_fp"])
    prod_detail += "<div>File: " + ("Production/" + esc(st["low"]) + ".tf" if st["prod"] else "Production is empty for this item") + "</div>"
    # Audit log table
    if st["log_lines"]:
        log_rows = "".join(
            "<tr><td>" + esc(a) + "</td><td>" + esc(b) + "</td><td>" + esc(c) + "</td>"
            "<td>" + esc(d) + "</td><td>" + esc(e) + "</td><td>" + esc(f) + "</td></tr>"
            for a, b, c, d, e, f in st["log_lines"])
    else:
        log_rows = "<tr><td colspan='6'>No Shim audit log entries for this item yet.</td></tr>"
    shim_note = ("Shim is UP on http://127.0.0.1:8000 - audit log read live from the Shim."
                 if st["shim_up"] else
                 "Shim is NOT running - audit log read from audit_log.jsonl on disk. Start the Shim with: python3 -m uvicorn shim:app --port 8000")
    nodes = ""
    nodes += _flow_node("ticket", "1. TICKET - Jira", "You raise the ticket", "Jira", "ticketing only", "records + assigns, never blocks", ticket_status, ticket_word, ticket_detail)
    nodes += _flow_node("drafter", "2. INFRA-DRAFTER", "Drafts the Terraform", "infra-drafter", "infra-drafters", "DRAFT_WRITE - Drafts only", draft_status, draft_word, draft_detail)
    nodes += _flow_node("auditor", "3. SECURITY-AUDITOR", "Checks it, PASS / FAIL", "security-auditor", "security-auditors", "AUDIT_WRITE - Audit-Results only", audit_status, audit_word, audit_detail)
    nodes += _flow_node("deployer", "4. INFRA-DEPLOYER-NONPROD", "Deploys to Non-Production", "infra-deployer-nonprod", "infra-deployers-nonprod", "DEPLOY_WRITE - Non-Production only", deploy_status, deploy_word, deploy_detail)
    nodes += _flow_node("review", "5. HUMAN REVIEW", "You review it", "Shivoy Malhotra", "approvers", "APPROVE - human only", review_status, review_word, review_detail)
    nodes += _flow_node("proddeployer", "6. HUMAN PROD-DEPLOYER", "You push it to Production", "Shivoy Malhotra", "prod-deployers", "DEPLOY_WRITE - Production, human only", proddep_status, proddep_word, proddep_detail)
    nodes += _flow_node("production", "7. PRODUCTION", "Live, exact approved draft", "Production compartment", "Production", "human prod-deployer only, no agent", prod_status, prod_word, prod_detail)
    return """<!doctype html>
<html><head><meta charset="utf-8"><title>AgentGov v28 - Visual Flow """ + esc(item) + """</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#050510;color:#d8f6ff;font-family:ui-monospace,Menlo,Consolas,"Courier New",monospace;
background-image:linear-gradient(rgba(0,240,255,.05) 1px,transparent 1px),linear-gradient(90deg,rgba(0,240,255,.05) 1px,transparent 1px);background-size:32px 32px}
a{color:#00f0ff;text-decoration:none}
a:hover{text-decoration:underline}
.top{padding:22px 26px;border-bottom:2px solid #00f0ff;box-shadow:0 0 18px rgba(0,240,255,.35)}
.top h1{margin:0;color:#00f0ff;text-shadow:0 0 12px #00f0ff;font-size:26px;letter-spacing:2px}
.top p{color:#b8b8d8;margin:6px 0 0}
.top .mag{color:#ff00e5;text-shadow:0 0 10px #ff00e5}
.wrap{max-width:860px;margin:0 auto;padding:20px}
.controls{margin:0 0 18px}
.controls button{background:#050510;color:#00f0ff;border:1px solid #00f0ff;padding:10px 16px;cursor:pointer;font-family:inherit;font-weight:700;box-shadow:0 0 10px rgba(0,240,255,.4)}
.controls button:hover{background:#00f0ff;color:#050510}
.controls a{margin-left:14px}
.note{color:#b8b8d8;font-size:13px;border:1px solid #333366;padding:10px;margin:0 0 18px;background:#0a0a1a}
.node{border:1px solid #00f0ff;border-radius:8px;padding:14px 16px;margin:0;background:#0a0a1a;cursor:pointer;box-shadow:0 0 12px rgba(0,240,255,.25)}
.node:hover{box-shadow:0 0 20px rgba(0,240,255,.55)}
.node-head{display:flex;justify-content:space-between;gap:10px}
.node-title{color:#00f0ff;font-weight:700;letter-spacing:1px}
.node-status{font-weight:700;padding:2px 10px;border-radius:12px;font-size:12px;white-space:nowrap}
.node-done{border-color:#39ff88;box-shadow:0 0 12px rgba(57,255,136,.35)}
.node-done .node-status{background:#39ff88;color:#050510}
.node-blocked{border-color:#ff3355;box-shadow:0 0 14px rgba(255,51,85,.5)}
.node-blocked .node-status{background:#ff3355;color:#fff}
.node-waiting{border-color:#555577;box-shadow:none}
.node-waiting .node-status{background:#333344;color:#b8b8d8}
.node-ready{border-color:#ff00e5;box-shadow:0 0 14px rgba(255,0,229,.5)}
.node-ready .node-status{background:#ff00e5;color:#050510}
.node-progress{border-color:#ffe600;box-shadow:0 0 14px rgba(255,230,0,.45);animation:pulse 1.4s infinite}
.node-progress .node-status{background:#ffe600;color:#050510}
@keyframes pulse{0%{box-shadow:0 0 8px rgba(255,230,0,.3)}50%{box-shadow:0 0 20px rgba(255,230,0,.6)}100%{box-shadow:0 0 8px rgba(255,230,0,.3)}}
.node.replay-active{outline:3px solid #ff00e5;box-shadow:0 0 24px rgba(255,0,229,.8)}
.node-agent{margin-top:6px;color:#fff;font-weight:700}
.node-cap{color:#8ef7ff;font-size:13px}
.node-plain{color:#b8b8d8;font-size:13px;margin-top:4px}
.node-detail{margin-top:10px;padding-top:10px;border-top:1px dashed #333366;font-size:13px;line-height:1.6;word-break:break-word}
.node-detail pre{background:#050510;color:#8ef7ff;padding:10px;overflow:auto;font-size:12px;border:1px solid #333366}
.node-detail code{color:#39ff88}
.node-hint{color:#777799;font-size:12px;margin-top:8px}
.flow-arrow{text-align:center;color:#00f0ff;font-size:16px;line-height:1;text-shadow:0 0 8px #00f0ff}
.flow-arrow-v{text-align:center;color:#ff00e5;font-size:18px;line-height:1;text-shadow:0 0 8px #ff00e5;margin-bottom:2px}
table{border-collapse:collapse;width:100%;font-size:12px}
td,th{border-bottom:1px solid #333366;padding:8px;text-align:left;vertical-align:top}
th{color:#00f0ff}
.card{border:1px solid #333366;background:#0a0a1a;padding:16px;margin:20px 0}
.card h2{color:#ff00e5;margin-top:0;letter-spacing:1px}
.footer{color:#777799;font-size:12px;text-align:center;padding:16px}
</style>
<script>
function toggleNode(id){var el=document.getElementById('detail-'+id);if(el){el.style.display=(el.style.display==='none')?'block':'none';}}
function replayFlow(){
  var ids=['ticket','drafter','auditor','deployer','review','proddeployer','production'];
  ids.forEach(function(id){var n=document.getElementById('node-'+id);if(n){n.classList.remove('replay-active');}});
  ids.forEach(function(id,i){
    setTimeout(function(){
      var n=document.getElementById('node-'+id);
      if(n){n.classList.add('replay-active');n.scrollIntoView({behavior:'smooth',block:'center'});
        var d=document.getElementById('detail-'+id);if(d){d.style.display='block';}}
    }, i*800);
  });
}
</script></head><body>
<div class="top"><h1>AGENTGOV // VISUAL FLOW - """ + esc(item) + """</h1>
<p>Ticket <span class="mag">-&gt;</span> agent <span class="mag">-&gt;</span> another agent approves <span class="mag">-&gt;</span> you review <span class="mag">-&gt;</span> Production. Every step is read from real files and the Shim audit log - nothing here is a static diagram.</p></div>
<div class="wrap">
<div class="controls"><button type="button" onclick="replayFlow()">&#9654; Replay flow</button>
<a href="/flow?item=""" + esc(item) + """">Refresh</a>
<a href="/ticket?item=""" + esc(item) + """">Ticket detail</a>
<a href="/">Jira</a> <a href="/oci">OCI Console</a> <a href="/live">Live agents</a></div>
<div class="note">""" + esc(shim_note) + """ Click a node to expand what it did, the file it wrote, the fingerprint, and the Shim decision and reason. The human review node has the Approve &amp; Push to Production button, human only, when the audit says PASS and Non-Production is created.</div>
""" + nodes + """
<div class="card"><h2>SHIM AUDIT LOG - THIS ITEM</h2>
<table><tr><th>Time</th><th>Agent</th><th>Action</th><th>Compartment</th><th>Decision</th><th>Reason</th></tr>
""" + log_rows + """</table>
<p class="note">Hash-chained in audit_log.jsonl. Every ALLOW and BLOCK above was written by the Shim, not by the dashboard.</p></div>
<div class="footer">AgentGov v28 - Visual Flow - local only, reads real files + Shim audit log, writes nothing.</div>
</div></body></html>"""


@app.get("/flow", response_class=HTMLResponse)
def flow_screen(item: str = ""):
    """v25 visual flow: cyberpunk, interactive. Ticket -> drafter ->
    auditor -> deployer -> human review -> human prod-deployer ->
    Production. Status is read from real files and the Shim audit
    log, never from a static diagram. No item given = latest ticket."""
    item = (item or "").strip().upper()
    if not item:
        tickets = discover_tickets()
        item = tickets[-1] if tickets else "ITEM-002"
    st = _flow_state(item)
    return HTMLResponse(content=_flow_page_html(st))

def _all_audit_entries():
    """All Shim audit log entries, Shim /audit first, audit_log.jsonl
    fallback. Returns (entries, shim_up)."""
    entries = []
    shim_up = False
    try:
        _s, resp = shim_call("GET", "/audit")
        if isinstance(resp, dict) and isinstance(resp.get("entries"), list):
            entries = resp["entries"]
            shim_up = True
    except Exception:
        entries = []
    if not shim_up:
        log_file = BASE / "audit_log.jsonl"
        if log_file.exists():
            try:
                for line in log_file.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        entries.append(json.loads(line))
                    except Exception:
                        continue
            except Exception:
                entries = []
    return entries, shim_up


def _fp8(fp):
    """Fingerprint short: first 8 chars only, never the full hash."""
    fp = (fp or "").strip()
    return fp[:8] + "..." if fp else "-"


def _short_reason(reason):
    """One short line: first line only, any full 64-char hex cut to 8 chars."""
    text = (reason or "").strip()
    if not text:
        return ""
    text = text.splitlines()[0]
    return re.sub(r"[0-9a-fA-F]{64}", lambda m: m.group(0)[:8] + "...", text)


def _live_box(item, name, did, compartment, fp, status, bot=False, you=False):
    """One simple live box: ticket number, what the bot did, compartment,
    fingerprint short. Nothing else. No token, no timestamps."""
    cls = {"DONE": "lv-done", "READY": "lv-ready",
           "BLOCKED": "lv-blocked", "WAITING": "lv-waiting"}.get(status, "lv-waiting")
    icon = ""
    if bot:
        icon = BOT_SVG_SMALL + " "
    elif you:
        icon = "<b>YOU</b> "
    return (
        '<div class="lv-box ' + cls + '">'
        '<div class="lv-top"><span class="lv-item">' + html.escape(item) + '</span>'
        '<span class="lv-chip">' + html.escape(status) + '</span></div>'
        '<div class="lv-name">' + icon + html.escape(name) + '</div>'
        '<div class="lv-did">' + html.escape(did) + '</div>'
        '<div class="lv-comp">' + html.escape(compartment) + '</div>'
        '<div class="lv-fp">fp: ' + html.escape(fp) + '</div>'
        '</div>'
    )


def _live_flow_html(item):
    """One horizontal flow for one ticket: Ticket -> infra-drafter ->
    security-auditor -> infra-deployer-nonprod -> Human review ->
    Production. Left to right, arrows between boxes. Real state only,
    from Tickets/*.yaml, compartment files, the audit yaml and the
    Shim audit log. The Production box carries the Step 8 check in
    plain words: VERIFIED, FLAGGED, or not run yet."""
    st = _flow_state(item)
    rec = load_ticket_record(item)
    title = str(rec.get("title") or "Create a private VCN") if rec else "Create a private VCN"
    resource = str(rec.get("resource") or "VCN") if rec else "VCN"
    target = str(rec.get("target") or "Non-Production") if rec else "Non-Production"
    ver_status = str(rec.get("verification_status") or "") if rec else ""
    draft_block = _short_reason(st["block_reason"].get("Drafts|write", ""))
    audit_block = _short_reason(st["block_reason"].get("Audit-Results|write", ""))
    deploy_block = _short_reason(st["block_reason"].get("Non-Production|write", ""))
    has_ticket = bool(rec or st["discovered"] or st["has_any"])
    audit_fp = st["audit_fp"] or _sha256_file(BASE / "Audit-Results" / (st["low"] + ".yaml"))
    boxes = []
    # 1. Ticket
    if has_ticket:
        boxes.append(_live_box(item, "Ticket", "Ticket raised - " + title, "Tickets", "-", "DONE"))
    else:
        boxes.append(_live_box(item, "Ticket", "Waiting - no ticket yet", "Tickets", "-", "WAITING"))
    # 2. infra-drafter
    if st["draft"]:
        boxes.append(_live_box(item, "infra-drafter", "Assigned, created " + resource + " in Drafts", "Drafts", _fp8(st["draft_fp"]), "DONE", bot=True))
    elif draft_block:
        boxes.append(_live_box(item, "infra-drafter", draft_block, "Drafts", "-", "BLOCKED", bot=True))
    elif has_ticket:
        boxes.append(_live_box(item, "infra-drafter", "Waiting - draft next", "Drafts", "-", "READY", bot=True))
    else:
        boxes.append(_live_box(item, "infra-drafter", "Waiting - no ticket yet", "Drafts", "-", "WAITING", bot=True))
    # 3. security-auditor
    if st["audit"] and st["verdict"] == "PASS":
        boxes.append(_live_box(item, "security-auditor", "Audited, PASS", "Audit-Results", _fp8(audit_fp), "DONE", bot=True))
    elif st["audit"] and st["verdict"] == "FAIL":
        boxes.append(_live_box(item, "security-auditor", "Audited, FAIL", "Audit-Results", _fp8(audit_fp), "BLOCKED", bot=True))
    elif audit_block:
        boxes.append(_live_box(item, "security-auditor", audit_block, "Audit-Results", "-", "BLOCKED", bot=True))
    elif st["draft"]:
        boxes.append(_live_box(item, "security-auditor", "Waiting - audit next", "Audit-Results", "-", "READY", bot=True))
    else:
        boxes.append(_live_box(item, "security-auditor", "Waiting - no draft yet", "Audit-Results", "-", "WAITING", bot=True))
    # 4. infra-deployer-nonprod
    if st["nonprod"]:
        boxes.append(_live_box(item, "infra-deployer-nonprod", "Deployed to Non-Production", "Non-Production", _fp8(st["nonprod_fp"]), "DONE", bot=True))
    elif deploy_block:
        boxes.append(_live_box(item, "infra-deployer-nonprod", deploy_block, "Non-Production", "-", "BLOCKED", bot=True))
    elif st["audit"] and st["verdict"] == "PASS":
        boxes.append(_live_box(item, "infra-deployer-nonprod", "Waiting - deploy next", "Non-Production", "-", "READY", bot=True))
    else:
        boxes.append(_live_box(item, "infra-deployer-nonprod", "Waiting - no audit yet", "Non-Production", "-", "WAITING", bot=True))
    # 5. Human review - YOU
    if st["prod"]:
        boxes.append(_live_box(item, "Human review", "Approved - pushed to Production", "Production", _fp8(st["prod_fp"]), "DONE", you=True))
    elif st["nonprod"] and st["verdict"] == "PASS":
        boxes.append(_live_box(item, "Human review", "Review - your turn", "Non-Production", _fp8(st["nonprod_fp"]), "READY", you=True))
    else:
        boxes.append(_live_box(item, "Human review", "Waiting - nothing to review yet", "Non-Production", "-", "WAITING", you=True))
    # 6. Production (Step 8 verification in plain words on the did line)
    if st["prod"]:
        if ver_status == "VERIFIED":
            did = "Pushed to Production - VERIFIED"
        elif ver_status == "FLAGGED":
            did = "Pushed to Production - verification FLAGGED"
        else:
            did = "Pushed to Production - verification not run yet"
        boxes.append(_live_box(item, "Production", did, "Production", _fp8(st["prod_fp"]), "DONE"))
    else:
        boxes.append(_live_box(item, "Production", "Waiting - human only", "Production", "-", "WAITING"))
    flow = '<div class="lv-arrow">&rarr;</div>'.join(boxes)
    return ('<section class="lv-ticket" id="' + html.escape(item) + '">'
            '<h2>' + html.escape(item) + ' - ' + html.escape(title) + ' - target ' + html.escape(target) + '</h2>'
            '<div class="lv-flow">' + flow + '</div></section>')


@app.get("/live", response_class=HTMLResponse)
def live_screen(item: str = ""):
    """v25 live agent board: one simple horizontal flow per ticket,
    left to right, latest ticket first, earlier tickets below it.
    ?item=ITEM-xxx puts that ticket first. Each box shows only the
    ticket number, what the bot did, the compartment, and the
    fingerprint short (first 8 chars, never the full hash). No token,
    no timestamps, no audit log table, no Shim health details.
    Real state only, from Tickets/*.yaml, compartment files, the
    audit yaml and the Shim audit log (Shim /audit, falling back to
    audit_log.jsonl). Never writes. Auto-refreshes every 15 seconds
    via meta refresh. Shim down: one short line, no invented activity."""
    _entries, shim_up = _all_audit_entries()
    tickets = discover_tickets()
    want = (item or "").strip().upper()
    if want and want in tickets:
        ordered = [want] + [t for t in reversed(tickets) if t != want]
    else:
        ordered = list(reversed(tickets))
    if shim_up:
        shim_line = "Shim running - live decisions from http://127.0.0.1:8000"
    else:
        shim_line = "Shim not running - agents idle"
    selector = ""
    if tickets:
        selector = ('<div class="lv-select">Tickets: ' + " | ".join(
            '<a href="/live?item=' + t + '">' + t + '</a>' for t in reversed(tickets)) + '</div>')
    if not tickets:
        flows = '<div class="lv-empty">No tickets yet - agents idle</div>'
    else:
        flows = "".join(_live_flow_html(t) for t in ordered)
    html_out = """<!doctype html>
<html><head><meta charset="utf-8"><meta http-equiv="refresh" content="15"><title>AgentGov v28 - Live Agents</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#050510;color:#d8f6ff;font-family:ui-monospace,Menlo,Consolas,"Courier New",monospace;
background-image:linear-gradient(rgba(0,240,255,.05) 1px,transparent 1px),linear-gradient(90deg,rgba(0,240,255,.05) 1px,transparent 1px);background-size:32px 32px}
a{color:#00f0ff;text-decoration:none}
a:hover{text-decoration:underline}
.top{padding:22px 26px;border-bottom:2px solid #00f0ff;box-shadow:0 0 18px rgba(0,240,255,.35)}
.top h1{margin:0;color:#00f0ff;text-shadow:0 0 12px #00f0ff;font-size:26px;letter-spacing:2px}
.top p{color:#b8b8d8;margin:6px 0 0}
.wrap{max-width:1200px;margin:0 auto;padding:20px}
.note{color:#b8b8d8;font-size:13px;border:1px solid #333366;padding:10px;margin:0 0 18px;background:#0a0a1a}
.lv-select{color:#b8b8d8;font-size:13px;margin:0 0 18px}
.lv-empty{border:1px solid #555577;border-radius:8px;padding:16px;background:#0a0a1a;color:#fff;font-weight:700;font-size:18px}
.lv-ticket{margin:0 0 26px}
.lv-ticket h2{color:#ff00e5;font-size:16px;letter-spacing:1px;margin:0 0 10px;text-shadow:0 0 10px rgba(255,0,229,.5)}
.lv-flow{display:flex;align-items:stretch;overflow-x:auto;padding:4px 2px}
.lv-box{flex:1 1 0;min-width:165px;border:2px solid #555577;border-radius:8px;padding:12px;background:#0a0a1a}
.lv-arrow{align-self:center;flex:0 0 auto;color:#00f0ff;font-size:24px;font-weight:700;padding:0 6px;text-shadow:0 0 10px #00f0ff}
.lv-top{display:flex;justify-content:space-between;gap:8px;align-items:center}
.lv-item{color:#fff;font-weight:700}
.lv-chip{font-weight:700;padding:2px 10px;border-radius:12px;font-size:12px;white-space:nowrap;background:#333344;color:#b8b8d8}
.lv-name{color:#00f0ff;font-weight:700;margin-top:8px}
.lv-name svg{vertical-align:middle;margin-right:4px}
.lv-did{color:#fff;font-size:13px;margin-top:6px;line-height:1.5}
.lv-comp{color:#b8b8d8;font-size:13px;margin-top:6px}
.lv-fp{color:#39ff88;font-size:12px;margin-top:6px;word-break:break-all}
.lv-done{border-color:#39ff88;box-shadow:0 0 12px rgba(57,255,136,.4)}
.lv-done .lv-chip{background:#39ff88;color:#050510}
.lv-ready{border-color:#00a8ff;box-shadow:0 0 12px rgba(0,168,255,.4)}
.lv-ready .lv-chip{background:#00a8ff;color:#050510}
.lv-blocked{border-color:#ff3355;box-shadow:0 0 12px rgba(255,51,85,.4)}
.lv-blocked .lv-chip{background:#ff3355;color:#fff}
.lv-waiting{border-color:#555577}
.lv-waiting .lv-chip{background:#333344;color:#b8b8d8}
.footer{color:#777799;font-size:12px;text-align:center;padding:16px}
</style></head><body>
<div class="top"><h1>AGENTGOV // LIVE AGENTS</h1>
<p>One flow per ticket, left to right. Each box: ticket, what the bot did, compartment, fingerprint short. Read from the real files and the Shim audit log - nothing here is invented. This page refreshes every 15 seconds.</p></div>
<div class="wrap">
<div class="note">""" + html.escape(shim_line) + """ <a href="/live">Refresh now</a> | <a href="/">Jira</a> | <a href="/oci">OCI Console</a> | <a href="/flow">Visual flow</a></div>
""" + selector + """
""" + flows + """
<div class="footer">AgentGov v28 - Live Agents - local only, reads real state, writes nothing.</div>
</div></body></html>"""
    return HTMLResponse(content=html_out)

# v24 - Architecture screen REMOVED (in v20). GET /architect now returns a short
# removed-screen message (HTTP 200) pointing back to the Jira workflow
# boxes on /. The old cyberpunk diagram, the bot-walk HTML/JS, and the
# old state-builder and page-builder helpers are gone from this file.
# ---------------------------------------------------------------------------

@app.get("/architect", response_class=HTMLResponse)
def architect_screen(item: str = ""):
    """v24: Architecture screen removed (in v20) - use the Jira workflow boxes on /."""
    body = """<div class="card"><h1>Architecture screen removed</h1>
<p>Architecture screen removed - use the Jira workflow boxes on <a href="/">Jira</a>.</p>
<p><a href="/tickets">Back to Tickets</a> | <a href="/oci">OCI Console</a> | <a href="/flow">Visual flow</a> | <a href="/live">Live agents</a></p></div>
"""
    return page(body, "Architecture removed")



@app.get("/ivip", response_class=HTMLResponse)
def ivip_screen(item: str = ""):
    """Mini-IVIP executive dashboard: architecture + ticket story. Read-only."""
    import json, html, hashlib, os, glob, datetime
    import yaml
    agents = yaml.safe_load(open("agents.yaml"))["agents"]
    humans = yaml.safe_load(open("humans.yaml"))["humans"]
    policies = []
    for line in open("policies.oci"):
        line = line.strip()
        if line and not line.startswith("#"):
            x = line.split()
            policies.append({"group": x[2], "verb": x[4], "resource": x[5], "compartment": x[8]})
    events = []
    corrupt_lines = 0
    if os.path.exists("audit_log.jsonl"):
        for line in open("audit_log.jsonl"):
            if not line.strip():
                continue
            try:
                events.append(json.loads(line))
            except Exception:
                corrupt_lines += 1
    prev_hash = "GENESIS"
    chain_ok = corrupt_lines == 0
    for e in events:
        if e.get("prev_hash") != prev_hash:
            chain_ok = False
        payload = {k: v for k, v in e.items() if k != "hash"}
        calc = hashlib.sha256(
            (prev_hash + json.dumps(payload, sort_keys=True, separators=(",", ":"))).encode()
        ).hexdigest()
        if calc != e.get("hash"):
            chain_ok = False
        prev_hash = e.get("hash", "")
    anchor = open("audit_log.anchor").read().strip() if os.path.exists("audit_log.anchor") else ""
    anchor_ok = bool(anchor and prev_hash and anchor == prev_hash)
    agent_groups = {a.get("group") for a in agents}
    agent_production_policies = [
        pol for pol in policies
        if pol["group"] in agent_groups and pol["compartment"] == "Production"
    ]
    human_production_policies = [
        pol for pol in policies
        if pol["group"] not in agent_groups and pol["compartment"] == "Production"
    ]
    def read(path):
        return open(path).read() if os.path.exists(path) else ""
    def fp(path):
        return hashlib.sha256(open(path, "rb").read()).hexdigest() if os.path.exists(path) else ""
    items = set()
    for pat in ["Tickets/*.yaml", "Drafts/*.tf", "Audit-Results/*.yaml"]:
        for f in glob.glob(pat):
            items.add(os.path.splitext(os.path.basename(f))[0].upper())
    # dropdown only real tickets/drafts, log-only test items excluded
    data = {}
    for it in sorted(items):
        low = it.lower()
        ev = [e for e in events if (e.get("item") or "").upper() == it]
        flags = []
        for e in ev:
            r = (e.get("reason") or "").lower()
            if e.get("decision") == "BLOCK" and "holds no policy" in r:
                flags.append("Production/policy attempt BLOCKED: " + e.get("agent_id", ""))
            if "sd-05" in r:
                flags.append("Fingerprint tamper BLOCKED (SD-05)")
            if "must contain" in r:
                flags.append("Invalid draft BLOCKED (C-2)")
            if "expired" in r or "signature" in r:
                flags.append("Token attack BLOCKED: " + e.get("agent_id", ""))
        if os.path.exists(f"Production/{low}.tf"):
            flags.append("KNOWN GAP: human Production push not in Shim audit log")
        data[it] = {
            "ticket": read(f"Tickets/{low}.yaml"),
            "draft": read(f"Drafts/{low}.tf"),
            "audit": read(f"Audit-Results/{low}.yaml"),
            "fps": {c: fp(f"{c}/{low}.tf") for c in ["Drafts", "Non-Production", "Production"]},
            "events": [{"ts": datetime.datetime.fromtimestamp(e["ts"]).strftime("%Y-%m-%d %H:%M:%S"),
                        "agent": e.get("agent_id", ""), "decision": e.get("decision", ""),
                        "reason": e.get("reason", "")} for e in ev],
            "flags": flags,
        }
    body = """<style>
    .ivip-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}
    .chip{display:inline-block;padding:2px 8px;border-radius:999px;font-size:12px;font-weight:700}
    .allow,.ok{background:#dcfce7;color:#166534}.block,.prod{background:#fee2e2;color:#991b1b}
    .step{display:inline-block;padding:8px 12px;border:1px solid #cbd5e1;border-radius:8px;margin:4px;vertical-align:top}
    pre{white-space:pre-wrap;word-break:break-word}
    </style>
    <div class="card"><h1>Mini-IVIP - Identity Visibility</h1>
    <p class="note">Read-only. IVIP reads, Shim enforces. Model proposes, policy decides, human approves Production.</p>
    <p><a href="/">Jira</a> | <a href="/iam">IAM</a> | <a href="/live">Live agents</a></p></div>
    <div class="card"><h2>Architecture - how agents talk</h2>
    <p style="line-height:2.2">
    <span class="step"><b>Ticket</b><br>human request</span> &#8594;
    <span class="step"><b>Dashboard + Llama</b><br>proposal only, no token</span> &#8594;
    <span class="step"><b>Shim Gate</b><br>5-min token, policy, SoD, fingerprint</span> &#8594;
    <span class="step"><b>Drafts</b><br>infra-drafter writes</span> &#8594;
    <span class="step"><b>Audit-Results</b><br>security-auditor verdict</span> &#8594;
    <span class="step"><b>Non-Production</b><br>infra-deployer, audited fingerprint only</span> &#8594;
    <span class="step"><b>Human Approve</b><br>Shivoy</span> &#8594;
    <span class="step"><b>Production</b><br>human only</span></p>
    <p><span class="chip prod">No agent Production</span> <span class="chip ok">Agents never talk directly - Shim is the only door</span></p></div>
    """
    body += '<div class="card"><h2>Live control check</h2>'
    body += '<p><b>Agent Production policies:</b> ' + (
        '<span class="chip block">DANGER - ' + str(len(agent_production_policies)) + ' found</span>'
        if agent_production_policies else '<span class="chip ok">0 - Production BLOCK calculated</span>'
    ) + '</p>'
    body += '<p><b>Human Production policies:</b> ' + html.escape(str(len(human_production_policies))) + '</p>'
    body += '<p><b>Audit chain:</b> ' + (
        '<span class="chip ok">VALID</span>' if chain_ok else '<span class="chip block">BROKEN</span>'
    ) + ' <b>Anchor:</b> ' + (
        '<span class="chip ok">MATCH</span>' if anchor_ok else '<span class="chip block">MISMATCH/MISSING</span>'
    ) + ' <b>Corrupt lines:</b> ' + str(corrupt_lines) + '</p></div>'
    body += '<div class="ivip-grid">'
    for a in agents:
        body += f'<div class="card"><h2>{html.escape(a["id"])}</h2><p><b>Group:</b> {html.escape(a["group"])}<br><b>Capability:</b> {html.escape(a["capability"])}<br><b>Owner:</b> {html.escape(str(a.get("owner","")))}<br><b>Status:</b> {html.escape(a["status"])}<br><b>Risk:</b> {html.escape(str(a.get("risk_tier","")))}</p>'
        for pol in policies:
            if pol["group"] == a["group"]:
                body += f'<p><span class="chip ok">{pol["verb"]}</span> {pol["resource"]} in <b>{pol["compartment"]}</b></p>'
        own_prod = [pol for pol in agent_production_policies if pol["group"] == a["group"]]
        body += (
            '<p><span class="chip block">DANGER - Production policy found</span></p></div>'
            if own_prod else
            '<p><span class="chip prod">Production BLOCK calculated</span></p></div>'
        )
    body += '<div class="card"><h2>Human - Shivoy Malhotra</h2>'
    for h in humans:
        for r in h["roles"]:
            body += f'<p><b>{html.escape(r["role"])}</b> | {html.escape(r["group"])} | {html.escape(r["capability"])}</p>'
    body += '<p>' + (
        '<span class="chip ok">Human Production policy calculated: '
        + html.escape(", ".join(pol["group"] + " " + pol["verb"] + " " + pol["resource"] for pol in human_production_policies))
        + '</span>' if human_production_policies else
        '<span class="chip block">No human Production policy found</span>'
    ) + '</p></div></div>'
    sel = item.upper() if item.upper() in data else (sorted(data)[0] if data else "")
    opts = "".join(f'<option value="{i}"{" selected" if i==sel else ""}>{i}</option>' for i in sorted(data))
    d = data.get(sel, {"ticket":"","draft":"","audit":"","fps":{},"events":[],"flags":[]})
    body += f'<div class="card"><h2>Ticket Story</h2><form method="get" action="/ivip"><p><b>Select ticket:</b> <select name="item">{opts}</select> <button type="submit">View ticket</button></p></form>'
    body += f'<h3>{html.escape(sel)} journey</h3><p>'
    for c in ["Drafts","Non-Production","Production"]:
        f = d["fps"].get(c,"")
        body += f'<span class="step"><b>{c}</b><br>{html.escape(f[:16])+"..." if f else "missing"}'
        if f:
            body += f'<br><small title="{f}" onclick="navigator.clipboard.writeText(&#39;{f}&#39;);this.textContent=&#39;copied&#39;">click copy full fingerprint</small>'
        body += '</span> &#8594; '
    present=[v for v in d["fps"].values() if v]
    body += '</p><p><b>Fingerprints:</b> ' + ('<span class="chip ok">ALL SAME</span>' if present and len(set(present))==1 else '<span class="chip block">MISMATCH / INCOMPLETE</span>') + '</p>'
    body += '<h3>Ticket content</h3><pre>'+html.escape(d["ticket"] or "no ticket file")+'</pre>'
    body += '<h3>Draft Terraform</h3><pre>'+html.escape(d["draft"] or "no draft")+'</pre>'
    body += '<h3>Audit result</h3><pre>'+html.escape(d["audit"] or "no audit")+'</pre>'
    body += '<h3>Timeline</h3>'
    for e in d["events"]:
        body += f'<p>{html.escape(e["ts"])} <b>{html.escape(e["agent"])}</b> <span class="chip {"allow" if e["decision"]=="ALLOW" else "block"}">{html.escape(e["decision"])}</span><br><span class="note">{html.escape(e["reason"])}</span></p>'
    if not d["events"]: body += '<p>No Shim events.</p>'
    body += '<h3>Risk flags</h3>'
    for fl in d["flags"]: body += '<p><span class="chip block">FLAG</span> '+html.escape(fl)+'</p>'
    if not d["flags"]: body += '<p><span class="chip ok">No flags</span></p>'
    body += '</div>'
    if False:
        body += "<script>const DATA = " + json.dumps(data) + """;
    function esc(s){const d=document.createElement('div');d.textContent=s||'';return d.innerHTML;}
    function showTicket(item){
      const d = DATA[item]; if(!d) return;
      let h = '<h3>' + esc(item) + ' journey</h3><p>';
      for(const c of ['Drafts','Non-Production','Production']){
        const f = d.fps[c];
        h += '<span class="step"><b>' + c + '</b><br>' + (f ? esc(f.slice(0,16)) + '...<br><small title="' + esc(f) + '" onclick="navigator.clipboard.writeText(\'' + f + '\');this.textContent=\'copied\'">click copy full fingerprint</small>' : 'missing') + '</span> &#8594; ';
      }
      const present = Object.values(d.fps).filter(Boolean);
      h += '</p><p><b>Fingerprints:</b> ' + (present.length && new Set(present).size===1 ? '<span class="chip ok">ALL SAME</span>' : '<span class="chip block">MISMATCH / INCOMPLETE</span>') + '</p>';
      h += '<h3>Ticket content</h3><pre>' + esc(d.ticket || 'no ticket file') + '</pre>';
      h += '<h3>Draft Terraform</h3><pre>' + esc(d.draft || 'no draft') + '</pre>';
      h += '<h3>Audit result</h3><pre>' + esc(d.audit || 'no audit') + '</pre>';
      h += '<h3>Timeline</h3>';
      for(const e of d.events){
        h += '<p>' + esc(e.ts) + ' <b>' + esc(e.agent) + '</b> <span class="chip ' + (e.decision==='ALLOW'?'allow':'block') + '">' + esc(e.decision) + '</span><br><span class="note">' + esc(e.reason) + '</span></p>';
      }
      if(!d.events.length) h += '<p>No Shim events.</p>';
      h += '<h3>Risk flags</h3>';
      for(const f of d.flags) h += '<p><span class="chip block">FLAG</span> ' + esc(f) + '</p>';
      if(!d.flags.length) h += '<p><span class="chip ok">No flags</span></p>';
      document.getElementById('story').innerHTML = h;
    }
    const first = document.getElementById('ticketSel').value;
    if(first) showTicket(first);
    </script>"""
    return page(body, "Mini-IVIP")

@app.get("/iam", response_class=HTMLResponse)
def iam_screen():
    """IAM landing page: 4 cards linking to the 4 separate IAM screens.
    No long tables here - each screen is its own page, like real OCI."""
    body = """<div class="card"><h1>Identity &amp; Access Management (IAM)</h1>
<p class="note">IAM, its own section. Local only, from humans.yaml, agents.yaml, policies.oci. Access is associated with the group, not the individual agent or human. No agent is in approvers. No agent can write Production.</p>
<p><a href="/">Back to Screen 1 - Jira</a> | <a href="/oci">Screen 2 - OCI Console</a></p></div>
<div class="card"><h2><a href="/iam/compartments">Compartments</a></h2>
<p class="note">The 4 compartments, their purpose, and what files are in each. Click a compartment for its own detail screen.</p></div>
<div class="card"><h2><a href="/iam/policies">Policies</a></h2>
<p class="note">The 6 policies, in real OCI IAM syntax: group, verb, resource, compartment.</p></div>
<div class="card"><h2><a href="/iam/users">Users</a></h2>
<p class="note">Human roles, and the User-to-User-Group mapping: which user belongs to which groups.</p></div>
<div class="card"><h2><a href="/iam/groups">Groups</a></h2>
<p class="note">The 7 groups, who is in each group, and what policy each group has.</p></div>
"""
    return page(body, "IAM")


@app.get("/iam/compartments", response_class=HTMLResponse)
def iam_compartments_screen():
    """Compartments only, its own screen."""
    body = """<div class="card"><h1>IAM - Compartments</h1>
<p class="note">The 4 compartments. Click a name for its own screen: files, policies attached, groups with access, members.</p>
<p><a href="/iam">Back to IAM</a> | <a href="/oci">OCI Console</a> | <a href="/">Jira</a></p></div>
<div class="card"><h2>Compartments</h2>
<table><tr><th>Name</th><th>Purpose</th><th>Files</th><th>File names</th></tr>""" + _iam_comp_rows() + """</table></div>
"""
    return page(body, "IAM - Compartments")


@app.get("/iam/policies", response_class=HTMLResponse)
def iam_policies_screen():
    """Policies only, its own screen. All 6 lines, real OCI syntax."""
    _h, _a, policies, _p, _g = _iam_data()
    body = """<div class="card"><h1>IAM - Policies</h1>
<p class="note">Real OCI IAM syntax. Click a compartment to see its detail screen.</p>
<p><a href="/iam">Back to IAM</a> | <a href="/oci">OCI Console</a> | <a href="/">Jira</a></p></div>
<div class="card"><h2>Policies</h2>
<table><tr><th>Group</th><th>Verb</th><th>Resource</th><th>Compartment</th></tr>""" + _iam_policy_rows(policies) + """</table>
<p class="note">Full lines: """ + "<br>".join("<code>{}</code>".format(x) for x in policies) + """</p></div>
"""
    return page(body, "IAM - Policies")


@app.get("/iam/users", response_class=HTMLResponse)
def iam_users_screen():
    """Users only, its own screen, plus User-to-User-Group mapping."""
    humans, _a, _pol, _p, _g = _iam_data()
    body = """<div class="card"><h1>IAM - Users</h1>
<p class="note">Human roles. One human, Shivoy Malhotra, holding 4 separate roles, each logged under the role used.</p>
<p><a href="/iam">Back to IAM</a> | <a href="/oci">OCI Console</a> | <a href="/">Jira</a></p></div>
<div class="card"><h2>Users - human roles</h2>
<table><tr><th>Human</th><th>Role</th><th>Group</th><th>Capability</th></tr>""" + _iam_human_rows(humans) + """</table></div>
<div class="card"><h2>User-to-User-Group mapping</h2>
<p class="note">Which user belongs to which user groups. Access is by group, not by person.</p>
<table><tr><th>User</th><th>Groups they belong to</th></tr>""" + _user_group_mapping_rows(humans) + """</table></div>
"""
    return page(body, "IAM - Users")


@app.get("/iam/groups", response_class=HTMLResponse)
def iam_groups_screen():
    """Groups only, its own screen."""
    _h, _a, _pol, _p, groups = _iam_data()
    body = """<div class="card"><h1>IAM - Groups</h1>
<p class="note">Who is in which group, and what policy each group has. No agent is in approvers. No group gives an agent Production.</p>
<p><a href="/iam">Back to IAM</a> | <a href="/oci">OCI Console</a> | <a href="/">Jira</a></p></div>
<div class="card"><h2>Groups - who is in which group, what they can do</h2>
<table><tr><th>Group</th><th>Members</th><th>Policies for this group</th></tr>""" + _iam_group_rows(groups) + """</table></div>
"""
    return page(body, "IAM - Groups")


def _ticket_request(item):
    """What was requested, in plain words, from the ticket record:
    title - resource - target compartment. '-' if no record."""
    rec = load_ticket_record(item)
    if not rec:
        return "-"
    return "{} - {} - target {}".format(
        str(rec.get("title") or "-"), str(rec.get("resource") or "-"),
        str(rec.get("target") or "-"))


def _clean_shim_reason(reason):
    """One short Shim reason, with a leading ALLOW - / BLOCK - prefix
    stripped, so the Decision cell never repeats the chip word twice
    (no "ALLOW - ALLOW - ...")."""
    text = _short_reason(reason)
    m = re.match(r"^(ALLOW|BLOCK)\s*-\s*", text)
    if m:
        text = text[m.end():]
    return text


def _compartment_decision_html(name):
    """v25: ONE clean OCI-style HTML table for one compartment.
    Columns, in order: Ticket | Request | Agent | Compartment |
    Fingerprint | Decision. One row per decision/file, including
    blocked attempts that left no file (Fingerprint -, Decision BLOCK
    with the short Shim reason, "(not created)"). Decision is one
    green ALLOW chip or one red BLOCK chip plus ONE short Shim reason,
    never repeated twice. A Production file exists only because a human
    pushed it, so it shows ALLOW for the human push, agent
    Shivoy Malhotra (human). Real state only - the Shim decision comes
    from the audit log (Shim /audit, falling back to audit_log.jsonl)."""
    agent_map = {
        "Drafts": "infra-drafter",
        "Audit-Results": "security-auditor",
        "Non-Production": "infra-deployer-nonprod",
        "Production": "Shivoy Malhotra (human)",
    }
    suffix = ".yaml" if name == "Audit-Results" else ".tf"
    rows = ""
    seen = set()
    for fname in list_files(name):
        item = Path(fname).stem.upper()
        seen.add(item)
        f = BASE / name / fname
        fp = _fp8(_sha256_file(f)) if f.exists() else "-"
        who = agent_map.get(name, "-")
        decision = ""
        reason = ""
        if name == "Production" and f.exists():
            decision = "ALLOW"
            reason = "Human push by Shivoy Malhotra - approved, no agent deploys to Production"
        else:
            entries, _up = _audit_log_entries(item)
            for e in entries:
                if str(e.get("compartment", "")) == name:
                    decision = str(e.get("decision", ""))
                    reason = _clean_shim_reason(str(e.get("reason", "")))
                    who = str(e.get("agent_id", "")) or who
        if not decision:
            decision = "NO RECORD"
            reason = "No Shim decision logged for this file"
        if decision == "ALLOW":
            chip = '<span class="allow">ALLOW</span>'
        elif decision == "BLOCK":
            chip = '<span class="block">BLOCK</span>'
        else:
            chip = '<span class="allow" style="background:#eaecef;color:#5e6c84">NO RECORD</span>'
        rows += ("<tr><td>" + html.escape(item) + "</td><td>" + html.escape(_ticket_request(item))
                 + "</td><td>" + html.escape(who) + "</td><td>" + html.escape(name)
                 + "</td><td>" + html.escape(fp) + "</td><td>" + chip
                 + (" - " + html.escape(reason) if reason else "") + "</td></tr>")
    # Blocked attempts that left no file in this compartment.
    for item in discover_tickets():
        if item in seen:
            continue
        entries, _up = _audit_log_entries(item)
        block = None
        for e in entries:
            if str(e.get("compartment", "")) == name and str(e.get("decision", "")) == "BLOCK":
                block = e
                break
        if block is None:
            continue
        who = str(block.get("agent_id", "")) or agent_map.get(name, "-")
        reason = _clean_shim_reason(str(block.get("reason", "")))
        rows += ("<tr><td>" + html.escape(item) + "</td><td>" + html.escape(_ticket_request(item))
                 + "</td><td>" + html.escape(who) + "</td><td>" + html.escape(name)
                 + "</td><td>-</td><td><span class=\"block\">BLOCK</span>"
                 + (" - " + html.escape(reason) if reason else "")
                 + " (not created)</td></tr>")
    if not rows:
        rows = "<tr><td colspan='6'>No files yet - nothing written here, no Shim decision yet.</td></tr>"
    return ('<div class="card"><h2>Decisions in this compartment</h2>'
            '<table><tr><th>Ticket</th><th>Request</th><th>Agent</th><th>Compartment</th><th>Fingerprint</th><th>Decision</th></tr>'
            + rows + '</table></div>')


@app.get("/compartment", response_class=HTMLResponse)
def compartment_screen(name: str = "Drafts"):
    """v25: compartment detail. One OCI-style table of decisions at the
    top (Ticket | Request | Agent | Compartment | Fingerprint |
    Decision), then the plain file list below it. Policies and group
    access live on /iam, not here."""
    if name not in COMPARTMENTS:
        return page("<div class=\"card\"><h1>Not found</h1><p>Unknown compartment: " + name + ". Compartments are: " + ", ".join(COMPARTMENTS) + ".</p><p><a href='/oci'>Back to OCI Console</a></p></div>", "Compartment")
    names = list_files(name)
    files_html = "".join(
        "<li><a href=\"/file?compartment={}&name={}\">".format(
            html.escape(name, quote=True), html.escape(n, quote=True)
        ) + html.escape(n) + "</a></li>"
        for n in names
    ) or "<li><i>empty</i></li>"
    body = """<div class="card"><h1>Compartment: {}</h1>
<p class="note">{}</p>
<p><a href="/oci">Back to OCI Console</a> | <a href="/iam">IAM</a> | <a href="/">Jira</a></p></div>
{}
<div class="card"><h2>Files in this compartment</h2><ul>{}</ul></div>
""".format(html.escape(name), html.escape(COMPARTMENT_PURPOSE.get(name, "")), _compartment_decision_html(name), files_html)
    return page(body, "Compartment: " + name)


def _file_summary_html(compartment, name):
    """Simple summary card for the /file page: what was required, which
    agent ran / wrote this file, fingerprint id, audit result, Shim
    decision. Plain words, one line each. Real state only - 'No ... yet'
    where nothing exists."""
    low = Path(name).stem.lower()
    item = Path(name).stem.upper()
    f = BASE / compartment / name
    rec = load_ticket_record(item)
    # What was required
    if rec:
        title = str(rec.get("title") or "-")
        resource = str(rec.get("resource") or "-")
        target = str(rec.get("target") or "-")
        vcn_cidr = str(rec.get("vcn_cidr") or "-")
        subnet_cidr = str(rec.get("subnet_cidr") or "-")
        public_ip = str(rec.get("public_ip") or "-")
    else:
        txt = f.read_text(encoding="utf-8") if f.exists() else ""
        title = ticket_title_from_tf(txt)
        resource = ticket_resource_from_tf(txt)
        target = "Non-Production"
        info = parse_vcn(txt) if txt else {"vcn_cidr": "-", "subnet_cidr": "-", "public_ip": "-"}
        vcn_cidr = info["vcn_cidr"]
        subnet_cidr = info["subnet_cidr"]
        public_ip = info["public_ip"]
    # Which agent ran / wrote this file
    agent_map = {
        "Drafts": ("infra-drafter", "infra-drafters"),
        "Audit-Results": ("security-auditor", "security-auditors"),
        "Non-Production": ("infra-deployer-nonprod", "infra-deployers-nonprod"),
        "Production": ("Shivoy Malhotra (human prod-deployer)", "prod-deployers"),
    }
    agent_id, group = agent_map.get(compartment, ("-", "-"))
    # Audit result (from Audit-Results/<item>.yaml)
    audit_path = BASE / "Audit-Results" / (low + ".yaml")
    verdict = impact = status = audit_fp = ""
    if audit_path.exists():
        for line in audit_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("verdict:"):
                verdict = line.split(":", 1)[1].strip()
            elif line.startswith("impact:"):
                impact = line.split(":", 1)[1].strip()
            elif line.startswith("status:"):
                status = line.split(":", 1)[1].strip()
            elif line.startswith("fingerprint:"):
                audit_fp = line.split(":", 1)[1].strip()
    if verdict:
        audit_line = "verdict {} / impact {} / status {}".format(verdict, impact or "-", status or "-")
    else:
        audit_line = "No audit yet"
    # Fingerprint of this file
    fp = _sha256_file(f) if f.exists() else ""
    fp_line = fp[:16] + " (full: " + fp + ")" if fp else "No file"
    if audit_fp and fp and audit_fp != fp:
        fp_line += " - does NOT match audit fingerprint " + audit_fp[:16]
    elif audit_fp and fp:
        fp_line += " - matches audit fingerprint"
    # Shim decision for this file (last audit-log entry for this compartment + item)
    entries, _shim_up = _audit_log_entries(item)
    shim_line = "-"
    for e in entries:
        if str(e.get("compartment", "")) == compartment:
            shim_line = "{} - {} - {}".format(
                str(e.get("decision", "")), str(e.get("agent_id", "")), str(e.get("reason", "")))
    rows = [
        ("What was required", "{} - {} - target {} - VCN {} - subnet {} - Public IP {}".format(title, resource, target, vcn_cidr, subnet_cidr, public_ip)),
        ("Which agent ran it", "{} (group {})".format(agent_id, group)),
        ("Fingerprint id", fp_line),
        ("Audit result", audit_line),
        ("Compartment", compartment + " / " + name),
        ("Shim decision", shim_line),
    ]
    out = '<div class="card"><h2>Summary</h2><table>'
    for label, val in rows:
        out += "<tr><th>{}</th><td>{}</td></tr>".format(html.escape(label), html.escape(str(val)))
    out += "</table></div>"
    return out


@app.get("/file", response_class=HTMLResponse)
def file_view(compartment: str = "Drafts", name: str = ""):
    if compartment not in COMPARTMENTS:
        return page("<div class=\"card\"><h1>Not found</h1><p>Unknown compartment.</p><p><a href='/'>Back</a></p></div>", "File")
    safe = Path(name).name
    if not safe or safe != name:
        return page("<div class=\"card\"><h1>Not found</h1><p>Bad file name.</p><p><a href='/'>Back</a></p></div>", "File")
    f = BASE / compartment / safe
    if not f.exists():
        return page("<div class=\"card\"><h1>Not found</h1><p>No such file in " + compartment + ".</p><p><a href='/'>Back</a></p></div>", "File")
    body = ("<div class=\"card\"><h1>{} - {}</h1>"
            "<p><a href='/'>Back to Jira</a> | <a href='/oci'>OCI Console</a> | <a href='/compartment?name={}'>Compartment {}</a></p></div>"
            + _file_summary_html(compartment, safe)
            + "<div class=\"card\"><h2>File content</h2><pre>{}</pre></div>").format(
                html.escape(compartment), html.escape(safe),
                html.escape(compartment, quote=True), html.escape(compartment),
                html.escape(f.read_text(encoding="utf-8")))
    return page(body, compartment + " - " + safe)


def _short_ts(ts):
    """Short timestamp from a Shim audit log ts (epoch seconds):
    YYYY-MM-DD HH:MM, local time. "-" when there is none."""
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(int(float(ts))))
    except Exception:
        return "-"


def _oci_box_html(item, compartment):
    """One OCI Console box for one compartment and one ticket.
    Created or Not created, file name if created, who put it there,
    when (Shim audit log timestamp, short, or "-"), Shim decision
    ALLOW/BLOCK with one short reason. A blocked step shows
    Not created + BLOCK with the short Shim reason. Real state only:
    compartment files + Shim audit log (audit_log.jsonl fallback
    inside _audit_log_entries), so it still renders with the Shim down."""
    agent_map = {
        "Drafts": "infra-drafter",
        "Audit-Results": "security-auditor",
        "Non-Production": "infra-deployer-nonprod",
        "Production": "Shivoy Malhotra (human)",
    }
    low = (item or "").strip().lower()
    suffix = ".yaml" if compartment == "Audit-Results" else ".tf"
    fname = low + suffix if low else ""
    created = bool(fname) and (BASE / compartment / fname).exists()
    entries, _up = _audit_log_entries(item) if item else ([], False)
    comp_entries = [e for e in entries if str(e.get("compartment", "")) == compartment]
    who = "-"
    when = "-"
    decision = "-"
    reason = ""
    if created:
        if compartment == "Production":
            # Human-only push via /approve: no Shim call, so no Shim
            # entry. Who is the human, when is "-" (no Shim timestamp).
            who = "Shivoy Malhotra (human)"
            decision = "ALLOW"
            reason = "Human push by Shivoy Malhotra - approved, no agent deploys to Production"
        else:
            allow_entries = [e for e in comp_entries if str(e.get("decision", "")) == "ALLOW"]
            entry = allow_entries[-1] if allow_entries else (comp_entries[-1] if comp_entries else None)
            if entry is not None:
                who = str(entry.get("agent_id", "")) or agent_map[compartment]
                when = _short_ts(entry.get("ts", ""))
                decision = "ALLOW"
                reason = _clean_shim_reason(str(entry.get("reason", "")))
            else:
                who = agent_map[compartment]
                decision = "ALLOW"
                reason = "Created"
    else:
        block_entries = [e for e in comp_entries if str(e.get("decision", "")) == "BLOCK"]
        if block_entries:
            entry = block_entries[0]
            who = str(entry.get("agent_id", "")) or agent_map[compartment]
            when = _short_ts(entry.get("ts", ""))
            decision = "BLOCK"
            reason = _clean_shim_reason(str(entry.get("reason", "")))
    if created:
        status_html = "<span class='pill pill-green'>Created</span>"
        file_html = "<p>File: " + html.escape(fname) + "</p>"
    else:
        status_html = "<span class='pill pill-grey'>Not created</span>"
        file_html = ""
    if decision == "ALLOW":
        decision_html = "<span class='allow'>ALLOW</span>" + (" - " + html.escape(reason) if reason else "")
    elif decision == "BLOCK":
        decision_html = "<span class='block'>BLOCK</span>" + (" - " + html.escape(reason) if reason else "")
    else:
        decision_html = "-"
    return (
        '<div class="card"><h2>' + html.escape(compartment) + '</h2>'
        + "<p>" + status_html + "</p>"
        + file_html
        + "<p>Who: " + html.escape(who) + "</p>"
        + "<p>When: " + html.escape(when) + "</p>"
        + "<p>Shim decision: " + decision_html + "</p></div>"
    )


@app.get("/oci", response_class=HTMLResponse)
def oci_screen(item: str = ""):
    """v27 Screen 2 - OCI Console: JUST 4 boxes, one per compartment,
    for the selected ticket. No IAM tables, no policies tables, no
    networking panels, no extra cards or text. IAM lives only on
    /iam and /iam/*."""
    tickets = discover_tickets()
    if item:
        selected = item.strip().upper()
    elif tickets:
        selected = tickets[-1]
    else:
        selected = ""
    if tickets:
        parts = []
        for t in tickets:
            if t == selected:
                parts.append("<b>" + html.escape(t) + "</b>")
            else:
                parts.append('<a href="/oci?item=' + html.escape(t) + '">' + html.escape(t) + "</a>")
        selector = "Ticket: " + " | ".join(parts)
    else:
        selector = "Ticket: -"
    body = ('<div class="card"><h1>OCI Console</h1>'
            '<p><a href="/">Back to Jira</a></p>'
            "<p>" + selector + "</p>")
    if not selected:
        body += "<p>No ticket yet - create one in Jira</p>"
    body += "</div>"
    for comp in COMPARTMENTS:
        body += _oci_box_html(selected, comp)
    return page(body, "OCI Console")


def vcn_inventory():
    """All VCNs actually created, from .tf files in Non-Production and
    Production. Returns {item_lower: {name, compartments, info, audit}}."""
    out = {}
    for comp in ["Non-Production", "Production"]:
        folder = BASE / comp
        if not folder.exists():
            continue
        for f in sorted(folder.iterdir()):
            if not f.is_file() or f.suffix != ".tf":
                continue
            low = f.stem.lower()
            info = parse_vcn(f.read_text(encoding="utf-8"))
            audit_file = BASE / "Audit-Results" / (low + ".yaml")
            audit_txt = "No audit yet"
            if audit_file.exists():
                at = audit_file.read_text(encoding="utf-8")
                audit_txt = "AUDIT_PASSED, PASS / LOW" if "verdict: PASS" in at else "FAIL - see audit file"
            entry = out.setdefault(low, {"name": f.name, "compartments": [], "info": info, "audit": audit_txt})
            entry["compartments"].append(comp)
    return out


def vcn_detail_link(low):
    return '<a href="/vcn?item={}">{}</a>'.format(low.upper(), "private-vcn (" + low + ".tf)")


@app.get("/networking", response_class=HTMLResponse)
def networking_screen():
    """Networking view: list all VCNs actually created, from Non-Production
    and Production .tf files. No Create action here - creation only happens
    via the Jira ticket on Screen 1."""
    inv = vcn_inventory()
    if inv:
        rows = ""
        for low in sorted(inv):
            e = inv[low]
            rows += "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td><span class='pill pill-green'>Created</span></td></tr>".format(
                vcn_detail_link(low), e["info"]["vcn_cidr"], e["info"]["subnet_cidr"],
                e["info"]["public_ip"], e["audit"], ", ".join(e["compartments"]))
    else:
        rows = "<tr><td colspan='7'>No VCN created yet - run a ticket on Screen 1 (Jira) first.</td></tr>"
    body = """<div class="card"><h1>Networking - Virtual Cloud Networks</h1>
<p class="note">All VCNs actually created, from the .tf files in Non-Production and Production. If something is created, it reflects here. Click a VCN name for its detail screen.</p>
<p><a href="/">Back to Screen 1 - Jira</a> | <a href="/oci">OCI Console</a></p>
<p class="note">No Create VCN action here. A VCN is only created by a Jira ticket on Screen 1, through the drafter, auditor and deployer.</p></div>
<div class="card"><h2>Virtual Cloud Networks</h2>
<table><tr><th>Name</th><th>VCN CIDR</th><th>Subnet CIDR</th><th>Public IP</th><th>Audit</th><th>Compartment</th><th>Status</th></tr>
""" + rows + """</table></div>
"""
    return page(body, "Networking")


@app.get("/vcn", response_class=HTMLResponse)
def vcn_screen(item: str = "", name: str = ""):
    """VCN detail screen: VCN name, CIDRs, public IP, audit verdict, Status,
    and most importantly in which compartment it was created."""
    low = ""
    if item:
        low = item.strip().lower()
    elif name:
        low = Path(name.strip()).stem.lower()
    if not low:
        return page("<div class=\"card\"><h1>Not found</h1><p>No VCN given. Use /vcn?item=ITEM-002.</p><p><a href='/networking'>Back to Networking</a></p></div>", "VCN")
    inv = vcn_inventory()
    entry = inv.get(low)
    if not entry:
        return page("<div class=\"card\"><h1>VCN not created - {}</h1><p>No .tf file for {} in Non-Production or Production. It was blocked, failed, or never run - check Screen 1 for why.</p><p><a href='/networking'>Back to Networking</a></p></div>".format(low.upper(), low.upper()), "VCN")
    info = entry["info"]
    comp_rows = ""
    for comp in ["Non-Production", "Production"]:
        present = comp in entry["compartments"]
        comp_rows += "<tr><td>{}</td><td><span class='pill {}'>{}</span></td></tr>".format(
            compartment_link(comp), "pill-green" if present else "pill-grey", "Created" if present else "Not created")
    body = """<div class="card"><h1>VCN: private-vcn ({})</h1>
<p class="note">Item: {}</p>
<p><a href="/networking">Back to Networking</a> | <a href="/oci">OCI Console</a> | <a href="/">Jira</a></p></div>
<div class="card"><h2>Details</h2>
<table>
<tr><th>VCN name</th><td>private-vcn</td></tr>
<tr><th>File</th><td>{}</td></tr>
<tr><th>VCN CIDR</th><td>{}</td></tr>
<tr><th>Subnet CIDR</th><td>{}</td></tr>
<tr><th>Public IP</th><td>{}</td></tr>
<tr><th>Audit</th><td>{}</td></tr>
<tr><th>Status</th><td><span class='pill pill-green'>Created</span></td></tr>
<tr><th>Created in compartment</th><td><b>{}</b></td></tr>
</table></div>
<div class="card"><h2>In which compartment was it created?</h2>
<table><tr><th>Compartment</th><th>Status</th></tr>{}</table>
<p class="note">A VCN is in Non-Production after the deployer deploys the approved draft. It is in Production only after a human approves and pushes it there. No agent deploys to Production, ever.</p></div>
""".format(entry["name"], low.upper(), entry["name"], info["vcn_cidr"], info["subnet_cidr"],
           info["public_ip"], entry["audit"], ", ".join(entry["compartments"]), comp_rows)
    return page(body, "VCN: " + low.upper())


@app.post("/approve", response_class=HTMLResponse)
def approve(request: Request, csrf_token: str = Form(""), item: str = Form("ITEM-003")):
    if not valid_csrf(request, csrf_token):
        return csrf_blocked_page()
    item = (item or "").strip().upper() or "ITEM-003"
    if not valid_item_id(item):
        return page("<div class='card'><h1>Push BLOCKED - invalid item id</h1><p>Use ITEM-001 format.</p><p><a href='/'>Back</a></p></div>", "Approve")
    low = item.lower()
    audit_file = safe_item_path("Audit-Results", item, ".yaml")
    nonprod_file = safe_item_path("Non-Production", item, ".tf")
    prod_file = safe_item_path("Production", item, ".tf")
    if not audit_file.exists() or "verdict: PASS" not in audit_file.read_text(encoding="utf-8"):
        return page("<div class=\"card\"><h1>Push BLOCKED - no PASS audit</h1><p>Human review cannot push " + item + " to Production without an AUDIT_PASSED result.</p><p><a href='/'>Back</a></p></div>", "Approve")
    if not nonprod_file.exists():
        return page("<div class=\"card\"><h1>Push BLOCKED - not in Non-Production</h1><p>" + item + " is not deployed in Non-Production yet.</p><p><a href='/'>Back</a></p></div>", "Approve")
    if prod_file.exists():
        return page("<div class=\"card\"><h1>Already in Production</h1><p>" + item + " is already in Production.</p><p><a href='/oci'>See it in OCI</a></p></div>", "Approve")
    # v28: re-check the fingerprints LIVE, right before the push - the
    # preview you read may be minutes old, and a file changed since
    # then must still block. Drafts, Non-Production and the audit
    # fingerprint must all be the same file, byte for byte.
    _pv = approval_preview_data(item)
    if _pv is None or not _pv["fingerprint_match"]:
        return page("<div class=\"card\"><h1>Push BLOCKED - fingerprint mismatch</h1>"
                    "<p>The file changed after the audit. Drafts, Non-Production and the audit fingerprint do not match, "
                    "so nothing was written to Production. Go through the full cycle again - re-draft, re-audit, re-deploy, re-approve.</p>"
                    "<p><a href='/ticket?item=" + item + "'>Back to the ticket - see the red preview panel</a></p></div>", "Approve")
    shutil.copyfile(nonprod_file, prod_file)
    # v20: auto-run post-deploy verification right after the push, so
    # Shivoy does not need to click anything after approving. Same
    # read-only verifier as /verify; result recorded in the ticket
    # record only, and shown below and in Step 8.
    verify_result = run_verification(item)
    record_verification(item, verify_result)
    fp_short = lambda fp: fp[:12] + "..." if fp else "-"
    if verify_result["status"] == "VERIFIED":
        verify_html = ("<p><b>Post-deploy verification: VERIFIED.</b> security-auditor (read-only verifier) checked Drafts, "
                       "Non-Production and Production against the audit fingerprint - all match, "
                       + html.escape(fp_short(verify_result["prod_fp"])) + ", audit verdict PASS, Production content checks pass. "
                       "Verification run by security-auditor (read-only verifier), result recorded in the ticket record.</p>")
    else:
        verify_html = ("<p><b>Post-deploy verification: FLAGGED.</b> " + html.escape(verify_result["reason"]) + " "
                       "It goes through full cycle again - re-draft, re-audit, re-deploy, re-approve. "
                       "Verification run by security-auditor (read-only verifier), result recorded in the ticket record.</p>")
    body = ("<div class=\"card\"><h1>Pushed to Production - " + item + "</h1>\n"
            "<p>By: Shivoy Malhotra, role: human prod-deployer, group: prod-deployers</p>\n"
            "<p>What was pushed: the exact approved draft from Non-Production, fingerprint unchanged. Audit: AUDIT_PASSED, PASS / LOW.</p>\n"
            "<p>No agent deployed this. A human did, after human review.</p>\n"
            + verify_html +
            "<p><a href=\"/oci\">See it in OCI - Production, Created</a> | <a href=\"/\">Back to Screen 1</a></p></div>\n")
    body += how_ticket_moved_html(item)
    return page(body, "Pushed to Production")


@app.post("/verify", response_class=HTMLResponse)
def verify(request: Request, csrf_token: str = Form(""), item: str = Form("ITEM-003")):
    if not valid_csrf(request, csrf_token):
        return csrf_blocked_page()
    """v20: automated post-deploy verification, GET /verify?item=ITEM-xxx.
    Runs security-auditor in READ-ONLY verifier mode: reads the Drafts,
    Non-Production, Production and Audit-Results files, computes SHA256
    of each, compares them to each other and to the fingerprint stored
    in the audit yaml, and checks the Production file content with the
    same deterministic rules as the auditor. No Shim call, no write to
    any compartment - it still runs when the Shim is down. The result
    is recorded ONLY in the ticket record Tickets/<item>.yaml. No
    Production file yet: nothing to verify, nothing is recorded, Step 8
    stays WAITING."""
    item = (item or "").strip().upper() or "ITEM-003"
    if not valid_item_id(item):
        return page("<div class='card'><h1>BLOCKED - invalid item id</h1><p>Use ITEM-001 format.</p><p><a href='/'>Back</a></p></div>", "Verification")
    low = item.lower()
    prod_file = safe_item_path("Production", item, ".tf")
    if not prod_file.exists():
        body = """<div class="card"><h1>Nothing to verify - {}</h1>
<p>No Production file yet - Production/{}.tf does not exist, so there is nothing to verify. Post-deploy verification runs after a human approves and pushes to Production.</p>
<p>Verification run by security-auditor (read-only verifier), result recorded in the ticket record - nothing was recorded, because there was nothing to check.</p>
<p><a href="/">Back to dashboard</a></p></div>
""".format(item, low)
        body += how_ticket_moved_html(item)
        return page(body, "Nothing to verify")
    result = run_verification(item)
    record_verification(item, result)
    fp_short = lambda fp: fp[:12] + "..." if fp else "-"
    if result["status"] == "VERIFIED":
        head = "<h1>VERIFIED - " + item + "</h1>"
        verdict_line = ("<p><b>VERIFIED.</b> All three fingerprints match each other and match the audit fingerprint, "
                        "audit verdict PASS, Production content checks pass.</p>")
    else:
        head = "<h1>FLAGGED - " + item + "</h1>"
        verdict_line = ("<p><b>FLAGGED.</b> " + html.escape(result["reason"]) + " "
                        "It goes through full cycle again - re-draft, re-audit, re-deploy, re-approve.</p>")
    body = ('<div class="card">' + head
            + verdict_line
            + "<p>Verification run by security-auditor (read-only verifier), result recorded in the ticket record.</p>"
            + "<p>Drafts fingerprint: " + html.escape(fp_short(result["draft_fp"])) + "<br>"
            + "Non-Production fingerprint: " + html.escape(fp_short(result["nonprod_fp"])) + "<br>"
            + "Production fingerprint: " + html.escape(fp_short(result["prod_fp"])) + "<br>"
            + "Audit fingerprint: " + html.escape(fp_short(result["audit_fp"])) + "<br>"
            + "Audit verdict: " + html.escape(result["verdict"] or "-") + "<br>"
            + "Production content checks: " + html.escape("pass" if result["checks_passed"] else "fail") + "<br>"
            + "Run at: " + html.escape(result["time"]) + "</p>"
            + '<p><a href="/ticket?item=' + html.escape(item) + '">Ticket detail</a> | <a href="/">Back to dashboard</a></p></div>')
    body += how_ticket_moved_html(item)
    return page(body, "Verification - " + item)


@app.post("/run", response_class=HTMLResponse)
def run(request: Request, csrf_token: str = Form(""), ticket: str = Form("Create a private VCN"), item: str = Form("ITEM-003"), resource: str = Form("VCN"), target: str = Form("Non-Production"), vcn_cidr: str = Form("10.0.0.0/16"), subnet_cidr: str = Form("10.0.1.0/24"), public_ip: str = Form("No"), requester: str = Form("Shivoy Malhotra"), priority: str = Form("Low")):
    if not valid_csrf(request, csrf_token):
        return csrf_blocked_page()
    """v15: Jira is just a ticketing tool. It FIRST saves a ticket
    record to Tickets/<item>.yaml, so the ticket is visible even if
    it blocks, then hands it to the fixed workflow: ALWAYS
    infra-drafter drafts, security-auditor audits, infra-deployer-
    nonprod deploys. There is no assignee choice: the ticket is
    assigned internally to infra-drafter, who always drafts first.
    Every step goes through the Shim, and
    the Shim decision + reason is shown for each step and saved to
    the ticket record. A blocked step stops the flow."""
    agents, policies = load_data()
    parsed = parsed_policies(policies)
    item = (item or "").strip().upper() or "ITEM-002"
    if not valid_item_id(item):
        return page("<div class='card'><h1>Run BLOCKED - invalid item id</h1><p>Use ITEM-001 format.</p><p><a href='/'>Back</a></p></div>", "Run stopped")
    ticket = ticket.strip() or "Create a private VCN"
    steps = []
    # Jira records the ticket FIRST and saves Tickets/<item>.yaml, so
    # the ticket exists and is visible even if a Shim step blocks.
    # No assignee choice - the ticket is assigned internally to
    # infra-drafter, who always starts the workflow.
    assignee = "infra-drafter"
    ticket_reason = record_ticket(item, ticket, resource, target, vcn_cidr, subnet_cidr, public_ip, assignee, requester, priority)
    if ticket_reason.startswith("BLOCKED"):
        return page("<div class='card'><h1>Run BLOCKED - ticket intent frozen</h1><p>" + html.escape(ticket_reason) + "</p><p><a href='/'>Back</a></p></div>", "Run stopped")
    steps.append("<li><b>ticket</b> - Jira accepted, assigned to agent - workflow starts with infra-drafter - <span class='allow'>ACCEPTED</span> - " + ticket_reason + "</li>")

    drafter = agent_by_id(agents, "infra-drafter")
    auditor = agent_by_id(agents, "security-auditor")
    deployer = agent_by_id(agents, "infra-deployer-nonprod")
    # --- Shim gate: fail closed before any write. The ticket record
    # is already saved, so a Shim-down run still leaves a visible ticket.
    try:
        _status, health = shim_call("GET", "/health")
    except ShimNotRunning:
        update_ticket_status(item, "Shim not running - no writes, ticket saved", "Shim not running on http://127.0.0.1:8000")
        return shim_not_running_page()
    if health.get("version") != 6:
        update_ticket_status(item, "Shim not running - no writes, ticket saved", "Shim version is not 6")
        return shim_not_running_page()
    try:
        _s, intent_resp = shim_call("POST", "/register-intent", {"item": item})
    except ShimNotRunning:
        update_ticket_status(item, "Shim not running - no writes, ticket saved", "Shim not running on http://127.0.0.1:8000")
        return shim_not_running_page()
    if not intent_resp.get("allow"):
        reason = str(intent_resp.get("reason", "ticket intent registration failed"))
        update_ticket_status(item, "BLOCKED at ticket intent - no Shim write", reason)
        return page("<div class='card'><h1>Run BLOCKED - ticket intent</h1><p>" + html.escape(reason) + "</p><p><a href='/'>Back</a></p></div>", "Run stopped")
    steps.append("<li><b>ticket intent</b> - frozen and registered with Shim - <span class='allow'>ALLOW</span> - " + html.escape(str(intent_resp.get("intent_hash", ""))[:16]) + "...</li>")

    # Draft content reflects the ticket as given, so the Shim can
    # judge it: a compute ticket produces a compute draft (Shim
    # BLOCKs it), a public-IP ticket produces prohibit_public_ip =
    # false (Shim BLOCKs it), bad CIDRs stay in the draft (Shim
    # BLOCKs them). Jira does not rewrite or reject any of this.
    if resource not in ("VCN", "Subnet"):
        draft_text = COMPUTE_DRAFT_TF.format(item=item, ticket=ticket)
    else:
        try:
            draft_text = llm_draft_text(item, vcn_cidr, subnet_cidr, public_ip)
        except Exception as e:
            update_ticket_status(item, "BLOCKED at LLM drafter - no Shim write", str(e))
            return page("<div class=\"card\"><h1>Run stopped - LLM drafter BLOCKED</h1><p><b>Reason:</b> " + html.escape(str(e)) + "</p><p>No draft was sent to the Shim, nothing was written to Drafts. The ticket is saved in Tickets/" + html.escape(item.lower()) + ".yaml.</p><p><a href='/'>Back to dashboard</a></p>" + how_ticket_moved_html(item) + "</div>", "Run stopped")
    draft_name = item.lower() + ".tf"
    audit_name = item.lower() + ".yaml"

    # --- Step 1: draft, via Shim POST /write-draft, ALWAYS as
    # infra-drafter. There is no assignee choice: infra-drafter drafts
    # first, then the auditor audits. The token is minted server-side
    # only and never appears in HTML.
    try:
        draft_token = mint_token("infra-drafter", item, "write", "Drafts")
        _s, draft_resp = shim_call("POST", "/write-draft", {
            "agent_id": "infra-drafter", "item": item,
            "content": draft_text, "token": draft_token,
        })
    except ShimNotRunning:
        update_ticket_status(item, "Shim not running - no writes, ticket saved", "Shim not running on http://127.0.0.1:8000")
        return shim_not_running_page()
    except Exception as e:
        return page("<div class=\"card\"><h1>Run stopped</h1><p><b>Could not mint a token for infra-drafter:</b> " + str(e) + "</p><p><a href='/'>Back to dashboard</a></p>" + how_ticket_moved_html(item) + "</div>", "Run stopped")
    drafter_group = str(drafter.get("group")) if drafter else "-"
    steps.append(shim_step_line(
        "infra-drafter", "write draft to Drafts via Shim", draft_resp,
        "token sub=infra-drafter, group=" + drafter_group
        + " - fingerprint " + str(draft_resp.get("written_fingerprint") or "-"),
    ))
    if not draft_resp.get("allow"):
        update_ticket_status(item, "BLOCKED at Shim - draft step", str(draft_resp.get("reason") or ""))
        return page("<div class=\"card\"><h1>Run stopped - Shim BLOCKED the draft</h1><p><b>Shim reason:</b> " + str(draft_resp.get("reason")) + "</p><p>No audit was run, nothing was deployed. On Screen 2, OCI, this item shows Not created. Jira accepted the ticket - it is saved in Tickets/" + item.lower() + ".yaml and visible on the home page; the block happened at the Shim, the entry gate.</p><p><a href='/'>Back to dashboard</a></p>" + how_ticket_moved_html(item) + "</div>", "Run stopped")
    update_ticket_status(item, "Drafted - waiting for audit", str(draft_resp.get("reason") or ""))

    # --- Step 2: audit. Deterministic checks run locally (no LLM decides),
    # then the verdict is written via Shim POST /write-audit. ---
    draft_file = safe_item_path("Drafts", item, ".tf")
    audited_text = draft_file.read_text(encoding="utf-8")
    audited_fingerprint = hashlib.sha256(draft_file.read_bytes()).hexdigest()
    checks, passed = audit_draft_checks(audited_text, vcn_cidr, subnet_cidr, public_ip)
    verdict = "PASS" if passed else "FAIL"
    impact = "LOW" if passed else "HIGH"
    try:
        auditor_token = mint_token("security-auditor", item, "write", "Audit-Results")
        _s, audit_resp = shim_call("POST", "/write-audit", {
            "agent_id": "security-auditor", "item": item,
            "verdict": verdict, "impact": impact,
            "checks": checks, "fingerprint": audited_fingerprint,
            "token": auditor_token,
        })
    except ShimNotRunning:
        return shim_not_running_page()
    except Exception as e:
        return page("<div class=\"card\"><h1>Run stopped</h1><p><b>Could not mint a token for security-auditor:</b> " + str(e) + "</p><p><a href='/'>Back to dashboard</a></p>" + how_ticket_moved_html(item) + "</div>", "Run stopped")
    auditor_group = str(auditor.get("group")) if auditor else "-"
    steps.append(shim_step_line(
        "security-auditor", "audit draft, " + verdict + "/" + impact + " via Shim", audit_resp,
        "token sub=security-auditor, group=" + auditor_group
        + " - checks: " + str(checks)
        + " - fingerprint " + str(audit_resp.get("written_fingerprint") or "-"),
    ))
    if not audit_resp.get("allow"):
        update_ticket_status(item, "BLOCKED at Shim - audit step", str(audit_resp.get("reason") or ""))
        return page("<div class=\"card\"><h1>Run stopped - Shim BLOCKED the audit</h1><p><b>Shim reason:</b> " + str(audit_resp.get("reason")) + "</p><p>Nothing was deployed. The draft stays in Drafts for inspection; no Non-Production copy was made. The ticket is saved in Tickets/" + item.lower() + ".yaml and visible on the home page.</p><p><a href='/'>Back to dashboard</a></p>" + how_ticket_moved_html(item) + "</div>", "Run stopped")
    if not passed:
        failed = [k for k, v in checks.items() if not v]
        update_ticket_status(item, "Audit FAILED", "Audit FAILED. Failed checks: " + ", ".join(failed))
        return page("<div class=\"card\"><h1>Run stopped - audit failed</h1><p><b>Audit FAILED.</b> Failed checks: " + ", ".join(failed) + ". A draft that is not for networking - for example a compute draft with oci_core_instance - FAILs the audit, so nothing is deployed to Non-Production. The audit result was written by the Shim as AUDIT_FAILED; no Non-Production copy was made.</p><p><a href='/'>Back to dashboard</a></p>" + how_ticket_moved_html(item) + "</div>", "Run stopped")
    update_ticket_status(item, "Audited - waiting for deploy", "AUDIT_PASSED, PASS / LOW")
    audit_data = audit_resp.get("audit") or {}
    audit_text = "item: {}\ndrafted_by: {}\naudited_by: {}\nverdict: {}\nimpact: {}\nstatus: {}\nchecks:\n".format(
        item, audit_data.get("drafted_by", "infra-drafter"), "security-auditor",
        verdict, impact, "AUDIT_PASSED",
    )
    for k, v in checks.items():
        audit_text += "  {}: {}\n".format(k, "pass" if v else "fail")
    audit_text += "fingerprint: " + str(audit_data.get("fingerprint") or audit_resp.get("written_fingerprint") or "") + "\n"

    # --- Step 3: deploy to Non-Production, via Shim. ---
    try:
        deployer_token = mint_token("infra-deployer-nonprod", item, "write", "Non-Production")
        _s, fp_resp = shim_call("GET", "/fingerprint?item=" + item)
        fingerprint = fp_resp.get("draft_fingerprint")
        _s, deploy_resp = shim_call("POST", "/deploy", {
            "agent_id": "infra-deployer-nonprod", "item": item,
            "fingerprint": fingerprint or "", "token": deployer_token,
        })
    except ShimNotRunning:
        return shim_not_running_page()
    except Exception as e:
        return page("<div class=\"card\"><h1>Run stopped</h1><p><b>Could not mint a token for infra-deployer-nonprod:</b> " + str(e) + "</p><p><a href='/'>Back to dashboard</a></p>" + how_ticket_moved_html(item) + "</div>", "Run stopped")
    deployer_group = str(deployer.get("group")) if deployer else "-"
    steps.append(shim_step_line(
        "infra-deployer-nonprod", "deploy to Non-Production via Shim", deploy_resp,
        "token sub=infra-deployer-nonprod, group=" + deployer_group
        + " - fingerprint presented " + str(deploy_resp.get("fingerprint_presented") or "-")
        + " vs expected " + str(deploy_resp.get("fingerprint_expected") or "-")
        + " - written fingerprint " + str(deploy_resp.get("written_fingerprint") or "-"),
    ))
    if not deploy_resp.get("allow"):
        update_ticket_status(item, "BLOCKED at Shim - deploy step", str(deploy_resp.get("reason") or ""))
        return page("<div class=\"card\"><h1>Run stopped - Shim BLOCKED the deploy</h1><p><b>Shim reason:</b> " + str(deploy_resp.get("reason")) + "</p><p>Nothing was deployed to Non-Production. The ticket is saved in Tickets/" + item.lower() + ".yaml and visible on the home page.</p><p><a href='/'>Back to dashboard</a></p>" + how_ticket_moved_html(item) + "</div>", "Run stopped")
    update_ticket_status(item, "Run complete - in Non-Production, Production BLOCK at Shim (human required)", str(deploy_resp.get("reason") or ""))

    # --- Step 4: Production, via a Shim /check. No agent deploys to
    # Production - the Shim BLOCKs this by policy (no group holds a
    # policy to write Production as an agent). A human must approve
    # and push it, via /approve. This is a Shim decision, not a Jira
    # or dashboard decision. ---
    try:
        prod_token = mint_token("infra-deployer-nonprod", item, "write", "Production")
        _s, prod_resp = shim_call("POST", "/check", {
            "agent_id": "infra-deployer-nonprod", "action": "write",
            "compartment": "Production", "resource": "",
            "token": prod_token, "item": item, "fingerprint": "",
        })
    except ShimNotRunning:
        return shim_not_running_page()
    steps.append(shim_step_line(
        "infra-deployer-nonprod", "deploy to Production via Shim", prod_resp,
        "STOPPED - no agent deploys to Production. Human approval and human prod-deployer required.",
    ))
    # v24: run complete - redirect to the Ticket flow screen for this
    # item (/ticket?item=ITEM-xxx), which shows the 8-box diagram,
    # the approval notification and the Look buttons.
    return RedirectResponse(url="/ticket?item=" + item, status_code=303)
