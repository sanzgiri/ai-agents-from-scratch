"""
Example 13: Graph of Thought (GoT) - Motivation analysis

Multiple reasoning strands kept alive with contrast/refine/aggregate
operations. Unlike ToT, weak branches are rescued instead of discarded.

Run:
    python graph-of-thought/graph-of-thought.py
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

system_prompt = """You are a careful psychology analysis assistant.
You always return valid JSON that matches the required schema.
No markdown, no code fences, no text outside JSON."""


class ThoughtGraph:
    """Graph structure maintaining multi-parent nodes for reasoning."""

    def __init__(self):
        self.nodes = {}
        self.edges = {}
        self.next_id = 1

    def add_node(self, node_type: str, content: str, meta: dict = None, parent_ids: list = None) -> str:
        node_id = f"n{self.next_id}"
        self.next_id += 1
        self.nodes[node_id] = {
            "id": node_id,
            "type": node_type,
            "content": content,
            "meta": meta or {},
            "score": 0
        }
        self.edges[node_id] = parent_ids or []
        return node_id

    def get(self, node_id: str) -> dict:
        return self.nodes.get(node_id)

    def parents(self, node_id: str) -> list:
        return [self.nodes[p] for p in self.edges.get(node_id, []) if p in self.nodes]

    def by_type(self, node_type: str) -> list:
        return [n for n in self.nodes.values() if n["type"] == node_type]

    def print_graph(self):
        print("\nGraph structure (all nodes and edges):")
        for node_id, node in self.nodes.items():
            p_ids = self.edges.get(node_id, [])
            arrow = f" <- [{', '.join(p_ids)}]" if p_ids else " (root)"
            print(f"  [{node_id}] {node['type']:<12} Score:{str(node['score']):<4} {arrow}")
            print(f'         "{str(node["content"])[:80]}..."')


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


# Initialize model
llama = Llama(
    model_path=str(current_dir / ".." / "models" / "Qwen3-1.7B-Q8_0.gguf"),
    n_ctx=8192,
    verbose=False
)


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


def branch(graph: ThoughtGraph, root_id: str, hypothesis_types: list) -> list:
    """Phase 1: Branch - develop hypotheses."""
    behavior = graph.get(root_id)["content"]
    ids = []

    for hyp_type in hypothesis_types:
        result = prompt_json(
            f"""You are an experienced psychologist.
Analyze this behavior strictly through one lens:
"{hyp_type}".

Behavior:
"{behavior}"

Return JSON:
{{
  "argument": "2-3 sentence explanation",
  "signals": ["Signal 1", "Signal 2", "Signal 3"],
  "blind_spot": "What this hypothesis alone cannot explain"
}}"""
        )

        node_id = graph.add_node(
            "hypothesis",
            result.get("argument", ""),
            {
                "type": hyp_type,
                "signals": result.get("signals", []),
                "blind_spot": result.get("blind_spot", "")
            },
            [root_id]
        )

        short_name = hyp_type.split("(")[0].strip()
        print(f'  [{node_id}] "{short_name}"')
        print(f'       Argument: "{str(result.get("argument", ""))[:70]}..."')
        print(f'       Blind spot: "{str(result.get("blind_spot", ""))[:70]}..."')
        ids.append(node_id)

    return ids


def score_all(graph: ThoughtGraph, hypothesis_ids: list):
    """Phase 2: Score - evaluate each hypothesis."""
    behavior = graph.get("n1")["content"]

    for node_id in hypothesis_ids:
        node = graph.get(node_id)
        result = prompt_json(
            f"""Score this psychological hypothesis from 1 to 10.
Criteria: explanatory power, plausibility, depth.
Use decimal values (one decimal) for each criterion.
Compute score with:
score = 0.45 * explanatory_power + 0.35 * plausibility + 0.20 * depth
Use score variety where justified.

Behavior:
"{behavior}"

Hypothesis:
"{node['content']}"

Return JSON:
{{
  "explanatory_power": 7.6,
  "plausibility": 7.9,
  "depth": 6.8,
  "score": 7.5,
  "reasoning": "Short reason"
}}"""
        )
        node["score"] = float(result.get("score", 0))
        node["meta"]["raw_reasoning"] = result.get("reasoning", "")
        node["meta"]["raw_details"] = {
            "explanatory_power": float(result.get("explanatory_power", 0)),
            "plausibility": float(result.get("plausibility", 0)),
            "depth": float(result.get("depth", 0)),
        }
        print(f"  [{node_id}] evaluation captured")

    # Rerank with LLM
    ranking_payload = "\n\n".join(
        f"{nid}: {graph.get(nid)['content']}"
        for nid in hypothesis_ids
    )
    ranked = prompt_json(
        f"""Rank these hypothesis node IDs from strongest to weakest.
You must return strict order with no ties.

{ranking_payload}

Return JSON:
{{
  "ranking": ["n2", "n4", "n3", "n5"],
  "rationale": "short reason"
}}"""
    )

    order = ranked.get("ranking", [])
    if isinstance(order, list) and len(order) == len(hypothesis_ids) and len(set(order)) == len(order):
        base = 8.8
        step = 0.7
        for idx, nid in enumerate(order):
            node = graph.get(nid)
            if node:
                node["score"] = round(base - idx * step, 1)

        print("  Calibrated scores (used for ranking):")
        for nid in order:
            node = graph.get(nid)
            if node:
                d = node["meta"].get("raw_details", {})
                print(f"    - [{nid}] {node['score']}/10")
                print(f"      criteria: explanatory_power={d.get('explanatory_power', 0):.1f} | "
                      f"plausibility={d.get('plausibility', 0):.1f} | depth={d.get('depth', 0):.1f}")
                if node["meta"].get("raw_reasoning"):
                    print(f"      note: {node['meta']['raw_reasoning']}")


def contrast(graph: ThoughtGraph, id_a: str, id_b: str) -> str:
    """Contrast two hypotheses to find productive tensions."""
    a = graph.get(id_a)
    b = graph.get(id_b)

    result = prompt_json(
        f"""Analyze two competing hypotheses about the same behavior.

Hypothesis A:
"{a['content']}"

Hypothesis B:
"{b['content']}"

Return JSON:
{{
  "contradiction": "Productive tension in 2-3 sentences",
  "meaning": "What this contradiction reveals"
}}"""
    )

    node_id = graph.add_node(
        "contrast",
        result.get("contradiction", ""),
        {"meaning": result.get("meaning", "")},
        [id_a, id_b]
    )
    print(f"  Contrast [{node_id}] <- [{id_a}] vs [{id_b}]")
    print(f'     "{str(result.get("contradiction", ""))[:75]}..."')
    return node_id


def aggregate(graph: ThoughtGraph, source_ids: list, task: str) -> str:
    """Synthesize multiple perspectives."""
    source_text = "\n\n".join(
        f"[{nid}] ({graph.get(nid)['type']}): {graph.get(nid)['content']}"
        for nid in source_ids
    )

    result = prompt_json(
        f"""Synthesize these psychological perspectives.

Perspectives:
{source_text}

Task: {task}

Return JSON:
{{ "synthesis": "Integrated statement in 3-4 sentences" }}"""
    )

    node_id = graph.add_node("synthesis", result.get("synthesis", ""), {}, source_ids)
    print(f"  Synthesis [{node_id}] <- [{', '.join(source_ids)}]")
    print(f'     "{str(result.get("synthesis", ""))[:80]}..."')
    return node_id


def refine(graph: ThoughtGraph, weak_id: str, strong_id: str) -> str:
    """Refine a weaker hypothesis using a stronger one."""
    weak = graph.get(weak_id)
    strong = graph.get(strong_id)

    result = prompt_json(
        f"""Refine a weaker hypothesis using a stronger one.
Keep the weak hypothesis core, but close its blind spots.

Weaker hypothesis:
"{weak['content']}"

Stronger context:
"{strong['content']}"

Return JSON:
{{
  "refined_argument": "Improved argument in 2-3 sentences",
  "preserved_core": "What was preserved from the weaker hypothesis"
}}"""
    )

    node_id = graph.add_node(
        "refined",
        result.get("refined_argument", ""),
        {"preserved_core": result.get("preserved_core", "")},
        [weak_id, strong_id]
    )
    print(f"  Refined [{node_id}] <- weak[{weak_id}] + strong[{strong_id}]")
    print(f'     "{str(result.get("refined_argument", ""))[:80]}..."')
    return node_id


def conclude(graph: ThoughtGraph, source_ids: list, behavior: str) -> dict:
    """Create final integrated motivation analysis."""
    source_text = "\n\n".join(
        f"[{graph.get(nid)['type'].upper()} {nid}] {graph.get(nid)['content']}"
        for nid in source_ids
    )

    result = prompt_json(
        f"""Create a final integrated motivation analysis.
Use all perspectives, syntheses, and contradictions.

Behavior:
"{behavior}"

Available evidence:
{source_text}

Return JSON:
{{
  "core_motivation": "1-2 sentence core motivation",
  "psychological_picture": "3-4 sentence full picture",
  "contradictions_as_signal": "2 sentences on why contradictions are diagnostically useful",
  "recommendation": "2-3 sentence recommendation",
  "what_tot_missed": ["Insight 1", "Insight 2", "Insight 3"]
}}"""
    )

    node_id = graph.add_node("conclusion", result.get("core_motivation", ""), result, source_ids)
    return {"id": node_id, **result}


def run_got_motivation_analysis(behavior: str):
    """Run the full GoT motivation analysis pipeline."""
    print("\nGraph of Thought: Motivation analysis of a person")
    print(f'Behavior: "{behavior}"\n')

    graph = ThoughtGraph()
    root_id = graph.add_node("root", behavior)

    hypothesis_types = [
        "Avoidance motivation (escaping something negative)",
        "Burnout and emotional exhaustion",
        "Growth motivation (moving toward something better)",
        "External social pressure (family, partner, society)"
    ]

    # Phase 1
    print("Phase 1: Branching - 4 hypotheses")
    h_ids = branch(graph, root_id, hypothesis_types)

    # Phase 2
    print("\nPhase 2: Scoring")
    score_all(graph, h_ids)

    ranked = sorted(h_ids, key=lambda nid: graph.get(nid)["score"], reverse=True)
    strong_a, strong_b, medium, weak = ranked
    print(f"\n  Ranking: [{strong_a}] > [{strong_b}] > [{medium}] > [{weak}]")
    print("  All hypotheses stay in the graph (no hard discard).\n")

    # Phase 3
    print("Phase 3: Contrast - productive contradictions")
    contrast1 = contrast(graph, strong_a, strong_b)
    contrast2 = contrast(graph, strong_a, weak)

    # Phase 4
    print("\nPhase 4: Refinement - rescue weaker hypotheses")
    refined_weak = refine(graph, weak, strong_a)
    refined_medium = refine(graph, medium, contrast1)

    # Phase 5
    print("\nPhase 5: Aggregation - partial syntheses")
    synth1 = aggregate(
        graph,
        [strong_a, strong_b, contrast1],
        "Synthesize the two strongest hypotheses including their tension."
    )
    synth2 = aggregate(
        graph,
        [refined_weak, refined_medium, contrast2],
        "Synthesize refined weaker hypotheses into a complementary view."
    )

    # Phase 6
    print("\nPhase 6: Final conclusion - merge all strands")
    conclusion = conclude(
        graph,
        [synth1, synth2, contrast1, contrast2, refined_weak],
        behavior
    )

    graph.print_graph()

    print("\n" + "=" * 64)
    print("MOTIVATION ANALYSIS (Graph of Thought)")
    print("=" * 64)
    print(f'\nCore motivation:\n{conclusion.get("core_motivation", "")}')
    print(f'\nPsychological picture:\n{conclusion.get("psychological_picture", "")}')
    print(f'\nContradictions as signal:\n{conclusion.get("contradictions_as_signal", "")}')
    print(f'\nRecommendation:\n{conclusion.get("recommendation", "")}')
    print("\nWHAT TOT WOULD MISS:")
    for x in conclusion.get("what_tot_missed", []):
        print(f"  - {x}")

    return {"behavior": behavior, "graph": graph, "conclusion": conclusion}


# Run the analysis
run_got_motivation_analysis(
    "A 34-year-old woman resigns from a secure office job, withdraws from friends, "
    "and starts taking long solo walks daily without explaining why."
)
