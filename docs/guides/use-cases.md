# Use Cases

What ORC is shaped for, with code. ORC is a curiosity built for fun. These are ways to use it,
not results: nothing in this repository measures whether picking agents by contest beats
assigning them by hand.

Every trial runs a task twice and, with an `LLMJudge`, adds a judge call. The examples that
call models need the provider extras (`pip install "orc-arena[all]"`), API keys for hosted
models, and a running Ollama server for local ones.

---

## 1. Model Selection (Which Model?)

**Problem:** You have several models to choose from. Published benchmarks are generic, and you
want to see them on your own tasks.

### Solution

Put each model in a Warrior, claim the same domain, and let a judge compare answers. The full
walkthrough is the [Model Showdown](model-showdown.md) guide.

```python
import asyncio

from anthropic import AsyncAnthropic
from openai import AsyncOpenAI

from dynabots_core.providers import AnthropicProvider, OllamaProvider, OpenAIProvider
from orc import Elder, LLMJudge, TheArena, Warrior


async def main():
    # Judge model
    judge_llm = OllamaProvider(model="qwen2.5:72b")

    # Warriors using different models
    gpt4 = Warrior(
        name="GPT-4o",
        llm_client=OpenAIProvider(AsyncOpenAI(), model="gpt-4o"),
        system_prompt="You are an expert...",
        domains=["analysis"],
    )

    claude = Warrior(
        name="Claude",
        llm_client=AnthropicProvider(AsyncAnthropic(), model="claude-opus-5-5"),
        system_prompt="You are an expert...",
        domains=["analysis"],
    )

    mistral = Warrior(
        name="Mistral",
        llm_client=OllamaProvider(model="mistral:latest"),
        system_prompt="You are an expert...",
        domains=["analysis"],
    )

    elder = Elder(judge=LLMJudge(judge_llm, criteria=["accuracy", "clarity"]))

    arena = TheArena(
        warriors=[gpt4, claude, mistral],
        elder=elder,
        challenge_probability=0.9,
    )

    # Your real tasks
    tasks = [
        "Analyze customer feedback...",
        "Summarize financial report...",
        "Evaluate product requirements...",
    ]

    for task in tasks:
        await arena.battle(task, domain="analysis")

    # The leaderboard orders by reputation
    for entry in arena.get_leaderboard("analysis"):
        print(entry["agent"], entry["reputation"], entry["wins"], entry["losses"])


asyncio.run(main())
```

### What you get

- A record of which model won each trial, on your tasks
- A reputation per model that moves 0.1 for a challenger's win and 0.05 for a defence
- Not a cost comparison: the Arena does not track cost
- Not a benchmark: three tasks and one judge model make an anecdote

---

## 2. Prompt Engineering (Which Prompt?)

**Problem:** Different system prompts give different results. Which one works for your tasks?

### Solution

The same model, different prompts:

```python
from openai import AsyncOpenAI

from dynabots_core.providers import OpenAIProvider
from orc import Elder, LLMJudge, TheArena, Warrior

llm = OpenAIProvider(AsyncOpenAI(), model="gpt-4o")

analytical = Warrior(
    name="Analytical",
    llm_client=llm,
    system_prompt="""You are a data analyst. Focus on numbers and trends.
Be precise. Avoid speculation.""",
    domains=["analysis"],
)

creative = Warrior(
    name="Creative",
    llm_client=llm,
    system_prompt="""You are a creative analyst. Find novel insights.
Look for interesting patterns. Be imaginative.""",
    domains=["analysis"],
)

concise = Warrior(
    name="Concise",
    llm_client=llm,
    system_prompt="""You are a concise analyst. Be brief and direct.
Skip fluff. Deliver actionable insights fast.""",
    domains=["analysis"],
)

elder = Elder(judge=LLMJudge(llm))

arena = TheArena(
    warriors=[analytical, creative, concise],
    elder=elder,
)

# Run your tasks with arena.battle(task, domain="analysis"), then read
# arena.get_leaderboard("analysis")
```

### What you get

- The same task answered under each prompt, with a judge's choice between each pair that meets
- Here the judge and the contestants are one model, which may favour its own style

---

## 3. Agent Routing (Let a New Agent Earn a Domain)

**Problem:** You have several agents, and a new or changed agent should take over a kind of
task only after it beats the current one.

### Solution

Give each agent the domains it claims. Overlap is what starts a contest:

```python
from orc import Elder, LLMJudge, TheArena, Warrior

data_agent = Warrior(
    name="DataAgent",
    llm_client=llm,  # an LLMProvider, as above
    system_prompt="You specialize in data analysis and SQL...",
    domains=["data_analysis", "sql", "metrics"],
)

new_data_agent = Warrior(
    name="DataAgentV2",
    llm_client=llm,
    system_prompt="You specialize in SQL and data analysis, and you show your queries...",
    domains=["data_analysis", "sql"],  # overlaps with DataAgent
)

docs_agent = Warrior(
    name="DocsAgent",
    llm_client=llm,
    system_prompt="You specialize in technical writing...",
    domains=["documentation"],
)

elder = Elder(judge=LLMJudge(llm))

arena = TheArena(warriors=[data_agent, new_data_agent, docs_agent], elder=elder)


async def route_task(task_description, domain):
    # The domain's leader handles it; a challenger may be tried against it
    result = await arena.battle(task_description, domain=domain)
    return result.data


# Who leads a domain right now
print(arena.get_warchief("data_analysis"))
```

### What you get

- A leader per domain, changed only by a trial win
- The old leader still handles tasks until it is beaten
- Domains claimed by one agent are never contested. Without a `domain`, the Arena guesses it
  from the task text, so pass `domain=` when you know it.

---

## 4. Research (Leadership Dynamics)

**Problem:** You want to watch how leadership moves under different settings.

### Solution

The standard `Arena` takes any object with `name`, `capabilities`, `domains` and an async
`process_task`. This example is a simulation with no models: each agent succeeds with its own
probability, and a `MetricsJudge` scores success.

```python
import asyncio
import random

from dynabots_core import TaskResult
from orc import Arena, ArenaConfig, MetricsJudge


class SimAgent:
    """Succeeds with probability `skill`."""

    def __init__(self, name, skill):
        self.name = name
        self.skill = skill
        self.capabilities = ["research"]
        self.domains = ["research"]

    async def process_task(self, task, context):
        if random.random() < self.skill:
            return TaskResult.success(task_id=context["task_id"], data="ok")
        return TaskResult.failure(task_id=context["task_id"], error="missed")


async def main():
    random.seed(1)
    agents = [
        SimAgent("Weak", 0.3),
        SimAgent("Middling", 0.6),
        SimAgent("Strong", 0.9),
    ]

    arena = Arena(
        agents=agents,
        judge=MetricsJudge(),
        config=ArenaConfig(
            challenge_probability=0.5,
            challenge_cooldown_seconds=0,  # let agents challenge on every task
            max_consecutive_defenses=5,
        ),
    )

    for i in range(300):
        await arena.process("task", domain="research")
        if i % 100 == 0:
            print(f"after {i + 1} tasks, leader: {arena.get_warlord('research')}")

    print("\nFinal leaderboard:")
    for entry in arena.get_leaderboard("research"):
        print(f"{entry['agent']}: {entry['reputation']:.3f} "
              f"(W:{entry['wins']} L:{entry['losses']})")


asyncio.run(main())
```

Questions this setup lets you ask:

- How often does leadership change at a given `challenge_probability`?
- What does forced rotation (`max_consecutive_defenses`) do to the leader's share?
- How does a challenge strategy such as `ReputationBased` change the number of trials?

### What you get

- A record per run: `arena.get_trial_history()` has every contested trial with its verdict
- Repeatable runs when you seed the randomness yourself, as above. The Arena draws challenges
  with Python's `random`. `MetricsJudge` also scores measured latency, so seed-for-seed runs
  can still differ in close calls.

---

## 5. Comparing Two Implementations

**Problem:** You built two versions of something and want a judge to compare them on the same
scenarios.

### Solution

```python
from orc import Elder, LLMJudge, TheArena, Warrior

current = Warrior(
    name="FeatureA-Current",
    llm_client=llm,  # an LLMProvider, as above
    system_prompt="""Implement the feature using the current approach:
single database query, real-time updates.""",
    domains=["feature_implementation"],
)

proposed = Warrior(
    name="FeatureB-Proposed",
    llm_client=llm,
    system_prompt="""Implement the feature using the proposed approach:
caching layer, eventual consistency.""",
    domains=["feature_implementation"],
)

elder = Elder(judge=LLMJudge(
    llm,
    criteria=["Performance", "Maintainability", "User Experience", "Scalability"],
))

arena = TheArena(
    warriors=[current, proposed],
    elder=elder,
    challenge_probability=1.0,
    challenge_cooldown_seconds=0,  # contest every scenario
)

scenarios = [
    "100 concurrent users...",
    "10,000 user dataset...",
    "Mobile client use case...",
    "Offline then online scenario...",
]

# inside an async function
for scenario in scenarios:
    result = await arena.battle(scenario, domain="feature_implementation")
    print(f"{scenario} -> Winner: {result.winner}")
```

### What you get

- A model's written comparison of two *described* approaches. That is a judgement about text,
  and it does not measure how either approach performs in use.
- Each agent can challenge once per `challenge_cooldown_seconds` (300 by default), so with two
  Warriors only the first one or two tasks are contested. To contest every scenario, pass
  `challenge_cooldown_seconds=0` to `TheArena`, which forwards extra keyword arguments to
  `ArenaConfig`.

---

## Which Use Case Fits?

| Use Case | Goal | Needs | Effort |
|----------|------|-------|--------|
| Model selection | See models on your tasks | Several providers and an `LLMJudge` | Low |
| Prompt engineering | See prompts on your tasks | One model and prompts | Low |
| Agent routing | Let a new agent earn a domain | Agents with overlapping domains | Medium |
| Research | Watch leadership move | Simulated or real agents | Medium |
| Comparing implementations | Judge two written approaches | Two Warriors and an `LLMJudge` | Low |

---

## General Recipe

1. **Name the competition**: models, prompts, agents or implementations
2. **Create a Warrior** (or your own agent class) for each option, all claiming one domain
3. **Pick a judge** that matches what "better" means for the task
4. **Run your tasks** with `arena.battle(task, domain=...)`
5. **Read the leaderboard and the trial history**
6. **Treat the result as one measurement** and repeat it before you act on it

---

## Next Steps

- [Model Showdown](model-showdown.md): the model comparison in full
- [Custom Judges](custom-judges.md): decide what "better" means
- [Challenge Strategies](strategies.md): control when contests happen
