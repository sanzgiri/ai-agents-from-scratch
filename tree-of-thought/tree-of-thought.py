"""
Example 12: Tree of Thought (ToT) - Motivation analysis

Build competing hypotheses, score them independently, prune to a winner,
then create a final analysis from the winner only. Demonstrates what
gets lost when branches are discarded.

Run:
    python tree-of-thought/tree-of-thought.py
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

HYPOTHESIS_TYPES = [
    "Avoidance motivation (escaping something negative)",
    "Burnout and emotional exhaustion",
    "Growth motivation (moving toward something better)",
    "External social pressure (family, partner, society)"
]

BEHAVIOR_INPUT = (
    "A 34-year-old woman resigns from a secure office job, withdraws from friends, "
    "and starts taking long solo walks daily without explaining why."
)

system_prompt = """You are a careful psychology analysis assistant.
You always return valid JSON only, matching the provided schema.
No markdown, no code fences, no text outside JSON."""

# Initialize model
llama = Llama(
    model_path=str(current_dir / ".." / "models" / "Qwen3-1.7B-Q8_0.gguf"),
    n_ctx=8192,
    verbose=False
)


def parse_json_response(text: str) -> dict:
    """Parse JSON from LLM response, handling common issues."""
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
        max_tokens=1200,
        temperature=0.2
    )

    raw = response["choices"][0]["message"]["content"]
    return parse_json_response(raw)


def develop_hypothesis(behavior: str, hypothesis_type: str) -> dict:
    """Develop a single hypothesis through one psychological lens."""
    return prompt_json(
        f"""You are an experienced psychologist. Analyze this behavior strictly through one lens:
"{hypothesis_type}".

Behavior:
"{behavior}"

Develop one coherent explanation.
Think only in this direction and ignore other possible explanations.

Return JSON:
{{
  "name": "{hypothesis_type}",
  "argument": "2-3 sentence psychological explanation",
  "signals": ["Signal that supports it", "Signal 2", "Signal 3"],
  "counter_evidence": ["What weakens this hypothesis 1", "What weakens this hypothesis 2"]
}}"""
    )


def score_hypothesis(behavior: str, hypothesis: dict) -> dict:
    """Score a hypothesis on multiple criteria."""
    scored = prompt_json(
        f"""You are a critical psychologist. Score this hypothesis.

Behavior:
"{behavior}"

Hypothesis argument:
"{hypothesis['argument']}"

Supporting signals: {', '.join(hypothesis.get('signals', []))}
Counter evidence: {', '.join(hypothesis.get('counter_evidence', []))}

Scoring criteria:
- explanatory_power (1-10): how much behavior this explains
- plausibility (1-10): how psychologically grounded it is
- falsifiability (1-10): how testable/challengeable it is
Use decimal scores (one decimal place) for all criteria and total.
Compute total with this formula:
total = 0.45 * explanatory_power + 0.35 * plausibility + 0.20 * falsifiability
Use score variety where justified.

Return JSON:
{{
  "explanatory_power": 7.4,
  "plausibility": 8.1,
  "falsifiability": 6.5,
  "total": 7.0,
  "reasoning": "why this score",
  "blind_spot": "what this hypothesis fundamentally cannot explain"
}}"""
    )

    return {
        "hypothesis": hypothesis,
        "score": float(scored.get("total", 0)),
        "reasoning": scored.get("reasoning", ""),
        "blind_spot": scored.get("blind_spot", ""),
        "details": {
            "explanatory_power": float(scored.get("explanatory_power", 0)),
            "plausibility": float(scored.get("plausibility", 0)),
            "falsifiability": float(scored.get("falsifiability", 0)),
        }
    }


def rerank_hypotheses(behavior: str, scored_hypotheses: list) -> list:
    """Use LLM to rerank hypotheses for calibrated scores."""
    indexed = [
        {"idx": i, "name": s["hypothesis"]["name"], "argument": s["hypothesis"]["argument"], "score": s["score"]}
        for i, s in enumerate(scored_hypotheses)
    ]
    payload = "\n\n".join(
        f"#{x['idx'] + 1}: {x['name']}\nscore={x['score']}\nargument={x['argument']}"
        for x in indexed
    )

    ranked = prompt_json(
        f"""Rank these hypotheses from strongest to weakest.
You must return a strict ranking with no ties.

Behavior:
"{behavior}"

Hypotheses:
{payload}

Return JSON:
{{
  "ranking": [2, 1, 4, 3],
  "rationale": "short reason"
}}"""
    )

    order = ranked.get("ranking", [])
    if isinstance(order, list) and len(order) == len(scored_hypotheses) and len(set(order)) == len(order):
        base = 8.8
        step = 0.7
        for pos, ranked_id in enumerate(order):
            idx = int(ranked_id) - 1
            if 0 <= idx < len(scored_hypotheses):
                scored_hypotheses[idx]["score"] = round(base - pos * step, 1)

    return scored_hypotheses


def prune_hypotheses(scored_hypotheses: list) -> dict:
    """Prune to keep only the winner."""
    sorted_hyps = sorted(scored_hypotheses, key=lambda x: x["score"], reverse=True)
    return {"winner": sorted_hyps[0], "discarded": sorted_hyps[1:], "sorted": sorted_hyps}


def create_conclusion(behavior: str, winner: dict) -> dict:
    """Create final analysis from the winning hypothesis."""
    return prompt_json(
        f"""You are an experienced psychologist writing a case analysis.
Base this analysis only on the strongest hypothesis.

Behavior:
"{behavior}"

Leading hypothesis:
"{winner['hypothesis']['name']}"

Core argument:
"{winner['hypothesis']['argument']}"

Strengths:
{', '.join(winner['hypothesis'].get('signals', []))}

Return JSON:
{{
  "summary": "2-3 sentences: most likely motivation",
  "psychological_background": "3-4 sentences: deeper mechanism",
  "recommendation": "2-3 sentences: what could help this person now",
  "open_questions": ["Open question 1", "Open question 2", "Open question 3"]
}}"""
    )


def run_tree_of_thought_motivation_analysis(behavior: str):
    """Run the full ToT motivation analysis pipeline."""
    print("\nTree of Thought: Motivation analysis of a person")
    print(f'Behavior: "{behavior}"\n')

    # Phase 1: Branch
    print("Phase 1: Branch - develop 4 competing hypotheses")
    hypotheses = []
    for hyp_type in HYPOTHESIS_TYPES:
        short_name = hyp_type.split("(")[0].strip()
        print(f'  Developing "{short_name}" ... ', end="", flush=True)
        h = develop_hypothesis(behavior, hyp_type)
        hypotheses.append(h)
        print("done")
        print(f'    Argument: "{h.get("argument", "")[:85]}..."')
        signals = h.get("signals", [])
        print(f'    Signal: {signals[0] if signals else "n/a"}')

    # Phase 2: Score
    print("\nPhase 2: Score - evaluate each hypothesis independently")
    scored = []
    for h in hypotheses:
        short_name = h.get("name", "").split("(")[0].strip()
        print(f'  Scoring "{short_name}" ... ', end="", flush=True)
        s = score_hypothesis(behavior, h)
        scored.append(s)
        print("captured")

    scored = rerank_hypotheses(behavior, scored)

    print("  Calibrated scores (used for pruning):")
    for s in sorted(scored, key=lambda x: x["score"], reverse=True):
        short_name = s["hypothesis"]["name"].split("(")[0].strip()
        d = s["details"]
        print(f"    - {short_name}: {s['score']}/10")
        print(f"      criteria: explanatory_power={d['explanatory_power']:.1f} | "
              f"plausibility={d['plausibility']:.1f} | falsifiability={d['falsifiability']:.1f}")
        print(f'      blind spot: "{s["blind_spot"][:95]}..."')

    # Phase 3: Prune
    print("\nPhase 3: Prune - keep winner, drop the rest")
    result = prune_hypotheses(scored)
    winner = result["winner"]
    discarded = result["discarded"]
    print(f'  Winner: "{winner["hypothesis"]["name"]}" (score: {winner["score"]})')
    for d in discarded:
        print(f'  Discarded: "{d["hypothesis"]["name"]}" (score: {d["score"]})')
        print(f'    Lost perspective: "{d["blind_spot"][:100]}..."')

    # Phase 4: Conclusion
    print("\nPhase 4: Conclusion - analyze from winner only")
    analysis = create_conclusion(behavior, winner)

    print("\n" + "=" * 64)
    print("MOTIVATION ANALYSIS (Tree of Thought)")
    print("=" * 64)
    print(f'\nLeading hypothesis: "{winner["hypothesis"]["name"]}"')
    print(f'\nSummary:\n{analysis.get("summary", "")}')
    print(f'\nPsychological background:\n{analysis.get("psychological_background", "")}')
    print(f'\nRecommendation:\n{analysis.get("recommendation", "")}')
    print("\nOpen questions (not resolved by this ToT run):")
    for q in analysis.get("open_questions", []):
        print(f"  - {q}")

    print("\n" + "-" * 64)
    print("WHAT TOT LOST IN THIS RUN")
    print("-" * 64)
    for d in discarded:
        short_name = d["hypothesis"]["name"].split("(")[0].strip()
        print(f'\nDiscarded "{short_name}" (score: {d["score"]})')
        print(f'  Argument (unused): "{d["hypothesis"].get("argument", "")[:90]}..."')
        print(f'  Could have corrected winner via: "{d["blind_spot"][:90]}..."')

    return {"behavior": behavior, "winner": winner, "discarded": discarded, "analysis": analysis}


# Run the analysis
run_tree_of_thought_motivation_analysis(BEHAVIOR_INPUT)
