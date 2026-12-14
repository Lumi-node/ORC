# ORC — Orchestration by Ruthless Competition

![ORC Banner](assets/banner.jpg)

**Standard orchestration is weak. Static hierarchies are boring. In ORC, leadership is earned in the Arena.**

ORC is a Python library that decides which of your AI agents handles each kind of task by
contest. A challenger and the current leader attempt the same task, a judge scores both, and
the winner handles that kind of task until another agent beats it.

---

## Why ORC?

A common way to run several agents is a fixed router: someone decides in code which agent
gets which task, and that choice stays until someone edits it.

ORC lets the results decide instead. Each agent claims one or more **domains**. For every
domain one agent is the leader. Other agents that claim the domain may challenge it on a task,
both run it, and the higher score leads from then on. Leadership is never permanent, and a
leader that keeps winning is still rotated out after `max_consecutive_defenses` defences.

It is a curiosity, built for fun. The orc theme is on purpose, and nothing in the repository
measures whether choosing agents this way beats assigning them by hand. What the tests cover
is the arena, trials, judges and challenge strategies.

---

## Key Features

=== "Competition-Based"

    Agents claim domains instead of being assigned them. The Warlord holds a domain until a
    challenger beats it in a Trial.

=== "Any LLM Provider"

    An agent is any object with `name`, `capabilities` and `process_task`. The provider
    classes in `dynabots-core` wrap OpenAI, Anthropic and Ollama behind one `LLMProvider`
    protocol, so a Warrior can use any of them, or your own provider.

=== "Pluggable Judges"

    Score trials with numbers (`MetricsJudge`), with a model (`LLMJudge`), by vote
    (`ConsensusJudge`), or with a judge you write.

---

## 30 Seconds to Combat

Install ORC:

```bash
pip install orc-arena
```

Create Warriors and enter The Arena. This example needs no model and no API key: a string for
`llm_client` makes a Warrior that returns a stand-in answer without calling any model.

```python
import asyncio

from orc import Elder, MetricsJudge, TheArena, Warrior


async def main():
    # Create Warriors (agents). Both claim the "backend" domain.
    grog = Warrior(
        name="Grog",
        llm_client="stand-in",
        system_prompt="You are a senior backend developer.",
        domains=["backend", "python"],
    )

    thrall = Warrior(
        name="Thrall",
        llm_client="stand-in",
        system_prompt="You are an infrastructure architect.",
        domains=["backend", "infrastructure"],
    )

    # Create the Elder (judge)
    elder = Elder(judge=MetricsJudge())

    # Enter The Arena
    arena = TheArena(warriors=[grog, thrall], elder=elder, challenge_probability=1.0)

    # Battle for domain leadership
    result = await arena.battle("Optimize database connection pooling", domain="backend")
    print(f"Winner: {result.winner}, trial: {result.was_challenged}")


asyncio.run(main())
```

It prints a challenge line, the Elder's ruling and the winner. Two stand-ins both succeed, so
`MetricsJudge` rules a tie and Grog, who is listed first, keeps the throne. To see a leader
change, use agents that differ, as in the [Quick Start](getting-started/quick-start.md), or
give the Warriors real models ([Model Showdown](guides/model-showdown.md)).

---

## What Happens in The Arena?

```
┌─────────────────────────────────────────────┐
│                  THE ARENA                  │
│                                             │
│  Task arrives → domain given, or guessed    │
│       ↓                                     │
│  Does an agent that claims the domain       │
│  challenge? (random draw + its strategy)    │
│       ↓                                     │
│  NO:  the Warlord handles the task alone    │
│                                             │
│  YES: Trial (head-to-head)                  │
│       ├─ Warlord and challenger both try    │
│       ├─ Elder scores both attempts         │
│       └─ Higher score leads; a tie keeps    │
│          the Warlord                        │
└─────────────────────────────────────────────┘
```

Every domain has a **Warlord**, the current leader. Challengers emerge by chance, trials are
fought, and leadership can change on any contested task.

---

## Themed API

ORC wraps the technical concepts in orc language:

| ORC Theme | What It Is |
|-----------|-----------|
| **Warrior** | An agent: a model (or stand-in) plus a system prompt |
| **Elder** | A judge that scores the two attempts |
| **Warchief** | The leader of a domain, as returned by `get_warchief` |
| **The Arena** | The engine that runs tasks and trials |
| **Trial** | Head-to-head contest on one task |
| **Reputation** | A 0 to 1 score per agent and domain |
| **Domain** | A kind of task that agents claim |
| **Succession** | A change of leader |

Use the themed API for fun, or the standard `Arena` API with your own agent classes. They run
the same engine.

---

## Learn More

- **[Installation Guide](getting-started/installation.md)**: set up ORC
- **[Quick Start](getting-started/quick-start.md)**: run your first battle
- **[Core Concepts](getting-started/concepts.md)**: the rules of the Arena
- **[Model Showdown Guide](guides/model-showdown.md)**: compare models on your tasks
- **[API Reference](reference/arena.md)**: generated from the docstrings

---

## Use Cases

**Comparing models.** Put two or three models on your own tasks and read the leaderboard.

**Comparing prompts.** Test different system prompts against each other on the same tasks.

**Routing between agents.** Let a new agent take over a domain only after it beats the current one.

**Experiments.** Watch how leadership moves under different challenge settings.

These are what the library is shaped for. None of them has been measured against a baseline
in this repository.

---

## Built On

ORC is built on [dynabots-core](https://github.com/Lumi-node/Dynabots-core), a small package of
shared agent interfaces (agent, judge, LLM provider and task result types).

Published on [PyPI](https://pypi.org/project/orc-arena/) as `orc-arena`. Open source under Apache 2.0.

---

**The horde is ready. Enter the Arena.**
