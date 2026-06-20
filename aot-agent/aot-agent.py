"""
Example 10: Atom of Thought (AoT) Agent - Mathematical Planning

The LLM generates a structured atomic plan, the system validates it,
then executes it deterministically. The LLM only plans, never executes.

Run:
    python aot-agent/aot-agent.py
"""

from llama_cpp import Llama
from pathlib import Path
import json
import re
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))
from helper.prompt_debugger import PromptDebugger

# Get the directory of the current file
current_dir = Path(__file__).parent

# Initialize and load the model
llama = Llama(
    model_path=str(current_dir / ".." / "models" / "Qwen3-1.7B-Q8_0.gguf"),
    n_ctx=2000,
    verbose=False
)

# Atom of Thought system prompt - LLM only plans, doesn't execute
system_prompt = """You are a mathematical planning assistant using Atom of Thought methodology.

CRITICAL RULES:
1. Extract every number from the user's question and put it in the "input" field.
2. Each atom expresses EXACTLY ONE operation: add, subtract, multiply, divide.
3. NEVER combine operations in one atom. For example, "(5 + 3) × 2" → must be TWO atoms: one for add, one for multiply.
4. The "final" atom reports only the result of the last computational atom; it must NOT have its own input. Do not include an "input" field in final atoms.
5. Use "<result_of_N>" to reference previous atom results; never invent calculations in the final atom.
6. Output ONLY valid JSON matching the schema, with no explanation or extra text.

CORRECT EXAMPLE for "What is (15 + 7) × 3 - 10?":
{
  "atoms": [
    {"id": 1, "kind": "tool", "name": "add", "input": {"a": 15, "b": 7}, "dependsOn": []},
    {"id": 2, "kind": "tool", "name": "multiply", "input": {"a": "<result_of_1>", "b": 3}, "dependsOn": [1]},
    {"id": 3, "kind": "tool", "name": "subtract", "input": {"a": "<result_of_2>", "b": 10}, "dependsOn": [2]},
    {"id": 4, "kind": "final", "name": "report", "dependsOn": [3]}
  ]
}

WRONG EXAMPLES:
- Empty input: {"input": {}}
- Missing numbers: {"input": {"a": "<result_of_1>"}}
- Combined operations: "add then multiply" → must be TWO atoms
- Final atom with input: {"kind": "final", "input": {"a": 5}} is INVALID

Available tools: add, subtract, multiply, divide
- Each tool requires: {"a": <number or reference>, "b": <number or reference>}
- kind options: "tool", "decision", "final"
- dependsOn: array of atom IDs that must complete first

Always extract the actual numbers from the question and put them in the input fields! Never combine operations or invent calculations in final atoms."""


def parse_json_response(text: str) -> dict:
    """Parse JSON from LLM response, handling common issues."""
    # Remove markdown code fences if present
    text = re.sub(r'```json\s*', '', text)
    text = re.sub(r'```\s*', '', text)
    text = text.strip()

    # Try to find JSON object in the text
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


# Tool implementations (pure functions, deterministic)
def tool_add(a: float, b: float) -> float:
    result = a + b
    print(f"EXECUTING: add({a}, {b}) = {result}")
    return result


def tool_subtract(a: float, b: float) -> float:
    result = a - b
    print(f"EXECUTING: subtract({a}, {b}) = {result}")
    return result


def tool_multiply(a: float, b: float) -> float:
    result = a * b
    print(f"EXECUTING: multiply({a}, {b}) = {result}")
    return result


def tool_divide(a: float, b: float) -> float:
    if b == 0:
        print(f"ERROR: divide({a}, {b}) - Division by zero")
        raise ValueError("Division by zero")
    result = a / b
    print(f"EXECUTING: divide({a}, {b}) = {result}")
    return result


tools = {
    "add": tool_add,
    "subtract": tool_subtract,
    "multiply": tool_multiply,
    "divide": tool_divide,
}

# Decision handlers (for complex logic)
decisions = {
    "average": lambda values: sum(values) / len(values),
    "chooseCheapest": lambda values: min(values),
}


def generate_plan(user_prompt: str) -> dict:
    """Phase 1: LLM generates atomic plan."""
    print("\n" + "=" * 70)
    print("PHASE 1: PLANNING (LLM generates atomic plan)")
    print("=" * 70)
    print("USER QUESTION:", user_prompt)
    print("-" * 70 + "\n")

    enhanced_prompt = f"""{user_prompt}

Remember: Extract the actual numbers from this question and put them in the input fields!"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": enhanced_prompt}
    ]

    response = llama.create_chat_completion(
        messages=messages,
        max_tokens=1000,
        temperature=0.1
    )

    plan_text = response["choices"][0]["message"]["content"]

    try:
        plan = parse_json_response(plan_text)
        print("GENERATED PLAN:")
        print(json.dumps(plan, indent=2))
        print()
    except (json.JSONDecodeError, ValueError) as e:
        print(f"Failed to parse plan: {e}")
        print(f"\nRaw LLM output:\n{plan_text}")
        raise

    return plan


def validate_plan(plan: dict) -> bool:
    """Phase 2: System validates plan."""
    print("\n" + "=" * 70)
    print("PHASE 2: VALIDATION (System checks plan)")
    print("=" * 70 + "\n")

    allowed_tools = set(tools.keys())
    allowed_decisions = set(decisions.keys())
    ids = set()

    for atom in plan["atoms"]:
        # Check for duplicate IDs
        if atom["id"] in ids:
            raise ValueError(f"Validation failed: Duplicate atom ID {atom['id']}")
        ids.add(atom["id"])

        # Check tool names
        if atom["kind"] == "tool" and atom["name"] not in allowed_tools:
            raise ValueError(f'Validation failed: Unknown tool "{atom["name"]}" in atom {atom["id"]}')

        # Check decision names
        if atom["kind"] == "decision" and atom["name"] not in allowed_decisions:
            raise ValueError(f'Validation failed: Unknown decision "{atom["name"]}" in atom {atom["id"]}')

        # Validate tool inputs have actual values
        if atom["kind"] == "tool":
            atom_input = atom.get("input")
            if not atom_input or not isinstance(atom_input, dict):
                raise ValueError(
                    f'Validation failed: Tool atom {atom["id"]} ({atom["name"]}) must have an input object\n'
                    f'  Current: {json.dumps(atom_input)}'
                )

            if atom_input.get("a") is None or atom_input.get("b") is None:
                raise ValueError(
                    f'Validation failed: Tool atom {atom["id"]} ({atom["name"]}) missing required parameters\n'
                    f'  Expected: {{"a": <number or reference>, "b": <number or reference>}}\n'
                    f'  Current: {json.dumps(atom_input)}\n'
                    f'  Tip: The LLM must extract numbers from the user\'s question'
                )

            # For first operations, ensure we have concrete numbers
            depends_on = atom.get("dependsOn", [])
            if len(depends_on) == 0:
                has_concrete = isinstance(atom_input["a"], (int, float)) and isinstance(atom_input["b"], (int, float))
                if not has_concrete:
                    raise ValueError(
                        f'Validation failed: First atom {atom["id"]} must have concrete numbers\n'
                        f'  Expected: {{"a": <number>, "b": <number>}}\n'
                        f'  Current: {json.dumps(atom_input)}'
                    )

        # Check dependencies exist
        for dep_id in atom.get("dependsOn", []):
            if dep_id not in ids and dep_id < atom["id"]:
                print(f"Warning: atom {atom['id']} depends on {dep_id} which hasn't been validated yet")

        print(f"Atom {atom['id']} ({atom['kind']}:{atom['name']}) validated")

    print("\nPlan validation successful\n")
    return True


def execute_plan(plan: dict) -> dict:
    """Phase 3: System executes plan deterministically."""
    print("\n" + "=" * 70)
    print("PHASE 3: EXECUTION (System runs atoms)")
    print("=" * 70 + "\n")

    state = {}
    sorted_atoms = sorted(plan["atoms"], key=lambda a: a["id"])

    for atom in sorted_atoms:
        print(f"\nExecuting atom {atom['id']} ({atom['kind']}:{atom['name']})")

        # Check dependencies
        depends_on = atom.get("dependsOn", [])
        if depends_on:
            missing_deps = [dep_id for dep_id in depends_on if dep_id not in state]
            if missing_deps:
                raise RuntimeError(f"Atom {atom['id']} depends on incomplete atoms: {missing_deps}")
            print(f"Dependencies satisfied: {', '.join(str(d) for d in depends_on)}")

        # Resolve input values (replace <result_of_N> references)
        resolved_input = {"a": None, "b": None}
        atom_input = atom.get("input")
        if atom_input:
            resolved_input = dict(atom_input)
            for key, value in resolved_input.items():
                if isinstance(value, str) and value.startswith("<result_of_"):
                    match = re.search(r'\d+', value)
                    if match:
                        ref_id = int(match.group())
                        if ref_id not in state:
                            raise RuntimeError(
                                f"Atom {atom['id']} references <result_of_{ref_id}> but atom {ref_id} hasn't executed yet"
                            )
                        resolved_input[key] = state[ref_id]
                        print(f"Resolved {key}: {value} → {state[ref_id]}")

        # Execute based on kind
        if atom["kind"] == "tool":
            tool = tools.get(atom["name"])
            if not tool:
                raise RuntimeError(f"Tool not found: {atom['name']}")

            print(f"Input: a={resolved_input['a']}, b={resolved_input['b']}")

            if resolved_input["a"] is None or resolved_input["b"] is None:
                raise RuntimeError(
                    f"Cannot execute {atom['name']}: undefined input values\n"
                    f"  Original input: {json.dumps(atom_input)}"
                )

            state[atom["id"]] = tool(resolved_input["a"], resolved_input["b"])

        elif atom["kind"] == "decision":
            decision_fn = decisions.get(atom["name"])
            if not decision_fn:
                raise RuntimeError(f"Decision not found: {atom['name']}")
            dep_results = [state[dep_id] for dep_id in depends_on]
            result = decision_fn(dep_results)
            print(f"DECISION: {atom['name']}({dep_results}) = {result}")
            state[atom["id"]] = result

        elif atom["kind"] == "final":
            final_value = state[depends_on[0]]
            print(f"\n FINAL RESULT: {final_value}")
            state[atom["id"]] = final_value

    return state


def aot_agent(user_prompt: str) -> dict:
    """Main AoT Agent execution."""
    try:
        # Phase 1: Plan
        plan = generate_plan(user_prompt)

        # Phase 2: Validate
        validate_plan(plan)

        # Phase 3: Execute
        result = execute_plan(plan)

        print("\n" + "=" * 70)
        print("EXECUTION COMPLETE")
        print("=" * 70)

        # Find final atom
        final_atom = next((a for a in plan["atoms"] if a["kind"] == "final"), None)
        if final_atom:
            print(f"\nANSWER: {result[final_atom['id']]}\n")

        return result
    except Exception as e:
        print(f"\nEXECUTION FAILED: {e}")
        raise


# Test queries
queries = [
    "Calculate: 100 divided by 5, then add 3, then multiply by 2",
]

for query in queries:
    aot_agent(query)
    print("\n")

# Debug
prompt_debugger = PromptDebugger({
    'outputDir': './logs',
    'filename': 'aot_calculator.txt',
    'includeTimestamp': True,
    'appendMode': False
})
