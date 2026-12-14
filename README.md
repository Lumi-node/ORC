<p align="center">
  <img src="https://raw.githubusercontent.com/Lumi-node/ORC/main/docs/assets/figures/banner.jpg" alt="Pixel art of the Arena: an orc challenger raises a burning axe inside a glowing ring on a stone platform, while the current warchief watches from a throne built of server racks. The title reads ORC!! Battle for Control!" width="100%">
</p>

# ORC

**Orchestration by Ruthless Competition.** ORC is a Python library that decides which of your
AI agents handles each kind of task by contest: a challenger and the current leader attempt
the same task, a judge scores both, and the winner handles that kind of task until another
agent beats it.

<p align="center">
  <a href="https://pypi.org/project/orc-arena/"><img src="https://img.shields.io/pypi/v/orc-arena" alt="PyPI version"></a>
  <a href="https://github.com/Lumi-node/ORC/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/Lumi-node/ORC/ci.yml?branch=main&label=CI" alt="CI status"></a>
  <a href="https://github.com/Lumi-node/ORC/blob/main/LICENSE"><img src="https://img.shields.io/github/license/Lumi-node/ORC" alt="License"></a>
  <a href="https://pypi.org/project/orc-arena/"><img src="https://img.shields.io/pypi/pyversions/orc-arena" alt="Python versions"></a>
</p>

This repository is the source of the `orc-arena` package (import name `orc`). It is built on
[dynabots-core](https://github.com/Lumi-node/Dynabots-core), a small package of shared agent
interfaces that pip installs with it. The Dynabots-core repository also holds an older copy of
this engine, named `dynabots-orc`, which is not on PyPI. To use ORC, install `orc-arena`.

> Standard orchestration is weak. Static hierarchies are boring.
> In ORC, leadership is earned in the Arena.

**Status:** version 0.1.2, built for fun and out of curiosity: what happens when agents have to
fight for their jobs? The orc theme is on purpose. The tests cover the arena, trials, judges
and challenge strategies. Nothing in the repository measures whether choosing agents by
contest gives better results than assigning them by hand.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Lumi-node/ORC/main/docs/assets/figures/round-dark.svg">
    <img src="https://raw.githubusercontent.com/Lumi-node/ORC/main/docs/assets/figures/round-light.svg" alt="One task in the Arena. A task for the database domain arrives. If no other agent that claims the domain challenges, the current leader handles it alone. If one does, the leader and that challenger both attempt the task, the judge scores the two attempts, and the winner becomes the leader that handles the next tasks of the domain. A tie keeps the leader." width="760">
  </picture>
</p>

Each agent claims one or more domains, such as `database` or `frontend`. For every domain one
agent is the leader: it handles that domain's tasks. Any other agent that claims the domain may
challenge it on a task. Then both run the task, a judge scores the two results, and the higher
score leads the domain from then on. Leadership is therefore decided by results on real tasks
instead of being fixed in code. A challenge runs the task twice, so how often agents challenge
is a setting.

In ORC's own words: agents are **Warriors**, the judge is the **Elder**, the leader of a
domain is its **Warchief**, and a contest is a **Trial** in **The Arena**. Both sets of names
work in code ([the themed API](#the-themed-api)).

## Try it: 30 seconds to combat

```bash
pip install orc-arena
```

Python 3.10 or later. This example needs no model and no API key. Its two agents are stand-ins,
one that always fails (Grog) and one that always succeeds (Thrall), so the judge's choice is
predictable.

```python
import asyncio

from dynabots_core import TaskResult
from orc import Arena, ArenaConfig, MetricsJudge


class StubAgent:
    """Stands in for a real agent: it always succeeds, or always fails."""

    def __init__(self, name, works):
        self.name = name
        self.works = works
        self.capabilities = ["sql"]
        self.domains = ["database"]  # both agents claim the same domain

    async def process_task(self, task, context):
        if self.works:
            return TaskResult.success(task_id=context["task_id"], data=f"{self.name}: done")
        return TaskResult.failure(task_id=context["task_id"], error="query failed")


arena = Arena(
    agents=[
        StubAgent("Grog the Sloppy", works=False),
        StubAgent("Thrall the Careful", works=True),
    ],
    judge=MetricsJudge(),  # scores success, speed and cost; success weighs most
    config=ArenaConfig(challenge_probability=1.0),  # challenge whenever allowed
    on_challenge=lambda leader, challenger, domain: print(f"  {challenger} challenges {leader}"),
    on_succession=lambda old, new, domain: print(f"  {new} now leads '{domain}'"),
)


async def main():
    print("leader at start:", arena.get_warlord("database"))
    for task in ["Add an index", "Fix the slow query", "Archive old rows"]:
        print(task)
        result = await arena.process(task, domain="database")
        print(f"  handled by {result.winner}, trial: {result.was_challenged}")


asyncio.run(main())
```

It prints:

```text
leader at start: Grog the Sloppy
Add an index
  Thrall the Careful challenges Grog the Sloppy
  Thrall the Careful now leads 'database'
  handled by Thrall the Careful, trial: True
Fix the slow query
  Grog the Sloppy challenges Thrall the Careful
  handled by Thrall the Careful, trial: True
Archive old rows
  handled by Thrall the Careful, trial: False
```

Grog leads at the start only because he is listed first. On the first task Thrall
challenges, the judge scores his success above Grog's failure, and Thrall takes over. On the
second task Grog challenges back and loses. On the third, Grog is still waiting out the
cooldown that follows a challenge (300 seconds by default), so nobody challenges and Thrall
handles the task alone. `get_warlord` is the standard API's name for the leader.

## How it works

### Leaders and challenges

These are the rules in [`orc/arena/arena.py`](https://github.com/Lumi-node/ORC/blob/main/orc/arena/arena.py)
and [`orc/arena/trial.py`](https://github.com/Lumi-node/ORC/blob/main/orc/arena/trial.py),
with the defaults from `ArenaConfig`.

- **Domains.** An agent's domains come from its `domains` property, or from `capabilities`
  if it has none. `arena.process(task, domain="database")` sends the task to that domain.
  Without `domain`, the Arena guesses it by looking for domain names and capabilities in the
  task text.
- **The first leader** of a domain is the first agent in the list that claims it.
- **What the leader does.** When nobody challenges, the leader alone runs the task and its
  result is returned. In a contest it defends, and a tie keeps it in place.
- **Who may challenge.** Another agent that claims the domain, has not challenged there in the
  last `challenge_cooldown_seconds` (300), has a reputation of at least
  `min_reputation_to_challenge` (0.2), passes a random draw at `challenge_probability` (0.3),
  and whose `challenge_strategy` agrees. If several qualify, one is drawn at random, weighted by
  reputation.
- **The contest (a trial).** The leader and the challenger run the task at the same time, each
  with a limit of `trial_timeout_seconds` (300). An error or a timeout counts as a failed
  attempt. The judge returns a verdict, and the winner's result is what `process` returns.
- **Reputation.** Every agent starts at 0.5 in each of its domains, kept between 0 and 1. A
  challenger that wins gains 0.1 and the old leader loses 0.1. A leader that defends gains 0.05
  and the challenger loses 0.05.
- **Forced rotation.** After `max_consecutive_defenses` (10) defences in a row, the domain
  passes to the other claimant with the highest reputation.
- **State** is kept in memory. Pass `reputation_store=` (the `ReputationStore` protocol from
  dynabots-core) to also write reputation to your own storage.

Not implemented in 0.1.2, although the names exist: `ArenaConfig.leadership_decay_rate` and
`min_trials_for_leadership` are not read by the Arena, and a leader does not hand work to the
agents it beat (`Warchief.command()` only keeps a list).

### Judges

A judge receives the task and the two attempts and returns a `Verdict` with a winner (or
`"tie"`), the reasoning and per-agent scores.

| Judge | How it decides |
|---|---|
| `MetricsJudge(weights=None, accuracy_checker=None, latency_threshold_ms=5000, cost_threshold=0.10)` | Weighted sum of accuracy, speed and cost, by default 0.5, 0.3 and 0.2. Accuracy is 1 for a successful `TaskResult` and 0 for a failed one, unless you pass `accuracy_checker`, an async function `(task, result) -> 0..1`. Scores less than 0.05 apart are a tie. |
| `LLMJudge(llm, criteria=None, system_prompt=None)` | Shows both results to a model through an `LLMProvider` and asks it, in JSON, which is better against the criteria. |
| `ConsensusJudge(judges, require_majority=True, tiebreaker="first")` | Runs several judges and takes a vote. |

```python
from dynabots_core.providers import OllamaProvider
from orc import ConsensusJudge, Elder, LLMJudge, MetricsJudge

llm = OllamaProvider(model="qwen2.5:7b")  # needs the ollama extra and a running Ollama server

# A model compares the two results
elder = Elder(judge=LLMJudge(llm, criteria=["accuracy", "completeness", "efficiency"]))

# Numbers only
elder = Elder(judge=MetricsJudge(weights={"accuracy": 0.5, "latency": 0.3, "cost": 0.2}))

# Several judges vote
elder = Elder(judge=ConsensusJudge([LLMJudge(llm), MetricsJudge(), MetricsJudge()]))
```

The Arena does not record a cost for an attempt, so in a trial the cost term of `MetricsJudge`
is the same for both agents (0.5).

### Challenge strategies

An agent's `challenge_strategy` attribute decides whether it challenges once the random draw
has passed. Without one, an agent uses `AlwaysChallenge`.

| Strategy | Challenges when |
|---|---|
| `AlwaysChallenge()` | Always. |
| `ReputationBased(threshold=0.1)` | Its reputation in the domain exceeds the leader's by more than `threshold`. |
| `CooldownStrategy(base_cooldown=300, loss_multiplier=2.0, max_cooldown=3600)` | Its own cooldown has passed. The cooldown grows after each loss you record with `record_loss(domain)`; the Arena does not call it, so used alone this behaves like `AlwaysChallenge`. |
| `SpecialistStrategy(specialties=None, min_reputation=0.3)` | The domain is one of `specialties` and its reputation is at least `min_reputation`. |

```python
from orc import AlwaysChallenge, CooldownStrategy, ReputationBased, SpecialistStrategy

agent.challenge_strategy = AlwaysChallenge()  # the default
agent.challenge_strategy = ReputationBased(threshold=0.1)
agent.challenge_strategy = CooldownStrategy(base_cooldown=60)
agent.challenge_strategy = SpecialistStrategy(specialties=["database"])
```

### The themed API

The same engine is also available under ORC's own names. `TheArena` is a subclass of `Arena`.

| ORC name | Plain meaning | Standard API |
|---|---|---|
| `Warrior` | An agent that sends each task to one model with one system prompt | Any object with `name`, `capabilities` and `process_task` |
| `Elder` | The judge | A `Judge` such as `MetricsJudge` |
| `TheArena` | The arena; `battle()` is `process()`, and it prints a line for each challenge, succession and verdict | `Arena` |
| `Warchief` | The leader of a domain, as returned by `get_warchief(domain)` | `get_warlord(domain)`, which returns the name |

```python
import asyncio

from dynabots_core.providers import OllamaProvider
from orc import Elder, LLMJudge, TheArena, Warrior

qwen = OllamaProvider(model="qwen2.5:7b")  # local models pulled with `ollama pull`
gemma = OllamaProvider(model="gemma3:1b")

grog = Warrior(
    name="Grog",
    llm_client=qwen,  # an LLMProvider; a plain string gives a stand-in that calls no model
    system_prompt="You are a senior backend developer.",
    capabilities=["code_review", "debugging"],
    domains=["backend", "python"],
)
thrall = Warrior(
    name="Thrall",
    llm_client=gemma,
    system_prompt="You are an infrastructure architect.",
    capabilities=["system_design", "scaling"],
    domains=["backend", "infrastructure"],  # shares "backend" with Grog
)

elder = Elder(judge=LLMJudge(qwen, criteria=["correctness", "clarity"]))
arena = TheArena(warriors=[grog, thrall], elder=elder, challenge_probability=0.5)


async def main():
    result = await arena.battle("Optimize the database connection pooling", domain="backend")
    print(result.winner, result.was_challenged)
    print(arena.get_warchief("backend"))


asyncio.run(main())
```

Two details of `Warrior` and `Elder`:

- `llm_client` takes an `LLMProvider` object. A string such as `"gpt-4o"` does not select a
  model: the Warrior then returns a stand-in answer after a random 50 to 500 ms. Two stand-ins
  judged by `MetricsJudge` always tie, and a tie keeps the leader.
- `Elder(llm=provider, evaluation_criteria="correctness, clarity")` builds an `LLMJudge`. With
  neither `judge` nor `llm`, an Elder uses `MetricsJudge`; `evaluator_model` is stored but not used.

### Real models

Agents and `LLMJudge` reach models through the `LLMProvider` protocol from dynabots-core, which
has providers for Ollama, OpenAI and Anthropic:

```python
from anthropic import AsyncAnthropic
from openai import AsyncOpenAI

from dynabots_core.providers import AnthropicProvider, OllamaProvider, OpenAIProvider

local = OllamaProvider(model="qwen2.5:7b")
openai = OpenAIProvider(AsyncOpenAI(), model="gpt-4o")
claude = AnthropicProvider(AsyncAnthropic(), model="claude-opus-5-5")
```

The OpenAI and Anthropic providers take a client you create. Pass `model=` to
`AnthropicProvider`: the default in the dynabots-core release on PyPI is a Claude model that
Anthropic has since retired.
[`examples/model_showdown.py`](https://github.com/Lumi-node/ORC/blob/main/examples/model_showdown.py)
runs up to three local Ollama models against each other on five coding tasks, with an
`LLMJudge`; without Ollama it falls back to stand-ins.

## What it can be used for

- Comparing two versions of an agent on the tasks it really receives, with a running record.
- Comparing models or prompts on the same tasks and keeping a leaderboard per domain.
- Letting a new agent take over a domain only after it beats the current one.

## Reference

### Install

```bash
pip install orc-arena               # ORC and dynabots-core, no model SDKs
pip install "orc-arena[openai]"     # with the OpenAI SDK
pip install "orc-arena[anthropic]"  # with the Anthropic SDK
pip install "orc-arena[ollama]"     # with the Ollama client, for local models
pip install "orc-arena[all]"        # all three
```

### `ArenaConfig`

| Field | Default | Effect |
|---|---|---|
| `challenge_probability` | 0.3 | Chance that an eligible agent considers challenging on a task |
| `min_reputation_to_challenge` | 0.2 | Lowest reputation that may challenge |
| `challenge_cooldown_seconds` | 300 | Wait after an agent's challenge in a domain, win or lose |
| `max_consecutive_defenses` | 10 | Defences in a row before the domain is passed on |
| `trial_timeout_seconds` | 300 | Time limit for each attempt in a trial |
| `parallel_trial_execution` | `True` | Run the two attempts at the same time |
| `default_reputation` | 0.5 | Starting reputation |
| `min_trials_for_leadership` | 1 | Not used in 0.1.2 |
| `leadership_decay_rate` | 0.01 | Not used in 0.1.2 |

### `Arena`

| Call | Returns |
|---|---|
| `Arena(agents, judge, config=None, reputation_store=None, on_challenge=None, on_succession=None, on_trial_complete=None)` | The arena. `on_challenge(leader, challenger, domain)` and `on_succession(old, new, domain)` are called with names; `on_trial_complete(verdict)` with the `Verdict`. |
| `await arena.process(task, domain=None, context=None)` | A `TrialResult`: `winner`, `winner_result` (a `TaskResult`), `data`, `was_challenged`, `verdict`, both attempts, `duration_ms` |
| `arena.get_warlord(domain)` | The leader's name, or `None` |
| `arena.get_reputation(agent_name, domain)` | A number from 0 to 1 |
| `arena.get_leaderboard(domain, limit=10)` | Dicts with `agent`, `reputation`, `wins`, `losses`, `is_warlord`, best first |
| `arena.get_trial_history(limit=50)` | The latest `TrialResult`s of contested tasks |
| `arena.register_agent(agent)`, `arena.unregister_agent(name)` | Add or remove an agent |

```python
for entry in arena.get_leaderboard("backend", limit=5):
    role = "leader" if entry["is_warlord"] else ""
    print(f"{entry['agent']}: reputation {entry['reputation']:.2f}, "
          f"won {entry['wins']}, lost {entry['losses']} {role}")
```

### Examples

| File | What it runs |
|---|---|
| [`examples/quick_battle.py`](https://github.com/Lumi-node/ORC/blob/main/examples/quick_battle.py) | Three stand-in Warriors on five tasks; no model needed |
| [`examples/full_campaign.py`](https://github.com/Lumi-node/ORC/blob/main/examples/full_campaign.py) | Stand-in Warriors across four domains, a challenge strategy, leaderboards |
| [`examples/model_showdown.py`](https://github.com/Lumi-node/ORC/blob/main/examples/model_showdown.py) | Local Ollama models on coding tasks, judged by a model |

### Docker

```bash
docker build -t orc .
docker run orc  # runs examples/quick_battle.py
```

### Development

```bash
git clone https://github.com/Lumi-node/ORC.git
cd ORC
pip install -e ".[dev]"
pytest tests/ -v
python examples/quick_battle.py
```

### Repository layout

```text
orc/             the orc-arena package
  arena/         Arena, ArenaConfig, Trial, TrialResult
  judges/        MetricsJudge, LLMJudge, ConsensusJudge
  strategies/    AlwaysChallenge, ReputationBased, CooldownStrategy, SpecialistStrategy
  themed/        Warrior, Elder, Warchief, TheArena
dynabots_core/   a copy of dynabots-core kept in this repository; not part of the orc-arena package
examples/        runnable examples
tests/           pytest suite
docs/            documentation site source; figure sources in docs/assets/figures/src
```

## License

Apache License 2.0. See [LICENSE](https://github.com/Lumi-node/ORC/blob/main/LICENSE) and
[NOTICE](https://github.com/Lumi-node/ORC/blob/main/NOTICE).
