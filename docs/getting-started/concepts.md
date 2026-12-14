# Core Concepts

The rules of ORC's competitive orchestration. They are taken from
[`orc/arena/arena.py`](https://github.com/Lumi-node/ORC/blob/main/orc/arena/arena.py) and
[`orc/arena/trial.py`](https://github.com/Lumi-node/ORC/blob/main/orc/arena/trial.py), with the
defaults from `ArenaConfig`.

---

## The Mapping Table

ORC puts orc names over plain concepts:

| ORC Theme | Plain concept | What It Does |
|-----------|---------------|--------------|
| **Warrior** | Agent | A model client (or stand-in), a system prompt, and the domains it claims |
| **Elder** | Judge | Scores the attempts in a trial and names a winner, or a tie |
| **Warchief** | Domain leader | The agent that currently handles a domain. The standard API calls it the *warlord*: `get_warlord(domain)` returns its name |
| **The Arena** | Orchestrator | Runs tasks, starts trials and keeps reputation |
| **Trial** | Head-to-head contest | Leader and challenger attempt the same task and the Elder scores both |
| **Reputation** | Score per agent and domain | Starts at 0.5, stays between 0 and 1 |
| **Domain** | Kind of task | A label such as `"backend"` that agents claim |
| **Succession** | Change of leader | A challenger beats the leader and takes the domain |

---

## The Flow

What happens when a task enters The Arena:

```
┌─────────────────────────────────────────────┐
│ 1. TASK ARRIVES                             │
│    arena.process(task, domain="backend")    │
└────────────┬────────────────────────────────┘
             │
             v
┌─────────────────────────────────────────────┐
│ 2. DOMAIN                                   │
│    Given by you, or guessed by looking for  │
│    domain names and capability names in the │
│    task text                                │
└────────────┬────────────────────────────────┘
             │
             v
┌─────────────────────────────────────────────┐
│ 3. THE WARLORD IS LOOKED UP                 │
│    The first agent in the list that claims  │
│    the domain, until someone takes it       │
└────────────┬────────────────────────────────┘
             │
             v
┌─────────────────────────────────────────────┐
│ 4. CHALLENGE DECISION                       │
│    Each other agent that claims the domain  │
│    must be out of cooldown, have enough     │
│    reputation, pass a random draw at        │
│    challenge_probability and have its       │
│    strategy agree. One is picked at random, │
│    weighted by reputation.                  │
└────────────┬────────────────────────────────┘
        NO   │   YES
        v    v
┌──────────┐ ┌────────────────────────────────┐
│ Warlord  │ │ 5. TRIAL                       │
│ runs the │ │    Both run the same task      │
│ task     │ │    (at the same time, each     │
│ alone    │ │    with a timeout)             │
└──────────┘ │    The Elder scores both       │
             └──────────────┬─────────────────┘
                            v
             ┌────────────────────────────────┐
             │ 6. RESULT                      │
             │    Challenger wins: it leads   │
             │    the domain from now on      │
             │    Warlord wins or tie: the    │
             │    Warlord stays               │
             └────────────────────────────────┘
```

Without a challenge nothing is scored and no reputation changes. A trial runs the task
twice, so how often agents challenge is a cost setting as well as a rules setting.

---

## Warriors

A **Warrior** is an agent in The Arena.

```python
from orc import Warrior

warrior = Warrior(
    name="Grok",
    llm_client="stand-in",         # a string: stand-in answer, no model call
    system_prompt="You are a...",  # defines expertise
    temperature=0.7,               # passed to the model
    capabilities=["code_review"],  # labels
    domains=["backend"],           # domains this Warrior claims
)
```

**Properties:**

- `name`: unique identifier
- `llm_client`: an `LLMProvider` object (OpenAI, Anthropic, Ollama or your own), or a string. A
  string does not select a model: the Warrior returns a stand-in answer after a random 50 to
  500 ms.
- `system_prompt`: sent as the system message to the provider
- `temperature`: sent to the provider
- `capabilities`: labels. If `domains` is empty the Arena uses them as domains.
- `domains`: the domains the Warrior claims. Overlap is what lets agents challenge each other.

The standard `Arena` does not need Warriors: any object with `name`, `capabilities` and an
async `process_task(task, context)` that returns a `TaskResult` can compete.

---

## Domains and Overlaps

Domains are what trigger competition.

```python
# Grok claims "backend" and "python"
grok = Warrior(..., domains=["backend", "python"])

# Thrall also claims "backend": they can challenge each other there
thrall = Warrior(..., domains=["backend", "infrastructure"])

# Sylvanas claims "python": she can challenge Grok there
sylvanas = Warrior(..., domains=["python", "devops"])
```

For a task in a domain:

1. The current **Warlord** of the domain is the agent that handles it.
2. Other agents that claim the domain may **challenge**.
3. `challenge_probability` is the chance that an eligible agent considers challenging.
4. If one challenges, a **Trial** runs.

An agent that claims a domain alone is never challenged there.

---

## Trials

A **Trial** is one task, two agents, one judge. The Arena builds it for you; you can also run
one directly.

```python
import asyncio

from orc import Elder, MetricsJudge, Warrior
from orc.arena.trial import Trial

grok = Warrior(name="Grok", llm_client="stand-in", system_prompt="...", domains=["backend"])
thrall = Warrior(name="Thrall", llm_client="stand-in", system_prompt="...", domains=["backend"])
elder = Elder(judge=MetricsJudge())

trial = Trial(
    task="Optimize database queries",
    domain="backend",
    warlord=grok,
    challenger=thrall,
    judge=elder.judge,
    timeout=300,    # seconds, for each attempt
    parallel=True,  # run both attempts at the same time
)

result = asyncio.run(trial.execute())
print(f"Winner: {result.winner}")
```

**Trial process:**

1. Both agents get the **same task**.
2. An error or a timeout counts as a failed attempt.
3. The judge receives both results and returns a `Verdict`: a winner, or `"tie"`.
4. A tie, or a verdict that names neither agent, goes to the defending Warlord.
5. The Arena then updates reputation and, if the challenger won, the leader.

---

## Reputation

**Reputation** is kept per agent and domain, between 0 and 1.

```python
rep = arena.get_reputation("Grok", "backend")
print(f"Grok's backend reputation: {rep}")

for entry in arena.get_leaderboard("backend", limit=10):
    print(f"{entry['agent']}: {entry['reputation']:.2f}")
    if entry["is_warlord"]:
        print("  ^ current Warlord")
```

**The rules:**

- **Start:** `default_reputation`, 0.5, in each domain the agent claims.
- **Challenger wins:** challenger +0.1, old leader -0.1, and the challenger leads the domain.
- **Leader defends** (wins, or the verdict is a tie): leader +0.05, challenger -0.05.
- **No challenge:** nothing changes.
- **Forced rotation:** after `max_consecutive_defenses` (10) defences in a row, the domain
  passes to the other claimant with the highest reputation.
- **Eligibility:** reputation must be at least `min_reputation_to_challenge` (0.2) to challenge,
  and it weights which eligible challenger is drawn.

Reputation is held in memory. Pass `reputation_store=` (the `ReputationStore` protocol from
dynabots-core) to also write it to your own storage.

---

## The Elder (Judge)

An **Elder** wraps a judge. ORC has three:

### MetricsJudge (no model)

A weighted sum of three scores per attempt, by default accuracy 0.5, latency 0.3, cost 0.2:

```python
from orc import Elder, MetricsJudge

judge = MetricsJudge(weights={"accuracy": 0.5, "latency": 0.3, "cost": 0.2})
elder = Elder(judge=judge)
```

Accuracy is 1 for a successful `TaskResult` and 0 for a failed one, unless you pass an
`accuracy_checker`. Speed comes from the attempt's duration. The Arena records no cost, so the
cost term is the same for both agents. Only the keys `accuracy`, `latency` and `cost` count.
Scores less than 0.05 apart are a tie.

Good for: tests, local runs, results you can reproduce.

### LLMJudge (a model scores)

```python
from dynabots_core.providers import OllamaProvider
from orc import Elder, LLMJudge

llm = OllamaProvider(model="qwen2.5:7b")  # needs the ollama extra and a running server

judge = LLMJudge(llm, criteria=["accuracy", "completeness", "efficiency"])
elder = Elder(judge=judge)
```

The judge shows both results to the model and asks, in JSON, which is better against the
criteria. The leader's result is always shown first, as Submission A.

Good for: subjective criteria. The verdict is as reliable as the model that gives it, and
nothing in the repository measures that.

### ConsensusJudge (a vote)

```python
from orc import ConsensusJudge, Elder, LLMJudge, MetricsJudge

judge = ConsensusJudge([
    LLMJudge(llm, criteria=["accuracy"]),
    MetricsJudge(),
    LLMJudge(llm, criteria=["clarity"]),
])
elder = Elder(judge=judge)
```

Good for: mixing several opinions. With `require_majority=True` (the default) a winner needs
more than half the votes, otherwise the verdict is a tie.

---

## The Arena

**The Arena** is the engine.

```python
from orc import Arena, ArenaConfig

arena = Arena(
    agents=[grok, thrall, sylvanas],
    judge=elder.judge,
    config=ArenaConfig(
        challenge_probability=0.3,        # chance an eligible agent considers challenging
        min_reputation_to_challenge=0.2,  # lowest reputation that may challenge
        challenge_cooldown_seconds=300,   # wait after an agent's challenge in a domain
        max_consecutive_defenses=10,      # rotate the domain after 10 defences in a row
    ),
)

result = await arena.process("Your task here", domain="backend")
```

Or the themed wrapper, which also prints a line for each challenge, succession and verdict:

```python
from orc import TheArena

arena = TheArena(
    warriors=[grok, thrall, sylvanas],
    elder=elder,
    challenge_probability=0.3,
)

result = await arena.battle("Your task here", domain="backend")
```

`TheArena` is a subclass of `Arena`: `battle()` is `process()`.

---

## Configuration

`ArenaConfig` fields:

| Setting | Default | Meaning |
|---------|---------|---------|
| `challenge_probability` | 0.3 | Chance that an eligible agent considers challenging on a task |
| `min_reputation_to_challenge` | 0.2 | Lowest reputation that may challenge |
| `challenge_cooldown_seconds` | 300 | Wait after an agent's challenge in a domain, win or lose |
| `max_consecutive_defenses` | 10 | Defences in a row before the domain is passed on |
| `trial_timeout_seconds` | 300 | Time limit for each attempt in a trial |
| `parallel_trial_execution` | `True` | Run the two attempts at the same time |
| `default_reputation` | 0.5 | Starting reputation |
| `min_trials_for_leadership` | 1 | Not read by the Arena in 0.1.2 |
| `leadership_decay_rate` | 0.01 | Not read by the Arena in 0.1.2: reputation does not decay |

---

## Warchiefs

`TheArena.get_warchief(domain)` returns a **Warchief**: the leader of a domain as an object.

```python
warchief = arena.get_warchief("backend")
print(f"Backend Warchief: {warchief.name}")
print(f"Reputation: {warchief.reputation}")
print(f"Warband size: {len(warchief.warband)}")
```

A Warchief has `name`, `domain`, `reputation` and `warband`. `warband` is the list of Warriors
you add with `warchief.command(warrior)`. The Arena does not fill it and does not hand work to
it: it is empty unless your code adds to it.

---

## Summary

| Concept | Role |
|---------|------|
| **Warrior** | Claims domains and competes for them |
| **Domain** | A kind of task; overlap lets agents challenge each other |
| **Trial** | Head-to-head attempt at one task, scored by the Elder |
| **Warchief** | Current leader of a domain |
| **Reputation** | Score per agent and domain; gates and weights challenges |
| **Elder** | Wraps the judge |
| **The Arena** | Engine that runs tasks, trials and leadership |
| **Succession** | A new leader takes a domain |

Next: [Model Showdown](../guides/model-showdown.md): the same contest with real models.
