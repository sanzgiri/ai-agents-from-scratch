"""
Example 14: Chain of Thought (CoT) - Return decision

5-phase structured reasoning for return/fraud decisions:
Facts → Red Flags → Legitimacy → Policy → Decision

Each phase has strict JSON output. Prevents early bias by forcing
legitimacy balancing against fraud scoring.

Run:
    python chain-of-thought/chain-of-thought.py
"""

from llama_cpp import Llama
from pathlib import Path
import json
import re
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

# Get the directory of the current file
current_dir = Path(__file__).parent

RETURN_CASE = {
    "request_id": "RET-2026-0414",
    "customer_id": "CUST-90871",
    "product": "Wireless Noise Cancelling Headphones X2",
    "order_date": "2026-03-29",
    "delivery_date": "2026-04-01",
    "request_date": "2026-04-24",
    "claimed_reason": "Right ear cup has intermittent sound dropouts",
    "claim_timing_days_after_delivery": 23,
    "order_value_eur": 189.0,
    "return_count_last_12_months": 3,
    "previous_high_value_returns": 2,
    "account_age_months": 46,
    "payment_method": "credit_card_verified",
    "shipping_address_matches_payment": True,
    "diagnostic_log_uploaded": True,
    "photo_evidence_uploaded": False,
    "replacement_requested": True,
}

RETURN_POLICY = {
    "return_window_days": 30,
    "max_high_value_returns_12m_before_manual_review": 2,
    "mandatory_manual_review_amount_eur": 250,
    "allowed_outcomes": ["approve", "reject", "manual_review"],
}

system_prompt = """You are a careful e-commerce risk analyst.
You must follow the requested phase exactly and return valid JSON only.
No markdown, no code fences, no text outside JSON."""

# Initialize model
llama = Llama(
    model_path=str(current_dir / ".." / "models" / "Qwen3-1.7B-Q8_0.gguf"),
    n_ctx=8192,
    verbose=False
)


def parse_json_response(text: str) -> dict:
    """Parse JSON from LLM response."""
    text = re.sub(r'```json\s*', '', text)
    text = re.sub(r'```\s*', '', text)
    text = text.strip()

    start = text.find('{')
    if start != -1:
        depth = 0
        for i in range(start, len(text)):
            if text[i] == '{':
                depth += 1
            elif text[i] == '}':
                depth -= 1
                if depth == 0:
                    text = text[start:i + 1]
                    break

    return json.loads(text)


def prompt_json(user_text: str) -> dict:
    """Prompt the model for a JSON response."""
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_text}
    ]

    response = llama.create_chat_completion(
        messages=messages,
        max_tokens=1400,
        temperature=0.2
    )

    raw = response["choices"][0]["message"]["content"]
    return parse_json_response(raw)


def extract_facts(return_case: dict) -> dict:
    """Phase 1: Extract facts without evaluation."""
    return prompt_json(
        f"""Phase 1 of 5: FACTS ONLY.
Extract facts from the return request without evaluation, suspicion, or judgment.
Do not infer intent. Do not score. Just capture what is explicitly known.

Return request JSON:
{json.dumps(return_case, indent=2)}

Return JSON:
{{
  "extracted_facts": ["fact 1", "fact 2", "fact 3"],
  "missing_information": ["missing point 1", "missing point 2"]
}}"""
    )


def screen_red_flags(return_case: dict, facts: dict) -> dict:
    """Phase 2: Red flag screening."""
    return prompt_json(
        f"""Phase 2 of 5: RED FLAG SCREENING.
Evaluate potential fraud indicators one by one.
Be explicit for each checkpoint whether it is present, not present, or unclear.

Use these checkpoints:
1) Frequent recent return behavior
2) High-value return pattern
3) Inconsistent payment/shipping identity
4) Weak or missing defect evidence
5) Timing pattern that looks strategic
6) Account behavior anomaly

Known case data:
{json.dumps(return_case, indent=2)}

Facts from phase 1:
{json.dumps(facts.get('extracted_facts', []), indent=2)}

Return JSON:
{{
  "checkpoints": [
    {{ "check": "Frequent recent return behavior", "status": "present", "evidence": "..." }}
  ],
  "fraud_score": 6.0,
  "fraud_rationale": "..."
}}"""
    )


def assess_legitimacy(return_case: dict, facts: dict) -> dict:
    """Phase 3: Legitimacy assessment."""
    return prompt_json(
        f"""Phase 3 of 5: LEGITIMACY VIEW.
Now build the customer-side case.
List reasons why this may be a legitimate return.
Do not reference fraud score. Focus on fairness and plausible product failure.

Known case data:
{json.dumps(return_case, indent=2)}

Facts from phase 1:
{json.dumps(facts.get('extracted_facts', []), indent=2)}

Return JSON:
{{
  "customer_supporting_points": [
    {{ "point": "point text", "strength": "high", "evidence": "..." }}
  ],
  "legitimacy_score": 7.0,
  "legitimacy_rationale": "..."
}}"""
    )


def check_policy(return_case: dict, policy: dict, red_flags: dict, legitimacy: dict) -> dict:
    """Phase 4: Policy check."""
    return prompt_json(
        f"""Phase 4 of 5: POLICY CHECK.
Apply policy strictly. Do not invent rules.
Use both risk and legitimacy context, but final status must be policy-compliant.

Policy JSON:
{json.dumps(policy, indent=2)}

Case JSON:
{json.dumps(return_case, indent=2)}

Fraud score: {red_flags.get('fraud_score', 0)}
Legitimacy score: {legitimacy.get('legitimacy_score', 0)}

Return JSON:
{{
  "policy_checks": [
    {{ "rule": "Return window <= 30 days", "status": "pass", "reason": "..." }}
  ],
  "policy_outcome": "manual_review"
}}"""
    )


def make_decision(return_case: dict, facts: dict, red_flags: dict,
                   legitimacy: dict, policy_result: dict) -> dict:
    """Phase 5: Final decision."""
    return prompt_json(
        f"""Phase 5 of 5: FINAL DECISION.
You can decide only now. Use all prior phases.
Explain trade-offs clearly.

Case:
{json.dumps(return_case, indent=2)}

Phase 1 facts:
{json.dumps(facts, indent=2)}

Phase 2 red flags:
{json.dumps(red_flags, indent=2)}

Phase 3 legitimacy:
{json.dumps(legitimacy, indent=2)}

Phase 4 policy:
{json.dumps(policy_result, indent=2)}

Return JSON:
{{
  "final_decision": "manual_review",
  "confidence": 0.79,
  "decision_reasoning": "...",
  "customer_message": "...",
  "internal_note": "..."
}}"""
    )


def run_chain_of_thought_return_decision(return_case: dict, policy: dict):
    """Run the full CoT return decision pipeline."""
    print("\nChain of Thought: Return decision (fraud vs legitimate)")
    print(f"Case ID: {return_case['request_id']}")
    print(f'Reason: "{return_case["claimed_reason"]}"\n')

    # Phase 1
    print("Phase 1: Facts - extract only, no judgment")
    facts = extract_facts(return_case)
    for fact in (facts.get("extracted_facts") or [])[:6]:
        print(f"  - {fact}")

    # Phase 2
    print("\nPhase 2: Red Flags - explicit fraud screening")
    red_flags = screen_red_flags(return_case, facts)
    fraud_score = float(red_flags.get("fraud_score", 0))
    print(f"  Fraud score: {fraud_score:.1f}/10")
    for cp in (red_flags.get("checkpoints") or [])[:6]:
        print(f"  - {cp.get('check', '')}: {cp.get('status', '')}")

    # Phase 3
    print("\nPhase 3: Legitimacy - customer-side balancing")
    legitimacy = assess_legitimacy(return_case, facts)
    legitimacy_score = float(legitimacy.get("legitimacy_score", 0))
    print(f"  Legitimacy score: {legitimacy_score:.1f}/10")
    for p in (legitimacy.get("customer_supporting_points") or [])[:4]:
        print(f"  - {p.get('point', '')} ({p.get('strength', '')})")

    # Phase 4
    print("\nPhase 4: Policy Check - rule-constrained outcome")
    policy_result = check_policy(return_case, policy, red_flags, legitimacy)
    print(f"  Policy outcome: {policy_result.get('policy_outcome', '')}")
    for r in (policy_result.get("policy_checks") or [])[:4]:
        print(f"  - {r.get('rule', '')}: {r.get('status', '')}")

    # Phase 5
    print("\nPhase 5: Decision - final judgment with full chain")
    decision = make_decision(return_case, facts, red_flags, legitimacy, policy_result)

    print("\n" + "=" * 72)
    print("RETURN DECISION (Chain of Thought)")
    print("=" * 72)
    print(f"\nFraud score:      {fraud_score:.1f}/10")
    print(f"Legitimacy score: {legitimacy_score:.1f}/10")
    print(f"Policy outcome:   {policy_result.get('policy_outcome', '')}")
    print(f"Final decision:   {decision.get('final_decision', '')}")
    print(f"Confidence:       {float(decision.get('confidence', 0)):.2f}")

    print(f"\nDecision reasoning:\n{decision.get('decision_reasoning', '')}")
    print(f"\nCustomer message:\n{decision.get('customer_message', '')}")
    print(f"\nInternal note:\n{decision.get('internal_note', '')}")

    return {
        "return_case": return_case, "policy": policy,
        "facts": facts, "red_flags": red_flags,
        "legitimacy": legitimacy, "policy_result": policy_result,
        "decision": decision
    }


# Run the analysis
run_chain_of_thought_return_decision(RETURN_CASE, RETURN_POLICY)
