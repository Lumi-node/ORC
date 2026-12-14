# Quick Start

Run your first battle in five minutes. No model and no API key are needed.

---

## Step 1: Create Your First Warriors

A **Warrior** is an agent. It has a name, a model client, a system prompt, and the domains it
claims.

```python
from orc import Warrior

grok = Warrior(
    name="Grok",
    llm_client="stand-in",  # a string gives a stand-in: no model is called
    system_prompt="You are a powerful orc warrior with combat expertise.",
    capabilities=["melee_combat", "strategy", "leadership"],
    domains=["combat", "strategy"],  # Grok claims these domains
)
```

**Key points:**

- A string for `llm_client` makes a stand-in Warrior. It returns a success after a random 50 to
  500 ms and calls no model. To use a real model, pass an `LLMProvider` object instead (see
  [Model Showdown](../guides/model-showdown.md)).
- `domains` are the kinds of task the Warrior claims. Two Warriors that claim the same domain
  can challenge each other there. That is how trials happen.
- `capabilities` are labels. If a Warrior has no `domains`, the Arena uses its capabilities as
  domains. When you do not name a domain for a task, the Arena also looks for capability names
  in the task text.

---

## Step 2: Create an Elder

An **Elder** judges each contest. `Elder(judge=MetricsJudge())` scores with numbers only, so it
needs no model.

```python
from orc import Elder, MetricsJudge

elder = Elder(judge=MetricsJudge())
```

**Judge types:**

- `MetricsJudge`: weighted sum of accuracy, speed and cost; no model needed
- `LLMJudge`: asks a model which result is better (needs a provider such as Ollama, OpenAI or Anthropic)
- `ConsensusJudge`: runs several judges and takes a vote

---

## Step 3: Enter The Arena

`TheArena` runs the tasks. Pass the domain of each task with `domain=`.

The complete `battle.py`:

```python
import asyncio

from orc import Elder, MetricsJudge, TheArena, Warrior


async def main():
    # Create Warriors. A string for llm_client makes a stand-in that calls no model.
    grok = Warrior(
        name="Grok",
        llm_client="stand-in",
        system_prompt="You are a powerful orc warrior with combat expertise.",
        capabilities=["melee_combat", "strategy", "leadership"],
        domains=["combat", "strategy"],
    )

    thrall = Warrior(
        name="Thrall",
        llm_client="stand-in",
        system_prompt="You are a wise shaman with magical abilities.",
        capabilities=["magic", "healing", "combat_magic"],
        domains=["combat", "magic"],
    )

    sylvanas = Warrior(
        name="Sylvanas",
        llm_client="stand-in",
        system_prompt="You are a cunning dark ranger with stealth tactics.",
        capabilities=["archery", "dark_magic", "tactics"],
        domains=["combat", "magic", "strategy"],
    )

    # The Elder judges with numbers only, so no model is needed.
    elder = Elder(judge=MetricsJudge())

    # Enter The Arena
    arena = TheArena(
        warriors=[grok, thrall, sylvanas],
        elder=elder,
        challenge_probability=0.8,
    )

    battles = [
        ("Lead the charge against the enemy fortress", "combat"),
        ("Cast a devastating spell on the battlefield", "magic"),
        ("Plan the siege of the northern stronghold", "strategy"),
        ("Defend the war camp from a surprise attack", "combat"),
        ("Duel the enemy champion in single combat", "combat"),
    ]

    for task, domain in battles:
        print(f"\n--- {task} ({domain}) ---")
        result = await arena.battle(task, domain=domain)
        print(f"Victor: {result.winner} (trial: {result.was_challenged})")

    print("\nFINAL STANDINGS")
    for domain in ["combat", "magic", "strategy"]:
        print(f"\n{domain.upper()}:")
        for i, entry in enumerate(arena.get_leaderboard(domain), 1):
            crown = " [WARCHIEF]" if entry["is_warlord"] else ""
            print(
                f"  {i}. {entry['agent']:10s} "
                f"Rep: {entry['reputation']:.2f}  "
                f"W:{entry['wins']} L:{entry['losses']}{crown}"
            )


asyncio.run(main())
```

Run it:

```bash
python battle.py
```

A run prints this (the order of challengers varies from run to run, because challenges are
drawn at random):

```text
--- Lead the charge against the enemy fortress (combat) ---

⚔️ CHALLENGE: Thrall challenges Grok for the 'combat' domain!
  ⚖️ The Elder declares a TIE — Warchief retains the throne!
Victor: Grok (trial: True)

--- Cast a devastating spell on the battlefield (magic) ---

⚔️ CHALLENGE: Sylvanas challenges Thrall for the 'magic' domain!
  ⚖️ The Elder declares a TIE — Warchief retains the throne!
Victor: Thrall (trial: True)

--- Plan the siege of the northern stronghold (strategy) ---

⚔️ CHALLENGE: Sylvanas challenges Grok for the 'strategy' domain!
  ⚖️ The Elder declares a TIE — Warchief retains the throne!
Victor: Grok (trial: True)

--- Defend the war camp from a surprise attack (combat) ---

⚔️ CHALLENGE: Sylvanas challenges Grok for the 'combat' domain!
  ⚖️ The Elder declares a TIE — Warchief retains the throne!
Victor: Grok (trial: True)

--- Duel the enemy champion in single combat (combat) ---
Victor: Grok (trial: False)

FINAL STANDINGS

COMBAT:
  1. Grok       Rep: 0.60  W:2 L:0 [WARCHIEF]
  2. Thrall     Rep: 0.45  W:0 L:1
  3. Sylvanas   Rep: 0.45  W:0 L:1

MAGIC:
  1. Thrall     Rep: 0.55  W:1 L:0 [WARCHIEF]
  2. Sylvanas   Rep: 0.45  W:0 L:1

STRATEGY:
  1. Grok       Rep: 0.55  W:1 L:0 [WARCHIEF]
  2. Sylvanas   Rep: 0.45  W:0 L:1
```

---

## What Just Happened?

1. Each Warrior claimed domains. For every domain, the first Warrior in the list that claims it
   became its Warchief: Grok for `combat` and `strategy`, Thrall for `magic`.
2. On a task, a Warrior that claims the domain may challenge. The chance is
   `challenge_probability` (0.8 here), and the last task drew no challenge.
3. In a trial both Warriors ran the task and the Elder scored them. Stand-ins both succeed, and
   their speeds differ by too little to matter, so every verdict was a **tie**.
4. A tie keeps the Warchief, and it still counts as a defence: the defender gains 0.05
   reputation and the challenger loses 0.05.
5. Nobody lost a domain, because stand-ins cannot tell the Elder anything to choose by.

---

## Step 4: Agents That Differ

For a contest to change anything, the two attempts have to differ. This example uses two
agent classes of your own, one that always fails and one that always succeeds. The standard
`Arena` takes any object with `name`, `capabilities` and `process_task`.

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

On the first task Thrall challenges and the judge scores his success above Grog's failure, so
Thrall takes over. On the second, Grog challenges back and loses. On the third, Grog is still in
the 300-second cooldown that follows a challenge, so nobody challenges and Thrall handles the
task alone.

---

## Next Steps

- **[Core Concepts](concepts.md)**: the rules of the Arena in detail
- **[Model Showdown](../guides/model-showdown.md)**: compare real models
- **[Custom Judges](../guides/custom-judges.md)**: build your own evaluation logic
- **[Challenge Strategies](../guides/strategies.md)**: control when Warriors challenge
