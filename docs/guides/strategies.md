# Challenge Strategies

Control **when** a Warrior challenges for a domain.

A challenge needs several things in a row. The Arena checks them in this order for every
other agent that claims the domain: the agent is out of its cooldown, its reputation is at
least `min_reputation_to_challenge`, a random draw passes `challenge_probability`, and then
its **challenge strategy** agrees. The strategy is the last word, and you set one per agent.

---

## Overview

A strategy is any object with a `should_challenge` method. Set it on a Warrior (or any agent)
as the `challenge_strategy` attribute. Without one, an agent uses `AlwaysChallenge`.

```python
from orc import Warrior, CooldownStrategy

warrior = Warrior(
    name="Grok",
    llm_client="stand-in",
    system_prompt="...",
    domains=["backend", "python"],
)

# Assign a strategy
warrior.challenge_strategy = CooldownStrategy(base_cooldown=3600)
```

---

## Strategy Types

### 1. AlwaysChallenge

**Always challenges when it is eligible.** This is the default.

```python
from orc import AlwaysChallenge

warrior.challenge_strategy = AlwaysChallenge()
```

- Challenges whenever the cooldown, reputation and random draw allow
- Gives the most trials for a given `challenge_probability`
- Good for tests, and for forcing trials when you want data

---

### 2. ReputationBased

**Challenges only when ahead.** It challenges when its own reputation in the domain is more than
`threshold` above the leader's.

```python
from orc import ReputationBased

# Challenge only if my reputation exceeds the leader's by more than 0.1
warrior.challenge_strategy = ReputationBased(threshold=0.1)
```

**Parameters:**

- `threshold` (default `0.1`): how far above the leader's reputation to be

**Watch out:** every agent starts at 0.5, so a `ReputationBased` agent facing a leader that has
not lost anything has nothing to challenge with. Reputation only moves in trials, so this
strategy mostly waits for other agents to wear the leader down. A domain where every agent
uses it never holds a trial.

---

### 3. CooldownStrategy

**Backs off after losses**, with a longer wait after each one.

```python
from orc import CooldownStrategy

# After 1 recorded loss wait 120 seconds, after 2 wait 240, and so on up to max_cooldown
warrior.challenge_strategy = CooldownStrategy(base_cooldown=60)
```

**Parameters:**

- `base_cooldown` (default 300 seconds)
- `loss_multiplier` (default 2.0): the wait is `base_cooldown` times this, raised to the number of recorded losses
- `max_cooldown` (default 3600 seconds)

**It only knows what you tell it.** The strategy keeps its own loss count, and the Arena does
not update it. Call `strategy.record_loss(domain)` after a loss and `strategy.record_win(domain)`
after a win, for example from the `on_succession` and `on_trial_complete` hooks. Used alone,
without those calls, it never blocks a challenge, so it behaves like `AlwaysChallenge`.

The Arena has its own cooldown as well (`challenge_cooldown_seconds`, 300 by default), which
applies to every agent after each challenge it makes.

---

### 4. SpecialistStrategy

**Challenges only in the domains you list.**

```python
from orc import SpecialistStrategy

# Challenge in "backend" and "python" only
warrior.challenge_strategy = SpecialistStrategy(
    specialties=["backend", "python"]
)
```

**Parameters:**

- `specialties`: domains where the agent challenges. With none, it never challenges.
- `min_reputation` (default 0.3): lowest reputation at which it challenges

A task in a domain outside the list is left to the current leader.

---

## Custom Strategy

A strategy is a plain object with one method. It is called **synchronously**, with keyword
arguments, and returns a bool. `ChallengeStrategy` in `orc.strategies` is a protocol, so
you do not have to subclass it:

```python
class MyCustomStrategy:
    """Custom challenge strategy."""

    def should_challenge(
        self,
        domain: str,
        warlord_name: str,
        warlord_reputation: float,
        challenger_reputation: float,
    ) -> bool:
        """
        Args:
            domain: Domain being contested
            warlord_name: Current leader's name
            warlord_reputation: Leader's reputation in the domain
            challenger_reputation: This agent's reputation in the domain

        Returns:
            True to challenge, False to stay out of it
        """
        return True
```

Do not make `should_challenge` `async`: the Arena would receive a coroutine, which is always
true, and every check would pass.

### Example: Within Reach

```python
class WithinReach:
    """Challenge when no more than `gap` behind the leader."""

    def __init__(self, gap=0.15):
        self.gap = gap

    def should_challenge(
        self, domain, warlord_name, warlord_reputation, challenger_reputation
    ) -> bool:
        return warlord_reputation - challenger_reputation <= self.gap
```

### Example: Time-Based Strategy

```python
from datetime import datetime, timedelta


class TimeBasedStrategy:
    """Challenge a given leader at most once every N hours."""

    def __init__(self, hours_between_challenges=4):
        self.hours = hours_between_challenges
        self.last_challenge = {}

    def should_challenge(
        self, domain, warlord_name, warlord_reputation, challenger_reputation
    ) -> bool:
        key = f"{domain}:{warlord_name}"
        now = datetime.now()

        last = self.last_challenge.get(key)
        if last is None or now - last >= timedelta(hours=self.hours):
            self.last_challenge[key] = now
            return True

        return False
```

---

## Strategy Comparison

| Strategy | Challenges when | Notes |
|----------|-----------------|-------|
| `AlwaysChallenge` | Always | The default |
| `ReputationBased` | Its reputation exceeds the leader's by more than `threshold` | Never starts a challenge between equals |
| `CooldownStrategy` | Its own cooldown has passed | The loss count is yours to maintain |
| `SpecialistStrategy` | The domain is in `specialties` and its reputation is high enough | Never challenges with an empty list |

The warrior archetypes are for fun: Berserker for `AlwaysChallenge`, Tactician for
`ReputationBased`, Shaman for `CooldownStrategy`, Ranger for `SpecialistStrategy`.

---

## Combining with Arena Config

A strategy works **with** the arena settings, not instead of them:

```python
from orc import AlwaysChallenge, ReputationBased, SpecialistStrategy, TheArena

arena = TheArena(
    warriors=[grok, thrall, sylvanas],
    elder=elder,
    challenge_probability=0.5,  # arena-wide chance
)

# And per-warrior strategies
grok.challenge_strategy = AlwaysChallenge()
thrall.challenge_strategy = ReputationBased(threshold=0.15)
sylvanas.challenge_strategy = SpecialistStrategy(specialties=["magic"])
```

**How they combine:**

1. The agent must be out of its cooldown and have enough reputation.
2. A random draw must pass `challenge_probability`.
3. Its strategy must return `True`.
4. If several agents get through, one is drawn at random, weighted by reputation.

---

## Example: Multi-Strategy Battle

```python
import asyncio

from orc import (
    AlwaysChallenge,
    CooldownStrategy,
    Elder,
    MetricsJudge,
    ReputationBased,
    SpecialistStrategy,
    TheArena,
    Warrior,
)


async def main():
    berserker = Warrior(
        name="Berserker",
        llm_client="stand-in",
        system_prompt="Always attack!",
        domains=["combat", "melee"],
    )
    berserker.challenge_strategy = AlwaysChallenge()

    tactician = Warrior(
        name="Tactician",
        llm_client="stand-in",
        system_prompt="Think before acting.",
        domains=["combat", "strategy"],
    )
    tactician.challenge_strategy = ReputationBased(threshold=0.1)

    patient = Warrior(
        name="Patient",
        llm_client="stand-in",
        system_prompt="Wisdom comes with time.",
        domains=["strategy", "magic"],
    )
    patient.challenge_strategy = CooldownStrategy(base_cooldown=120)

    specialist = Warrior(
        name="Specialist",
        llm_client="stand-in",
        system_prompt="Master of my domain.",
        domains=["magic", "healing"],
    )
    specialist.challenge_strategy = SpecialistStrategy(specialties=["magic"])

    arena = TheArena(
        warriors=[berserker, tactician, patient, specialist],
        elder=Elder(judge=MetricsJudge()),
        challenge_probability=0.8,
    )

    tasks = [
        ("Melee combat challenge", "combat"),
        ("Strategic decision required", "strategy"),
        ("Magic spell casting", "magic"),
        ("Healing ritual needed", "healing"),
    ]

    for task, domain in tasks:
        result = await arena.battle(task, domain=domain)
        print(f"{task} -> Winner: {result.winner}")

    for domain in ["combat", "strategy", "magic"]:
        print(f"Warlord of {domain}: {arena.get_warlord(domain)}")


asyncio.run(main())
```

Stand-ins both succeed, so every verdict is a tie and the first agent to claim a domain keeps
it. To see leaders change, give the Warriors real models or use agents whose results differ,
as in the [Quick Start](../getting-started/quick-start.md).

---

## Tips

1. **Test with a high `challenge_probability`.** It shows every strategy in action.
2. **`ReputationBased` needs reputations that differ.** Mix it with agents that challenge.
3. **`CooldownStrategy` needs your calls** to `record_loss` and `record_win`.
4. **Strategies can keep history.** They are ordinary objects.

---

## Next Steps

- Try different strategies and read the leaderboards
- Write a strategy for your domain
- See [Use Cases](use-cases.md)
