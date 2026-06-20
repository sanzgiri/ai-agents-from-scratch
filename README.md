⭐ 1000+ stars in 5 days. Grateful beyond words!

# AI Agents From Scratch

Learn to build AI agents locally without frameworks. Understand what happens under the hood before using production frameworks.

## Purpose

This repository teaches you to build AI agents from first principles using **local LLMs** and **llama-cpp-python**. By working through these examples, you'll understand:

- How LLMs work at a fundamental level
- What agents really are (LLM + tools + patterns)
- How different agent architectures function
- Why frameworks make certain design choices

**Philosophy**: Learn by building. Understand deeply, then use frameworks wisely.

## Getting Started

### 🌐 Quick Start with GitHub Codespaces

The fastest way to try this repository without local setup:

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://github.com/sanzgiri/ai-agents-from-scratch/codespaces)

See **[CODESPACES.md](CODESPACES.md)** for detailed instructions on running in the cloud.

### 💻 Local Installation

```bash
# 1. Clone the repository
git clone https://github.com/sanzgiri/ai-agents-from-scratch.git
cd ai-agents-from-scratch

# 2. Create and activate virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Download models (see DOWNLOAD.md or SETUP.md for details)
mkdir -p models
# Download GGUF models to ./models/ directory

# 5. Run your first example
python intro/intro.py
```

### 📚 Detailed Setup

For comprehensive installation instructions including GPU acceleration, troubleshooting, and optimization tips, see **[SETUP.md](SETUP.md)**.

### Prerequisites
- Python 3.8+ (3.10+ recommended)
- At least 8GB RAM (16GB recommended)
- GGUF models in `./models/` folder (see [DOWNLOAD.md](DOWNLOAD.md))

### Run Examples
```bash
python intro/intro.py
python simple-agent/simple-agent.py
python react-agent/react-agent.py
```

## Learning Path

Follow these examples in order to build understanding progressively:

### 1. **Introduction** - Basic LLM Interaction
`intro/` | [Code Explanation](intro/CODE.md) | [Concepts](intro/CONCEPT.md)

**What you'll learn:**
- Loading and running a local LLM
- Basic prompt/response cycle

**Key concepts**: Model loading, context, inference pipeline, token generation

---

### 2. (Optional) **OpenAI Intro** - Using Proprietary Models
`openai-intro/` | [Code Explanation](openai-intro/CODE.md) | [Concepts](openai-intro/CONCEPT.md)

**What you'll learn:**
- How to call hosted LLMs (like GPT-4)
- Temperature Control
- Token Usage

**Key concepts**: Inference endpoints, network latency, cost vs control, data privacy, vendor dependence

---

### 3. **Translation** - System Prompts & Specialization
`translation/` | [Code Explanation](translation/CODE.md) | [Concepts](translation/CONCEPT.md)

**What you'll learn:**
- Using system prompts to specialize agents
- Output format control
- Role-based behavior
- Chat wrappers for different models

**Key concepts**: System prompts, agent specialization, behavioral constraints, prompt engineering

---

### 4. **Think** - Reasoning & Problem Solving
`think/` | [Code Explanation](think/CODE.md) | [Concepts](think/CONCEPT.md)

**What you'll learn:**
- Configuring LLMs for logical reasoning
- Complex quantitative problems
- Limitations of pure LLM reasoning
- When to use external tools

**Key concepts**: Reasoning agents, problem decomposition, cognitive tasks, reasoning limitations

---

### 5. **Batch** - Parallel Processing
`batch/` | [Code Explanation](batch/CODE.md) | [Concepts](batch/CONCEPT.md)

**What you'll learn:**
- Processing multiple requests concurrently
- Context sequences for parallelism
- GPU batch processing
- Performance optimization

**Key concepts**: Parallel execution, sequences, batch size, throughput optimization

---

### 6. **Coding** - Streaming & Response Control
`coding/` | [Code Explanation](coding/CODE.md) | [Concepts](coding/CONCEPT.md)

**What you'll learn:**
- Real-time streaming responses
- Token limits and budget management
- Progressive output display
- User experience optimization

**Key concepts**: Streaming, token-by-token generation, response control, real-time feedback

---

### 7. **Simple Agent** - Function Calling (Tools)
`simple-agent/` | [Code Explanation](simple-agent/CODE.md) | [Concepts](simple-agent/CONCEPT.md)

**What you'll learn:**
- Function calling / tool use fundamentals
- Defining tools the LLM can use
- JSON Schema for parameters
- How LLMs decide when to use tools

**Key concepts**: Function calling, tool definitions, agent decision making, action-taking

**This is where text generation becomes agency!**

---

### 8. **Simple Agent with Memory** - Persistent State
`simple-agent-with-memory/` | [Code Explanation](simple-agent-with-memory/CODE.md) | [Concepts](simple-agent-with-memory/CONCEPT.md)

**What you'll learn:**
- Persisting information across sessions
- Long-term memory management
- Facts and preferences storage
- Memory retrieval strategies

**Key concepts**: Persistent memory, state management, memory systems, context augmentation

---

### 9. **ReAct Agent** - Reasoning + Acting
`react-agent/` | [Code Explanation](react-agent/CODE.md) | [Concepts](react-agent/CONCEPT.md)

**What you'll learn:**
- ReAct pattern (Reason → Act → Observe)
- Iterative problem solving
- Step-by-step tool use
- Self-correction loops

**Key concepts**: ReAct pattern, iterative reasoning, observation-action cycles, multi-step agents

**This is the foundation of modern agent frameworks!**

---

### 10. **AoT Agent** - Atom of Thought Planning
`aot-agent/`

**What you'll learn:**
- LLM-only planning (no execution by the LLM)
- Atomic operation decomposition
- Plan validation before execution
- Deterministic execution of validated plans

**Key concepts**: Planning vs execution separation, atomic operations, dependency graphs, plan validation

---

### 11. **Error Handling** - Robust Agent Patterns
`error-handling/`

**What you'll learn:**
- Standardized error taxonomy (ValidationError, LLMCallError, ToolExecutionError, AgentWorkflowError)
- Retry with exponential backoff and jitter
- Fallback strategies and graceful degradation
- User-friendly error messages with correlation IDs

**Key concepts**: Error classification, recovery strategies, degraded mode, observability

---

### 12. **Tree of Thought** - Competing Hypotheses
`tree-of-thought/`

**What you'll learn:**
- Branch → Score → Prune → Conclude pattern
- Building competing hypotheses
- Independent scoring and winner selection
- Understanding what gets lost when branches are discarded

**Key concepts**: Hypothesis generation, independent evaluation, pruning, single-winner reasoning

---

### 13. **Graph of Thought** - Multi-Strand Reasoning
`graph-of-thought/`

**What you'll learn:**
- Multi-parent graph structure for reasoning
- Contrast, refine, and aggregate operations
- Rescuing weak hypotheses instead of discarding
- Richer analysis through preserved perspectives

**Key concepts**: Graph-based reasoning, contradiction analysis, synthesis, perspective preservation

---

### 14. **Chain of Thought** - Structured Sequential Reasoning
`chain-of-thought/`

**What you'll learn:**
- 5-phase structured reasoning (Facts → Red Flags → Legitimacy → Policy → Decision)
- Preventing early bias through forced phases
- Balancing competing perspectives (fraud vs legitimacy)
- Policy-constrained decision making

**Key concepts**: Sequential reasoning, bias prevention, structured analysis, decision frameworks

---

### 15. **Tool Routing with Embeddings** - Smart Tool Selection
`tool-routing-embeddings/`

**What you'll learn:**
- Embedding-based tool pre-filtering ("RAG for tools")
- Exemplar phrases for semantic matching
- Top-k tool selection with cosine similarity
- Tool pinning for always-available tools

**Key concepts**: Embeddings, semantic similarity, tool routing, retrieval-augmented tool selection

---

## Documentation Structure

Each example folder contains:

- **`<name>.js`** - The working code example
- **`CODE.md`** - Step-by-step code explanation
- Line-by-line breakdowns
- What each part does
- How it works
- **`CONCEPT.md`** - High-level concepts
- Why it matters for agents
- Architectural patterns
- Real-world applications
- Simple diagrams

## Core Concepts

### What is an AI Agent?

```
AI Agent = LLM + System Prompt + Tools + Memory + Reasoning Pattern
           ─┬─   ──────┬──────   ──┬──   ──┬───   ────────┬────────
            │           │           │       │              │
         Brain      Identity    Hands   State         Strategy
```

### Evolution of Capabilities

```
1. intro          → Basic LLM usage
2. translation    → Specialized behavior (system prompts)
3. think          → Reasoning ability
4. batch          → Parallel processing
5. coding         → Streaming & control
6. simple-agent   → Tool use (function calling)
7. memory-agent   → Persistent state
8. react-agent    → Strategic reasoning + tool use
9. aot-agent      → Planning + validation + execution
10. error-handling  → Robust error recovery
11. tree-of-thought → Competing hypotheses (prune)
12. graph-of-thought → Multi-strand reasoning (preserve)
13. chain-of-thought → Sequential structured reasoning
14. tool-routing    → Embedding-based tool selection
```

### Architecture Patterns

**Simple Agent (Steps 1-5)**
```
User → LLM → Response
```

**Tool-Using Agent (Step 6)**
```
User → LLM ⟷ Tools → Response
```

**Memory Agent (Step 7)**
```
User → LLM ⟷ Tools → Response
       ↕
     Memory
```

**ReAct Agent (Step 8)**
```
User → LLM → Think → Act → Observe
       ↑      ↓      ↓      ↓
       └──────┴──────┴──────┘
           Iterate until solved
```

## ️ Helper Utilities

### PromptDebugger
`helper/prompt_debugger.py`

Utility for debugging prompts sent to the LLM. Shows exactly what the model sees, including:
- System prompts
- Function definitions
- Conversation history
- Context state

Usage example in `simple-agent/simple-agent.py`

## ️ Project Structure

```
ai-agents/
├── README.md                          ← You are here
├── intro/
│   ├── intro.py
│   ├── CODE.md
│   └── CONCEPT.md
├── translation/
│   ├── translation.py
│   ├── CODE.md
│   └── CONCEPT.md
├── think/
│   ├── think.py
│   ├── CODE.md
│   └── CONCEPT.md
├── batch/
│   ├── batch.py
│   ├── CODE.md
│   └── CONCEPT.md
├── coding/
│   ├── coding.py
│   ├── CODE.md
│   └── CONCEPT.md
├── simple-agent/
│   ├── simple-agent.py
│   ├── CODE.md
│   └── CONCEPT.md
├── simple-agent-with-memory/
│   ├── simple-agent-with-memory.py
│   ├── memory_manager.py
│   ├── CODE.md
│   └── CONCEPT.md
├── react-agent/
│   ├── react-agent.py
│   ├── CODE.md
│   └── CONCEPT.md
├── aot-agent/
│   └── aot-agent.py
├── error-handling/
│   └── error-handling.py
├── tree-of-thought/
│   └── tree-of-thought.py
├── graph-of-thought/
│   └── graph-of-thought.py
├── chain-of-thought/
│   └── chain-of-thought.py
├── tool-routing-embeddings/
│   └── tool-routing-embeddings.py
├── helper/
│   └── prompt_debugger.py
├── models/                             ← Place your GGUF models here
└── logs/                               ← Debug outputs
```

## Key Takeaways

### By the end of this repository, you'll understand:

1. **LLMs are stateless**: Context must be managed explicitly
2. **System prompts shape behavior**: Same model, different roles
3. **Function calling enables agency**: Tools transform text generators into agents
4. **Memory is essential**: Agents need to remember across sessions
5. **Reasoning patterns matter**: ReAct > simple prompting for complex tasks
6. **Performance matters**: Parallel processing, streaming, token limits
7. **Debugging is crucial**: PromptDebugger shows what the model actually sees

### What frameworks give you:

Now that you understand the fundamentals, frameworks like LangChain, CrewAI, or AutoGPT provide:
- Pre-built reasoning patterns
- Tool libraries
- Memory management
- Multi-agent orchestration
- Production-ready error handling
- Observability and monitoring

**You'll use them better because you know what they're doing under the hood.**

## Additional Resources

- **llama-cpp-python**: [GitHub](https://github.com/abetlen/llama-cpp-python)
- **Model Hub**: [Hugging Face](https://huggingface.co/models?library=gguf)
- **GGUF Format**: Quantized models for local inference

## Contributing

This is a learning resource. Feel free to:
- Suggest improvements to documentation
- Add more example patterns
- Fix bugs or unclear explanations
- Share what you built!

## License

Educational resource - use and modify as needed for learning.

---

**Built with ❤️ for people who want to truly understand AI agents**

Start with `intro/` and work your way through. Each example builds on the previous one. Read both CODE.md and CONCEPT.md for full understanding.

Happy learning! 
