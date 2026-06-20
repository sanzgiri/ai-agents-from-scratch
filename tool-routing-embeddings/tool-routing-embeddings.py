"""
Example 15: Tool Routing with Embeddings - IT helpdesk agent

An agent with 12 tools uses a small embedding model to pre-filter
which tools are exposed to the chat LLM for each user request.
Routing is "RAG for tools": exemplar phrases are the documents,
the user message is the query, and cosine similarity is retrieval.

Run:
    python tool-routing-embeddings/tool-routing-embeddings.py
"""

from llama_cpp import Llama
from pathlib import Path
import json
import math
import random
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

# Get the directory of the current file
current_dir = Path(__file__).parent

MODELS_DIR = current_dir / ".." / "models"
CHAT_MODEL_PATH = str(MODELS_DIR / "Qwen3-1.7B-Q8_0.gguf")
EMBED_MODEL_PATH = str(MODELS_DIR / "bge-small-en-v1.5-q8_0.gguf")


# ─── Cosine similarity ──────────────────────────────────────────────────────

def cosine_similarity(vec_a: list, vec_b: list) -> float:
    """Compute cosine similarity between two vectors."""
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def score_tools(query_embedding: list, exemplar_rows: list) -> dict:
    """
    Compute max cosine similarity between the query and every exemplar for each tool.
    Using max (not mean) means a single strong exemplar match keeps a tool competitive.
    """
    max_by_tool = {}
    for row in exemplar_rows:
        sim = cosine_similarity(query_embedding, row["embedding"])
        prev = max_by_tool.get(row["tool_key"], float("-inf"))
        if sim > prev:
            max_by_tool[row["tool_key"]] = sim
    return max_by_tool


def select_tool_keys(scores: dict, k: int, always_include: set) -> set:
    """
    Select which tool keys to expose: top-k by score plus always-include set.
    Always-include tools do not consume a retrieval slot.
    """
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    out = set(always_include)
    for key, _ in ranked:
        if len(out) >= len(always_include) + k:
            break
        if key in always_include:
            continue
        out.add(key)
    return out


# ─── Tool catalog (12 IT helpdesk tools) ────────────────────────────────────


def check_network_connectivity(target: str = "8.8.8.8") -> str:
    return json.dumps({"target": target, "ping_ms": 24, "packet_loss_pct": 0, "dns_resolution": "ok", "status": "connected"})


def check_vpn_status(username: str = "current_user") -> str:
    return json.dumps({
        "username": username, "vpn_client": "Cisco AnyConnect 4.10", "connected": False,
        "last_connected": "2026-05-14T09:31:00Z",
        "error": "Authentication timeout - check MFA token or try reconnecting", "profile": "Corp-HQ"
    })


def get_system_logs(severity: str = "error", last_hours: int = 24) -> str:
    return json.dumps({
        "severity": severity, "last_hours": last_hours, "log_count": 7,
        "top_events": [
            {"time": "2026-05-15T06:12Z", "source": "Kernel-Power", "id": 41, "message": "System did not shut down cleanly"},
            {"time": "2026-05-15T07:44Z", "source": "Application Error", "id": 1000, "message": "nvlddmkm.sys - display driver crash"},
            {"time": "2026-05-15T11:02Z", "source": "Disk", "id": 11, "message": "I/O error on drive C:"},
        ]
    })


def check_disk_space() -> str:
    return json.dumps({
        "drives": [
            {"drive": "C:", "total_gb": 256, "used_gb": 238, "free_gb": 18, "pct_used": 93},
            {"drive": "D:", "total_gb": 1024, "used_gb": 310, "free_gb": 714, "pct_used": 30},
        ],
        "warning": "C: is critically full (93%). Cleanup or expansion required."
    })


def get_installed_software(filter_name: str = "") -> str:
    all_apps = [
        {"name": "Microsoft 365", "version": "16.0.17231.20194"},
        {"name": "Google Chrome", "version": "124.0.6367.82"},
        {"name": "Zoom", "version": "5.17.6"},
        {"name": "Adobe Acrobat", "version": "24.002.20857"},
        {"name": "Slack", "version": "4.36.142"},
        {"name": "7-Zip", "version": "24.06"},
    ]
    apps = [a for a in all_apps if filter_name.lower() in a["name"].lower()] if filter_name else all_apps
    return json.dumps({"filter": filter_name or "none", "apps": apps})


def get_user_account(username: str) -> str:
    return json.dumps({
        "username": username, "status": "locked",
        "locked_reason": "Failed login attempts exceeded (5/5)",
        "last_login": "2026-05-15T08:17Z",
        "groups": ["Domain Users", "VPN_Access", "Office365_E3"], "mfa_enabled": True
    })


def reset_password(username: str, method: str = "email") -> str:
    return json.dumps({
        "username": username, "reset_initiated": True, "method": method,
        "sent_to": "j***@company.com", "expires_in_minutes": 30, "also_unlocked": True
    })


def run_diagnostic(test: str) -> str:
    results = {
        "memory": {"passed": True, "errors": 0, "tested_mb": 16384},
        "gpu": {"passed": False, "driver": "nvlddmkm.sys", "recommendation": "Update or roll back GPU driver"},
        "startup": {"passed": True, "boot_time_s": 38, "top_slow": ["antivirus_service (12s)", "teams_updater (8s)"]},
        "storage": {"passed": False, "bad_sectors": 3, "drive": "C:", "recommendation": "Back up data and replace drive soon"},
    }
    return json.dumps({"test": test, "result": results.get(test, {"error": "Unknown test name"})})


def get_hardware_info() -> str:
    return json.dumps({
        "cpu": "Intel Core i7-12700H", "ram_gb": 16,
        "gpu": "NVIDIA GeForce RTX 3060 (driver 551.61)",
        "storage": [{"type": "NVMe SSD", "model": "Samsung PM9A1", "size_gb": 256}],
        "os": "Windows 11 Pro 23H2", "serial": "5CG2291RTY"
    })


def restart_service(service_name: str) -> str:
    return json.dumps({
        "service_name": service_name, "restarted": True,
        "previous_state": "running", "new_state": "running",
        "message": f'Service "{service_name}" stopped and restarted successfully'
    })


def create_support_ticket(summary: str, priority: str, category: str) -> str:
    ticket_id = f"INC-{100000 + random.randint(0, 899999)}"
    return json.dumps({
        "ticket_id": ticket_id, "summary": summary, "priority": priority,
        "category": category, "assigned_to": "IT Support Queue",
        "estimated_response_hours": 1 if priority == "critical" else 4 if priority == "high" else 24,
        "status": "open"
    })


def escalate_to_specialist(team: str, reason: str) -> str:
    return json.dumps({
        "escalated": True, "team": team, "reason": reason,
        "contact": f"{team}-team@company.com", "response_sla_hours": 2
    })


# Tool registry mapping tool keys to (function, definition)
ALL_TOOL_FUNCTIONS = {
    "checkNetworkConnectivity": check_network_connectivity,
    "checkVPNStatus": check_vpn_status,
    "getSystemLogs": get_system_logs,
    "checkDiskSpace": check_disk_space,
    "getInstalledSoftware": get_installed_software,
    "getUserAccount": get_user_account,
    "resetPassword": reset_password,
    "runDiagnostic": run_diagnostic,
    "getHardwareInfo": get_hardware_info,
    "restartService": restart_service,
    "createSupportTicket": create_support_ticket,
    "escalateToSpecialist": escalate_to_specialist,
}

ALL_TOOL_DEFINITIONS = [
    {"name": "checkNetworkConnectivity", "description": "Run a network connectivity diagnostic: ping test, packet loss, latency.",
     "parameters": {"type": "object", "properties": {"target": {"type": "string", "description": "IP or hostname (default: 8.8.8.8)"}}}},
    {"name": "checkVPNStatus", "description": "Check VPN client status, active profile, and tunnel health.",
     "parameters": {"type": "object", "properties": {"username": {"type": "string", "description": "Username (optional)"}}}},
    {"name": "getSystemLogs", "description": "Fetch recent system event logs or crash logs for a given severity.",
     "parameters": {"type": "object", "properties": {"severity": {"type": "string"}, "last_hours": {"type": "number"}}}},
    {"name": "checkDiskSpace", "description": "Check disk usage on all local drives and flag critically full ones.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "getInstalledSoftware", "description": "List installed applications and version numbers.",
     "parameters": {"type": "object", "properties": {"filter_name": {"type": "string", "description": "Optional name filter"}}}},
    {"name": "getUserAccount", "description": "Look up user account status in Active Directory: active/locked, last login, groups.",
     "parameters": {"type": "object", "properties": {"username": {"type": "string"}}, "required": ["username"]}},
    {"name": "resetPassword", "description": "Initiate a password reset for a user via email or SMS.",
     "parameters": {"type": "object", "properties": {"username": {"type": "string"}, "method": {"type": "string"}}, "required": ["username"]}},
    {"name": "runDiagnostic", "description": "Run a hardware/software diagnostic: 'memory', 'gpu', 'startup', or 'storage'.",
     "parameters": {"type": "object", "properties": {"test": {"type": "string"}}, "required": ["test"]}},
    {"name": "getHardwareInfo", "description": "Return hardware specs: CPU, RAM, GPU, storage, OS version, serial.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "restartService", "description": "Restart a named Windows service or background process.",
     "parameters": {"type": "object", "properties": {"service_name": {"type": "string"}}, "required": ["service_name"]}},
    {"name": "createSupportTicket", "description": "Open a helpdesk incident ticket with summary, priority, and category.",
     "parameters": {"type": "object", "properties": {"summary": {"type": "string"}, "priority": {"type": "string"}, "category": {"type": "string"}}, "required": ["summary", "priority", "category"]}},
    {"name": "escalateToSpecialist", "description": "Escalate to a specialist team: security, networking, hardware, cloud, or accounts.",
     "parameters": {"type": "object", "properties": {"team": {"type": "string"}, "reason": {"type": "string"}}, "required": ["team", "reason"]}},
]


def execute_tool_call(function_name: str, arguments: dict) -> str:
    """Execute a tool call by name."""
    fn = ALL_TOOL_FUNCTIONS.get(function_name)
    if not fn:
        return json.dumps({"error": f"Unknown tool: {function_name}"})

    # Map arguments to function parameters
    import inspect
    sig = inspect.signature(fn)
    kwargs = {}
    for param_name in sig.parameters:
        if param_name in arguments:
            kwargs[param_name] = arguments[param_name]
    return fn(**kwargs)


# ─── Exemplars ───────────────────────────────────────────────────────────────

EXEMPLARS = [
    {"tool_key": "checkNetworkConnectivity", "text": "browser not loading any sites, ethernet or wifi down"},
    {"tool_key": "checkNetworkConnectivity", "text": "ping test to verify DNS and packet loss to the gateway"},
    {"tool_key": "checkNetworkConnectivity", "text": "internet completely unresponsive on this workstation"},
    {"tool_key": "checkVPNStatus", "text": "remote tunnel to corporate network not establishing from outside office"},
    {"tool_key": "checkVPNStatus", "text": "VPN client shows disconnected even after entering valid credentials"},
    {"tool_key": "checkVPNStatus", "text": "AnyConnect auth keeps timing out when working remotely"},
    {"tool_key": "getSystemLogs", "text": "machine rebooting spontaneously, check windows event viewer errors"},
    {"tool_key": "getSystemLogs", "text": "application crash dump and kernel panic trace from yesterday"},
    {"tool_key": "getSystemLogs", "text": "blue screen stop code recorded in system event log"},
    {"tool_key": "checkDiskSpace", "text": "C drive almost full, showing low storage warning in taskbar"},
    {"tool_key": "checkDiskSpace", "text": "not enough free space to download and install a software update"},
    {"tool_key": "checkDiskSpace", "text": "disk capacity usage across all local volumes"},
    {"tool_key": "getInstalledSoftware", "text": "which Office version is on this PC, need version number"},
    {"tool_key": "getInstalledSoftware", "text": "check if a specific application is installed and its build"},
    {"tool_key": "getInstalledSoftware", "text": "software inventory audit listing all installed programs"},
    {"tool_key": "getUserAccount", "text": "account suspended or locked in Active Directory after failed logins"},
    {"tool_key": "getUserAccount", "text": "verify user permissions and group membership in the directory"},
    {"tool_key": "getUserAccount", "text": "sign-in blocked, need to confirm account standing"},
    {"tool_key": "resetPassword", "text": "forgot domain credentials and cannot log into Windows workstation"},
    {"tool_key": "resetPassword", "text": "send password reset link to user to restore access"},
    {"tool_key": "resetPassword", "text": "credentials expired or unknown, need to set a new passphrase"},
    {"tool_key": "runDiagnostic", "text": "full hardware test to scan memory modules for bit errors"},
    {"tool_key": "runDiagnostic", "text": "GPU driver keeps crashing, need diagnostic to confirm fault"},
    {"tool_key": "runDiagnostic", "text": "identify hardware faults on this machine with diagnostic tool"},
    {"tool_key": "getHardwareInfo", "text": "retrieve processor and RAM specs for a compatibility check"},
    {"tool_key": "getHardwareInfo", "text": "serial number and graphics card model for asset management"},
    {"tool_key": "getHardwareInfo", "text": "full hardware spec sheet of this laptop"},
    {"tool_key": "restartService", "text": "print spooler stuck in hung state, needs to be cycled"},
    {"tool_key": "restartService", "text": "Windows Update service is frozen and won't respond"},
    {"tool_key": "restartService", "text": "kill and restart a misbehaving background system daemon"},
    {"tool_key": "createSupportTicket", "text": "open a new helpdesk incident so this issue gets tracked"},
    {"tool_key": "createSupportTicket", "text": "log a ticket to queue this for formal resolution and follow-up"},
    {"tool_key": "createSupportTicket", "text": "create a formal IT request documenting the problem"},
    {"tool_key": "escalateToSpecialist", "text": "first-line support cannot fix this, needs specialist team"},
    {"tool_key": "escalateToSpecialist", "text": "hand off to security team for potential intrusion investigation"},
    {"tool_key": "escalateToSpecialist", "text": "escalate to networking engineer for deep infrastructure issue"},
]

# ─── Demo prompts ────────────────────────────────────────────────────────────

DEMO_VPN = (
    "Working from the café today and the Cisco client just spins on 'Connecting…' then times out. "
    "Office Wi-Fi was fine yesterday."
)

DEMO_LOCKED = (
    "I typed my Windows password incorrectly a few too many times this morning. "
    "Now it refuses to accept any credentials at all."
)

DEMO_CRASHING_PC = (
    "Laptop crashed twice today with a flash of blue then auto-restart. "
    "I want to see what errors were recorded AND run a hardware check to rule out a physical fault."
)

DEMO_DISK_AND_SOFTWARE = (
    "The quarterly security patch installer fails immediately with an insufficient-space error. "
    "On a separate note, can you confirm which version of Microsoft Office I currently have installed?"
)

DEMO_VPN_AND_LOCKED_K1 = (
    "My VPN keeps rejecting my authentication since early this morning - I desperately need that tunnel back up for a call. "
    "Also, separately, Windows won't accept my login password anymore."
)

# ─── Initialize models ──────────────────────────────────────────────────────

print("Loading chat model...")
chat_model = Llama(
    model_path=CHAT_MODEL_PATH,
    n_ctx=4096,
    verbose=False
)

print("Loading embedding model...")
embed_model = Llama(
    model_path=EMBED_MODEL_PATH,
    n_ctx=512,
    embedding=True,
    verbose=False
)

# ─── Pre-compute exemplar embeddings ─────────────────────────────────────────

print(f"Embedding {len(EXEMPLARS)} exemplars with {Path(EMBED_MODEL_PATH).name} ...")
exemplar_rows = []
for exemplar in EXEMPLARS:
    response = embed_model.create_embedding(exemplar["text"])
    embedding = response["data"][0]["embedding"]
    exemplar_rows.append({
        "tool_key": exemplar["tool_key"],
        "exemplar_text": exemplar["text"],
        "embedding": embedding
    })

all_keys = list(ALL_TOOL_FUNCTIONS.keys())
print(f"Indexed {len(exemplar_rows)} exemplars across {len(all_keys)} tools.\n")


# ─── Routing runner ──────────────────────────────────────────────────────────

def run_with_routing(user_prompt: str, retrieval_k: int, label: str,
                     always_include: set = None):
    """Route tools based on embedding similarity, then run chat."""
    always_include = always_include or set()

    print("─" * 72)
    print(f"Case: {label}")
    print(f"User: {user_prompt}\n")

    # Embed the query
    query_response = embed_model.create_embedding(user_prompt)
    query_embedding = query_response["data"][0]["embedding"]

    # Score and select tools
    scores = score_tools(query_embedding, exemplar_rows)
    selected_keys = select_tool_keys(scores, retrieval_k, always_include)

    # Print similarity table (top 6)
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    print("Similarity scores:")
    for key, sim in ranked[:6]:
        tick = "✓" if key in selected_keys else " "
        bar = "█" * round(sim * 24)
        bar = bar.ljust(24)
        pinned = " [pinned]" if key in always_include else ""
        print(f"  [{tick}] {key:<28} {sim:.4f}  {bar}{pinned}")
    if len(ranked) > 6:
        print(f"       … ({len(ranked) - 6} more tools not shown)")

    selected_list = list(selected_keys)
    print(f"\n[routing] k={retrieval_k}  alwaysInclude=[{', '.join(always_include) or 'none'}]"
          f"  →  {len(selected_list)}/{len(all_keys)} tools exposed: {', '.join(selected_list)}\n")

    # Build tool definitions for selected tools only
    selected_tools = [t for t in ALL_TOOL_DEFINITIONS if t["name"] in selected_keys]

    # Run chat with selected tools
    system_prompt = (
        "You are a concise IT helpdesk assistant. When a tool can diagnose or resolve the issue, call it immediately.\n"
        "Report tool results clearly in 2-3 sentences and recommend the next step.\n"
        "If a tool needed to answer part of the request is not available, say so in one sentence without guessing.\n"
        "Do not invent diagnostic results."
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    response = chat_model.create_chat_completion(
        messages=messages,
        tools=selected_tools,
        tool_choice="auto",
        max_tokens=1200,
        temperature=0
    )

    message = response["choices"][0]["message"]

    # Handle tool calls
    if "tool_calls" in message and message["tool_calls"]:
        messages.append(message)
        for tool_call in message["tool_calls"]:
            fn_name = tool_call["function"]["name"]
            fn_args = json.loads(tool_call["function"]["arguments"]) if tool_call["function"]["arguments"] else {}
            fn_result = execute_tool_call(fn_name, fn_args)
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "content": fn_result
            })

        final_response = chat_model.create_chat_completion(
            messages=messages,
            tools=selected_tools,
            max_tokens=1200,
            temperature=0
        )
        answer = final_response["choices"][0]["message"].get("content", "").strip()
    else:
        answer = message.get("content", "").strip()

    print("ASSISTANT:", answer or "(empty)")
    print()


# ─── Demo cases ──────────────────────────────────────────────────────────────

run_with_routing(DEMO_VPN, retrieval_k=1,
                 label="Single intent - VPN failure (k=1 exposes only best-match tool)")

run_with_routing(DEMO_LOCKED, retrieval_k=1,
                 label="Single intent - locked account (k=1, different semantic cluster)")

run_with_routing(DEMO_CRASHING_PC, retrieval_k=2,
                 label="Dual intent - crashing PC: k=2 retrieves logs + hardware diagnostic")

run_with_routing(DEMO_DISK_AND_SOFTWARE, retrieval_k=2,
                 label="Dual intent - disk full + software version: k=2 retrieves both clusters")

run_with_routing(DEMO_VPN_AND_LOCKED_K1, retrieval_k=1,
                 label="Dual intent - VPN + locked account, k=1: recall failure (account tool missing)")

run_with_routing(DEMO_VPN_AND_LOCKED_K1, retrieval_k=1,
                 always_include={"getUserAccount"},
                 label="Dual intent - same query, k=1 + pinned getUserAccount: both intents covered")
