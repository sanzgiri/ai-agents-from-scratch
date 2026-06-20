"""
Example 11: Comprehensive error handling patterns for agent interactions

Demonstrates:
- Standardized error types for LLM calls, tool execution, and agent workflows
- Recovery strategies (retry/backoff/jitter, timeouts, fallbacks, graceful degradation)
- User-friendly error messages with correlation IDs

Run:
    python error-handling/error-handling.py
"""

from llama_cpp import Llama
from pathlib import Path
import json
import uuid
import time
import random
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

# Get the directory of the current file
current_dir = Path(__file__).parent

# -----------------------------------------------------------------------------
# Error taxonomy (standardized error types)
# -----------------------------------------------------------------------------


class AppError(Exception):
    """Base application error with machine-readable code and user message."""

    def __init__(self, code: str, message: str, user_message: str = None,
                 retryable: bool = False, details: dict = None, cause: Exception = None):
        super().__init__(message)
        self.code = code
        self.user_message = user_message or "Something went wrong. Please try again."
        self.retryable = retryable
        self.details = details or {}
        self.cause = cause


class ValidationError(AppError):
    def __init__(self, message: str, user_message: str = None, details: dict = None, cause: Exception = None):
        super().__init__(
            "VALIDATION_ERROR", message,
            user_message=user_message or "I couldn't understand that request. Please rephrase and try again.",
            retryable=False, details=details, cause=cause
        )


class LLMCallError(AppError):
    def __init__(self, message: str, model: str = None, user_message: str = None,
                 retryable: bool = True, details: dict = None, cause: Exception = None):
        super().__init__(
            "LLM_CALL_FAILED", message,
            user_message=user_message or "I'm having trouble generating a response right now. Please try again in a moment.",
            retryable=retryable, details=details, cause=cause
        )
        self.model = model


class ToolExecutionError(AppError):
    def __init__(self, tool_name: str, message: str, user_message: str = None,
                 retryable: bool = False, details: dict = None, cause: Exception = None):
        super().__init__(
            "TOOL_EXECUTION_FAILED", message,
            user_message=user_message or f'I couldn\'t run the tool "{tool_name}" successfully. You can try again.',
            retryable=retryable, details={"tool_name": tool_name, **(details or {})}, cause=cause
        )
        self.tool_name = tool_name


class AgentWorkflowError(AppError):
    def __init__(self, step: str, message: str, user_message: str = None,
                 retryable: bool = False, details: dict = None, cause: Exception = None):
        super().__init__(
            "AGENT_WORKFLOW_FAILED", message,
            user_message=user_message or "I ran into a problem while completing your request. Please try again.",
            retryable=retryable, details={"step": step, **(details or {})}, cause=cause
        )
        self.step = step


# -----------------------------------------------------------------------------
# Recovery utilities
# -----------------------------------------------------------------------------


def sleep(seconds: float):
    time.sleep(seconds)


def with_timeout(fn, timeout_seconds: float, label: str = "operation"):
    """Execute a function with a timeout (simplified synchronous version)."""
    import signal

    def handler(signum, frame):
        raise AppError(
            "TIMEOUT", f"{label} timed out after {timeout_seconds}s",
            user_message="This is taking too long. Please try again.",
            retryable=True, details={"label": label, "timeout": timeout_seconds}
        )

    # On platforms that support SIGALRM
    try:
        old_handler = signal.signal(signal.SIGALRM, handler)
        signal.alarm(int(timeout_seconds))
        try:
            result = fn()
            signal.alarm(0)
            return result
        except Exception:
            signal.alarm(0)
            raise
        finally:
            signal.signal(signal.SIGALRM, old_handler)
    except (AttributeError, ValueError):
        # SIGALRM not available (e.g., Windows) - just call without timeout
        return fn()


def normalize_unknown_error(err: Exception) -> AppError:
    if isinstance(err, AppError):
        return err
    return AppError(
        "UNKNOWN_ERROR", "Unknown error",
        user_message="Something went wrong. Please try again.",
        retryable=False, details={"original_name": type(err).__name__, "original_message": str(err)},
        cause=err
    )


def classify_error(err: Exception) -> dict:
    error = normalize_unknown_error(err)
    return {
        "error": error,
        "retryable": isinstance(error, AppError) and error.retryable,
        "type": error.code,
    }


def jittered_backoff_delay(attempt: int, base_delay: float = 0.2, max_delay: float = 3.0) -> float:
    exp = min(max_delay, base_delay * 2 ** (attempt - 1))
    jitter = random.uniform(0, max(0.01, exp * 0.25))
    return exp + jitter


def with_retries(fn, retries: int = 2, base_delay: float = 0.2, max_delay: float = 3.0,
                 label: str = "operation", retry_on=None):
    """Execute a function with retries and exponential backoff."""
    if retry_on is None:
        retry_on = lambda err: classify_error(err)["retryable"]

    max_attempts = retries + 1
    last_err = None

    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except Exception as err:
            last_err = err
            if attempt == max_attempts or not retry_on(err):
                break
            delay = jittered_backoff_delay(attempt, base_delay, max_delay)
            print(f"[retry] {label} failed (attempt {attempt}/{max_attempts}). Retrying in {delay:.0f}ms.")
            sleep(delay)

    raise last_err


def format_user_facing_error(err: Exception, correlation_id: str) -> str:
    if isinstance(err, AppError):
        return f"{err.user_message}\n\n(Reference: {correlation_id})"
    return f"Something went wrong. Please try again.\n\n(Reference: {correlation_id})"


def print_agent_workflow_error_banner(err: AgentWorkflowError, correlation_id: str):
    divider = "═" * 72
    rule = "─" * 72
    cause = f"{type(err.cause).__name__}: {err.cause}" if isinstance(err.cause, Exception) else str(err.cause) if err.cause else "(none)"

    print(f"\n{divider}", file=sys.stderr)
    print(" AGENT WORKFLOW FAILED", file=sys.stderr)
    print(divider, file=sys.stderr)
    print(f" Step:           {err.step}", file=sys.stderr)
    print(f" Code:           {err.code}", file=sys.stderr)
    print(f" Correlation ID: {correlation_id}", file=sys.stderr)
    print(f" User-facing:    {err.user_message}", file=sys.stderr)
    print(rule, file=sys.stderr)
    print(f" Developer msg:  {err}", file=sys.stderr)
    if err.details:
        print(f" Details: {err.details}", file=sys.stderr)
    print(f" Cause:          {cause}", file=sys.stderr)
    print(f"{divider}\n", file=sys.stderr)


# -----------------------------------------------------------------------------
# Tooling (simulate realistic tool failures + fallback)
# -----------------------------------------------------------------------------

SIMULATION = {
    "force_not_found": {"u_999"},
    "force_primary_and_fallback_fail": {"u_777"},
}


def fetch_user_from_primary(user_id: str) -> dict:
    r = random.random()
    sleep(0.08)

    if user_id in SIMULATION["force_not_found"]:
        raise ToolExecutionError(
            "fetch_user_from_primary", "User not found",
            user_message=f'I couldn\'t find a user with id "{user_id}". Check the id and try again.',
            retryable=False, details={"user_id": user_id}
        )

    if user_id in SIMULATION["force_primary_and_fallback_fail"]:
        raise ToolExecutionError(
            "fetch_user_from_primary", "Primary service temporarily overloaded",
            user_message="I couldn't reach the user service just now. I'll retry.",
            retryable=True, details={"user_id": user_id, "demo": True}
        )

    if r < 0.2:
        raise ToolExecutionError(
            "fetch_user_from_primary", "Network error while fetching user profile",
            user_message="I couldn't reach the user service just now. I'll retry.",
            retryable=True, details={"user_id": user_id}
        )

    from datetime import datetime, timedelta
    return {
        "user_id": user_id,
        "name": "Alex Developer",
        "role": "Software Engineer",
        "last_login_iso": (datetime.now() - timedelta(hours=6)).isoformat(),
        "source": "primary",
    }


def fetch_user_from_fallback(user_id: str) -> dict:
    sleep(0.06)

    if user_id in SIMULATION["force_primary_and_fallback_fail"]:
        raise ToolExecutionError(
            "fetch_user_from_fallback", "Fallback service unavailable",
            user_message="The backup profile service is down. Try again later.",
            retryable=False, details={"user_id": user_id, "demo": True}
        )

    return {
        "user_id": user_id,
        "name": "Alex Developer",
        "role": "Engineer",
        "last_login_iso": None,
        "source": "fallback",
    }


# -----------------------------------------------------------------------------
# LLM + agent workflow
# -----------------------------------------------------------------------------

llama_model = Llama(
    model_path=str(current_dir / ".." / "models" / "Qwen3-1.7B-Q8_0.gguf"),
    n_ctx=2000,
    verbose=False
)

system_prompt = """You are a helpful software engineering assistant.

You can call tools to fetch user profile data.
If the primary tool fails, try the fallback tool.
When you answer the user:
- be concise
- include the user id you used
- if the data came from fallback, mention it clearly
"""

# Function definitions for the model
functions = [
    {
        "name": "fetch_user_from_primary",
        "description": "Fetch a user profile from the primary user service",
        "parameters": {
            "type": "object",
            "properties": {
                "user_id": {"type": "string", "description": "User id, e.g. u_123"}
            },
            "required": ["user_id"]
        }
    },
    {
        "name": "fetch_user_from_fallback",
        "description": "Fetch a user profile from the fallback user service (less detailed but more reliable)",
        "parameters": {
            "type": "object",
            "properties": {
                "user_id": {"type": "string", "description": "User id, e.g. u_123"}
            },
            "required": ["user_id"]
        }
    }
]


def execute_function_call(function_name: str, arguments: dict) -> str:
    """Execute a function call based on the function name."""
    func_map = {
        "fetch_user_from_primary": lambda args: fetch_user_from_primary(args["user_id"]),
        "fetch_user_from_fallback": lambda args: fetch_user_from_fallback(args["user_id"]),
    }

    if function_name in func_map:
        result = func_map[function_name](arguments)
        return json.dumps(result)
    else:
        return f"Error: Unknown function {function_name}"


def prompt_llm(prompt: str, timeout_seconds: float, retries: int, correlation_id: str) -> str:
    """Prompt the LLM with retries and timeout."""
    def attempt():
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]

        response = llama_model.create_chat_completion(
            messages=messages,
            tools=functions,
            tool_choice="auto",
            max_tokens=400
        )

        message = response["choices"][0]["message"]

        # Handle tool calls
        if "tool_calls" in message and message["tool_calls"]:
            messages.append(message)
            for tool_call in message["tool_calls"]:
                fn_name = tool_call["function"]["name"]
                fn_args = json.loads(tool_call["function"]["arguments"]) if tool_call["function"]["arguments"] else {}
                fn_result = execute_function_call(fn_name, fn_args)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": fn_result
                })

            final_response = llama_model.create_chat_completion(
                messages=messages,
                tools=functions,
                max_tokens=400
            )
            text = final_response["choices"][0]["message"].get("content", "").strip()
        else:
            text = message.get("content", "").strip()

        if not text:
            raise LLMCallError(
                "LLM returned empty output",
                model="Qwen3-1.7B-Q8_0.gguf",
                retryable=True,
                user_message="I didn't get a usable response from the model. I'll try again.",
                details={"correlation_id": correlation_id}
            )
        return text

    return with_retries(
        attempt,
        retries=retries,
        label="LLM prompt",
        retry_on=lambda err: classify_error(err)["retryable"]
    )


def run_degraded_profile_resolution(user_input: str, correlation_id: str,
                                     forced_degraded_match=None) -> str:
    """Degraded path: no LLM - resolve user id and fetch profile deterministically."""
    import re
    match = forced_degraded_match or re.search(r'\b(u_\d+)\b', user_input, re.IGNORECASE)
    if not match:
        raise ValidationError(
            "No user id found in request",
            user_message='Include a user id like "u_123" so I can fetch a profile.',
            details={"correlation_id": correlation_id}
        )

    user_id = match.group(1)

    profile = None
    try:
        profile = with_retries(
            lambda: fetch_user_from_primary(user_id),
            retries=1,
            label="tool:fetch_user_from_primary",
            retry_on=lambda e: isinstance(normalize_unknown_error(e), ToolExecutionError) and normalize_unknown_error(e).retryable
        )
    except Exception as tool_err:
        tool_normalized = normalize_unknown_error(tool_err)
        if isinstance(tool_normalized, ToolExecutionError) and tool_normalized.retryable:
            try:
                profile = fetch_user_from_fallback(user_id)
            except Exception as fallback_err:
                raise AgentWorkflowError(
                    "resolve_user_profile",
                    "Primary user service had issues and fallback profile fetch also failed.",
                    user_message="I couldn't load the user profile: the main service failed and the backup path didn't work either.",
                    retryable=True,
                    details={"correlation_id": correlation_id, "user_id": user_id, "phase": "degraded_fallback"},
                    cause=fallback_err
                )
        else:
            raise tool_normalized

    bullets = [
        f"- Name: {profile['name']} ({profile['role']})",
        f"- Last login: {profile.get('last_login_iso', 'unknown')} (source: {profile['source']})",
    ]

    return f"Model unavailable; answered via deterministic fallback.\n" + "\n".join(bullets)


def run_agent(user_input: str) -> dict:
    """Run the full agent with error handling."""
    import re
    correlation_id = str(uuid.uuid4())

    try:
        # Step 1: validate input
        if not isinstance(user_input, str) or not user_input.strip():
            raise ValidationError(
                "Empty user input",
                user_message='Please provide a request (e.g., "Fetch user u_123 and summarize their profile.").'
            )

        # Policy guard demo
        if re.search(r'\bu_demo_workflow\b', user_input, re.IGNORECASE):
            raise AgentWorkflowError(
                "policy_guard",
                "Demo: workflow cannot proceed (simulated blocked branch after validation).",
                user_message="I can't complete that request right now because of an internal workflow constraint.",
                retryable=False,
                details={"reason": "demo_blocked_branch", "correlation_id": correlation_id}
            )

        # Check for forced degraded mode
        forced_degraded_match = re.search(r'SKIP_LLM_DEGRADED\s+\b(u_\d+)\b', user_input, re.IGNORECASE)

        # Step 2: LLM-driven tool use with retries
        try:
            if forced_degraded_match:
                raise LLMCallError(
                    "Skipped LLM for deterministic degraded-mode demo",
                    model="Qwen3-1.7B-Q8_0.gguf",
                    retryable=False,
                    user_message="(demo) Pretending the model is unavailable to exercise tool fallback.",
                    details={"correlation_id": correlation_id, "demo": "SKIP_LLM_DEGRADED"}
                )

            final_answer = prompt_llm(
                user_input,
                timeout_seconds=15.0,
                retries=1,
                correlation_id=correlation_id
            )
            return {"ok": True, "correlation_id": correlation_id, "output": final_answer}

        except Exception as err:
            normalized = normalize_unknown_error(err)
            if not isinstance(normalized, LLMCallError):
                raise normalized

            print(f"[degraded_mode] LLM unavailable; switching to deterministic fallback. "
                  f"correlation_id={correlation_id}, code={normalized.code}")

            output = run_degraded_profile_resolution(
                user_input, correlation_id, forced_degraded_match
            )
            return {"ok": True, "correlation_id": correlation_id, "output": output}

    except Exception as err:
        normalized = normalize_unknown_error(err)

        if isinstance(normalized, AgentWorkflowError):
            print_agent_workflow_error_banner(normalized, correlation_id)

        print(f"[agent_error] correlation_id={correlation_id}, code={normalized.code}, "
              f"name={type(normalized).__name__}, message={normalized}", file=sys.stderr)

        return {
            "ok": False,
            "correlation_id": correlation_id,
            "output": format_user_facing_error(normalized, correlation_id),
        }


# -----------------------------------------------------------------------------
# Demo
# -----------------------------------------------------------------------------

inputs = [
    "Fetch user u_123 and summarize their profile in 2 bullet points.",
    "Fetch user u_999 and tell me when they last logged in.",
    "Please fetch profile for u_demo_workflow.",
    "SKIP_LLM_DEGRADED u_777",
    "",
]

for user_input in inputs:
    print("\n" + "-" * 80)
    print(f"USER: {json.dumps(user_input)}")
    result = run_agent(user_input)
    if result["ok"]:
        print(f"\nASSISTANT:\n{result['output']}")
    else:
        print(f"\nASSISTANT (error):\n{result['output']}")
