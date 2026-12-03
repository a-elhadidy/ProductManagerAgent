# AI-Powered Agentic Workflow for Project Management

A multi-agent system that turns one high-level request from a Technical Program Manager into a **structured project plan**: **user stories**, **product features** and **engineering tasks**. The test product is an **Email Router**, described in `Product-Spec-Email-Router.txt`.

This is not a chatbot. The workflow takes a prompt and passes it through a set of specialised agents. Each one plans, routes, answers, or checks the answer against a required format, and together they produce a structured document.

![Architecture](docs/architecture.png)

The diagram has two parts:

* **Part 1 · Agent library.** Shows all 7 agent classes in `base_agents.py`: constructor, main method, how each works and what it returns. The 4 agents used by the example are coloured. The other 3 are grey: available, but not used in this example.
* **Part 2 · Example workflow.** Shows how `agentic_workflow.py` combines 4 of those agents to turn one prompt into the Email Router project plan. The circled numbers (③ ⑤ ⑥ ⑦) link each box back to its class in Part 1.

> The source of the diagram is [`docs/architecture.svg`](docs/architecture.svg). Edit it and re-export the PNG if the design changes.

---

## Folder structure

```
ProductManagerAgent/
├── README.md                          ← this file
├── requirements.txt                   ← Python dependencies
├── .gitignore
├── docs/
│   ├── architecture.svg               ← architecture diagram (source)
│   └── architecture.png               ← architecture diagram (image)
└── project/                           ← run everything from here
    ├── .env                           ← OPENAI_API_KEY=...   (not committed)
    ├── agentic_workflow.py            ← Phase 2: the orchestration script
    ├── Product-Spec-Email-Router.txt  ← product specification (input)
    ├── agentPlan.txt                  ← sample output from a previous run
    ├── README.md                      ← original course instructions (Phase 2)
    └── workflow_agents/               ← Phase 1: the agent library
        ├── __init__.py                ← package exports, route() alias, plan formatter
        └── base_agents.py             ← all agent classes
```

---

## The agent library (`workflow_agents`)

Every agent gets the OpenAI API key **passed to its constructor**, so no key is hard-coded. Chat agents use **`gpt-4.1-mini`**. Embeddings use **`text-embedding-3-large`**.

| Agent | Constructor | Main method | What it does | Returns |
|---|---|---|---|---|
| `DirectPromptAgent` | `(api_key)` | `respond(prompt)` | Sends the prompt as a single user message, with **no system prompt**. | `str` |
| `AugmentedPromptAgent` | `(api_key, persona)` | `respond(text)` | System prompt sets the **persona** and tells the model to forget previous context. | `str` |
| `KnowledgeAugmentedPromptAgent` | `(api_key, persona, knowledge)` | `respond(text)` | System prompt sets the persona and **injects the knowledge**. The model must answer *only* from that knowledge. | `str` |
| `RAGKnowledgePromptAgent` | `(api_key, persona, chunk_size, chunk_overlap)` | `find_prompt_in_knowledge(prompt)` | Chunks a large text, embeds the chunks, and answers from the most similar chunk. | `str` |
| `EvaluationAgent` | `(api_key, persona, evaluation_criteria, worker_agent, max_interactions)` | `evaluate(prompt)` | Loop: worker answers, judge says Yes or No (`temperature=0`), and if No an LLM writes correction instructions and the worker retries. | `dict` with `final_response`, `evaluation`, `iterations` |
| `RoutingAgent` | `(api_key, agents)` | `route(prompt)` / `route_prompt(prompt)` | Embeds the prompt and every route `description`, picks the highest **cosine similarity**, and calls that route's `func`. | the chosen route's output |
| `ActionPlanningAgent` | `(api_key, knowledge)` | `extract_steps_from_prompt(prompt)` | System prompt defines the planner role. Splits the LLM reply into a clean list of steps. | `list[str]` |

### What `__init__.py` adds

```python
from workflow_agents import (
    ActionPlanningAgent, KnowledgeAugmentedPromptAgent,
    EvaluationAgent, RoutingAgent, format_project_plan,
)
```

* **Package exports.** Every agent can be imported straight from `workflow_agents`. `__all__` and `__version__` are also defined.
* **`RoutingAgent.route()` alias.** The specification names the method `route()`, but `base_agents.py` implements it as `route_prompt()`. Both names now work.
* **`format_project_plan(completed_steps)`.** Groups the results of all steps into one plan, with labelled sections in this order: **USER STORIES**, then **PRODUCT FEATURES**, then **ENGINEERING TASKS**.
* `DEFAULT_CHAT_MODEL` / `DEFAULT_EMBEDDING_MODEL` constants for reference.

---

## How the workflow runs (`agentic_workflow.py`)

1. **Setup.** Load `OPENAI_API_KEY` from `.env` with `python-dotenv`, then read the product spec into `product_spec`.
2. **Planner.** `ActionPlanningAgent` gets `knowledge_action_planning`, which describes how stories, features and tasks are derived.
3. **Three specialist teams.** Each team is a *worker* plus a *judge*:

   | Role | Worker (`KnowledgeAugmentedPromptAgent`) | Judge (`EvaluationAgent`) criteria |
   |---|---|---|
   | Product Manager | persona + knowledge **+ the full product spec** | `As a [type of user], I want [an action or feature] so that [benefit/value].` |
   | Program Manager | groups user stories into features | `Feature Name` · `Description` · `Key Functionality` · `User Benefit` |
   | Development Engineer | defines the build work for each story | `Task ID` · `Task Title` · `Related User Story` · `Description` · `Acceptance Criteria` · `Estimated Effort` · `Dependencies` |

4. **Router.** `RoutingAgent.agents` is a list of `{name, description, func}` routes, one for each role. `func` calls that role's **support function**.
5. **Support functions.** `product_manager_support_function`, `program_manager_support_function` and `development_engineer_support_function` each call `evaluation_agent.evaluate(step)` and return `["final_response"]`. The evaluation agent calls its worker internally, so the support function does not call `respond()` first.
6. **Orchestration.**
   ```python
   steps = action_planning_agent.extract_steps_from_prompt(workflow_prompt)
   completed_steps = []
   for step in steps:
       print(step)
       result = routing_agent.route(step)
       completed_steps.append(result)
       print(result)
   print(format_project_plan(completed_steps))   # one consolidated plan
   ```

### Evaluation loop in detail

```
prompt ──► worker.respond() ──► judge: "Does it meet <criteria>? Yes/No + why"
              ▲                                   │
              │            No                     │ Yes ──► return {final_response, evaluation, iterations}
              └── "fix these issues: <instructions>" ◄── LLM writes correction instructions
                     (repeat up to max_interactions)
```

---

## Getting started

```powershell
cd project
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r ..\requirements.txt
```

Create `project/.env`:

```
OPENAI_API_KEY=your-key-here
```

Run the workflow **from inside `project/`**. The script imports `workflow_agents` and opens the spec by relative path, so it must run from that folder:

```powershell
python agentic_workflow.py
```

> **Note:** the agents call `https://openai.vocareum.com/v1` (the course proxy). To use the public OpenAI API instead, change `base_url` in `base_agents.py`.

---

## Expected output

The run produces a full plan for the Email Router. Each section must follow its required format:

* **User stories:** `As a Customer Support Representative, I want … so that …`
* **Product features:** `Feature Name: … / Description: … / Key Functionality: … / User Benefit: …`
* **Engineering tasks:** `Task ID: … / Task Title: … / Related User Story: … / Description: … / Acceptance Criteria: … / Estimated Effort: … / Dependencies: …`

`project/agentPlan.txt` holds an example from an earlier run.
