# Custom Judges

How the Elder decides who wins a trial: with numbers, with a model, by vote, or with logic you write.

---

## Judge Types

ORC has three judges. A judge receives the task and the attempts (each a `Submission` with the
agent's name, its `TaskResult`, the time it took and an optional cost) and returns a `Verdict`
with a winner, or `"tie"`, the reasoning and per-agent scores.

---

## 1. MetricsJudge (numbers, no model)

`MetricsJudge` scores each attempt on three terms and adds them with weights:

| Term | Score |
|------|-------|
| `accuracy` | 1 for a successful `TaskResult`, 0 for a failed one. With an `accuracy_checker`, whatever it returns (0 to 1) |
| `latency` | 1 for instant, falling to 0 at `latency_threshold_ms` (default 5000) |
| `cost` | 1 for free, falling to 0 at `cost_threshold` (default 0.10). The Arena records no cost, so both agents get 0.5 |

```python
from orc import Elder, MetricsJudge

# Default weights: accuracy 0.5, latency 0.3, cost 0.2
judge = MetricsJudge()

# Care mostly about speed
judge = MetricsJudge(weights={"accuracy": 0.3, "latency": 0.7})

elder = Elder(judge=judge)
```

Only the keys `accuracy`, `latency` and `cost` are read. Any other key in `weights` adds
nothing to the score. Scores less than 0.05 apart are a tie, and a tie keeps the leader.

### Checking accuracy yourself

Pass `accuracy_checker`, an async function that takes the task and the `TaskResult` and returns
a number from 0 to 1:

```python
from orc import MetricsJudge


async def mentions_index(task, result):
    """Full marks if the answer mentions an index."""
    text = str(result.data or "")
    return 1.0 if "index" in text.lower() else 0.0


judge = MetricsJudge(accuracy_checker=mentions_index)
```

The checker is the place to put what "correct" means for your tasks: run the code, compare
with a known answer, validate a format.

### Good for

- Tests and local runs: no model, nothing to pay for
- Criteria you can compute
- Latency is measured, so two runs of the same agents can differ slightly

---

## 2. LLMJudge (a model scores)

`LLMJudge` shows both results to a model and asks which is better against your criteria.

```python
from dynabots_core.providers import OllamaProvider
from orc import Elder, LLMJudge

llm = OllamaProvider(model="qwen2.5:7b")  # needs the ollama extra and a running server

judge = LLMJudge(
    llm=llm,
    criteria=["accuracy", "completeness", "clarity"],
)

elder = Elder(judge=judge)
```

### Custom criteria

```python
judge = LLMJudge(
    llm=llm,
    criteria=[
        "Does the response accurately address the task?",
        "Is the reasoning clear and well-structured?",
        "Are there any errors or misconceptions?",
    ],
)
```

### Custom system prompt

`system_prompt` replaces the default prompt. The judge parses the reply as JSON with the keys
below, so a custom prompt has to ask for exactly that. `A` is the leader's attempt and `B` the
challenger's:

```python
judge = LLMJudge(
    llm=llm,
    criteria=["accuracy", "helpfulness", "tone"],
    system_prompt="""You are an expert evaluator of AI assistant responses.
Compare two submissions for the same task on accuracy, helpfulness and tone.

Reply with valid JSON only:
{
    "winner": "A" or "B" or "tie",
    "reasoning": "why",
    "scores": {"A": 0.0-1.0, "B": 0.0-1.0},
    "confidence": 0.0-1.0
}""",
)
```

If the reply is not valid JSON, the judge falls back to looking for "submission b" or
"agent b" in the text and otherwise picks A, with confidence 0.5 and the parse error in
`verdict.metadata`.

### Things to know

- The leader's result is always Submission A. The judge may favour a position, and nothing in
  the repository measures how strong that effect is.
- The judge model is the quality limit of the verdict.
- Every trial costs one judge call on top of the two attempts.

---

## 3. ConsensusJudge (a vote)

`ConsensusJudge` runs several judges on the same attempts and takes a vote.

```python
from orc import ConsensusJudge, Elder, LLMJudge, MetricsJudge

judge = ConsensusJudge([
    MetricsJudge(),
    LLMJudge(llm, criteria=["accuracy"]),
    LLMJudge(llm, criteria=["clarity"]),
])

elder = Elder(judge=judge)
```

With `require_majority=True` (the default) a winner needs more than half the votes; otherwise
the verdict is a tie. `tiebreaker` is `"first"` (default), `"random"` or a judge name, and
applies when judges split evenly and a majority is not required.

### Different models as judges

Different models can reduce one model's bias. This needs OpenAI and Anthropic keys and a
running Ollama server:

```python
from anthropic import AsyncAnthropic
from openai import AsyncOpenAI

from dynabots_core.providers import AnthropicProvider, OllamaProvider, OpenAIProvider
from orc import ConsensusJudge, LLMJudge

judge = ConsensusJudge([
    LLMJudge(
        OpenAIProvider(AsyncOpenAI(), model="gpt-4o"),
        criteria=["accuracy", "completeness"],
    ),
    LLMJudge(
        AnthropicProvider(AsyncAnthropic(), model="claude-opus-5-5"),
        criteria=["accuracy", "clarity"],
    ),
    LLMJudge(
        OllamaProvider(model="qwen2.5:7b"),
        criteria=["accuracy", "helpfulness"],
    ),
])
```

### Weighted votes

There is no weight option. Put a judge in the list twice to give it two votes:

```python
metrics = MetricsJudge()
judge = ConsensusJudge([LLMJudge(llm, criteria=["quality"]), metrics, metrics])
```

### Good for

- Mixing objective and subjective checks
- Not depending on one judge model
- It is slower and costs more: every judge runs on every trial

---

## 4. Writing Your Own Judge

Any object with an async `evaluate(task, submissions)` that returns a `Verdict` is a judge.
This is the `Judge` protocol from `dynabots_core`.

```python
from dynabots_core import Verdict
from dynabots_core.protocols.judge import Submission


class ShorterWins:
    """Prefers the shorter answer from a successful attempt."""

    async def evaluate(self, task: str, submissions: list[Submission]) -> Verdict:
        scores = {}
        for sub in submissions:
            # sub.agent is the agent's name, sub.result is its TaskResult
            ok = sub.result.is_success
            length = len(str(sub.result.data or ""))
            scores[sub.agent] = (1.0 / (1 + length)) if ok else 0.0

        winner = max(scores, key=scores.get)
        loser = min(scores, key=scores.get)

        if scores[winner] == scores[loser]:
            return Verdict(winner="tie", reasoning="Same score", scores=scores)

        return Verdict(
            winner=winner,
            reasoning=f"{winner} gave the shorter successful answer",
            scores=scores,
            confidence=0.9,
        )
```

`Submission` has `agent`, `result`, `latency_ms`, `cost` and `metadata`. The `result` is the
agent's `TaskResult`: `result.data` holds what `process_task` returned. A `Warrior` returns a
dict with `response` and `model`.

### Using it

```python
from orc import Elder, TheArena

elder = Elder(judge=ShorterWins())
arena = TheArena(warriors=[agent1, agent2], elder=elder)
result = await arena.battle("Recommend a new feature", domain="product")
```

### Example: a checker for code answers

A judge can run real checks. This one scores a `Warrior`'s reply by what it contains. The
checks are crude on purpose: replace them with what matters for your tasks, such as running
the tests.

```python
from dynabots_core import Verdict


class CodeQualityJudge:
    """Scores code in the reply by a few surface checks."""

    async def evaluate(self, task, submissions):
        scores = {}
        for sub in submissions:
            data = sub.result.data
            code = data.get("response", "") if isinstance(data, dict) else str(data or "")

            score = 0.0
            score += 0.3 if '"""' in code or "'''" in code else 0.0  # has a docstring
            score += 0.2 if "def test_" in code else 0.0             # has a test
            score += 0.3 if 5 < len(code.splitlines()) < 200 else 0.1
            scores[sub.agent] = score

        winner = max(scores, key=scores.get)
        if len(set(scores.values())) == 1:
            winner = "tie"

        return Verdict(
            winner=winner,
            reasoning=f"Scores: {scores}",
            scores=scores,
            confidence=0.5,
        )
```

---

## Which Judge?

| Situation | Judge | Why |
|-----------|-------|-----|
| Tests and local runs | `MetricsJudge` | No model, quick, nothing to pay for |
| Quality you can compute | `MetricsJudge` + `accuracy_checker` | Your check decides |
| Quality only a reader can judge | `LLMJudge` | A model reads both answers |
| Not trusting one judge | `ConsensusJudge` | Several opinions, one vote |
| Your own rules | A custom judge | Full control |

---

## Tips

1. **A tie keeps the leader.** If a judge returns ties too often, challengers never win.
   `MetricsJudge` ties whenever the two scores are within 0.05.
2. **`LLMJudge` costs tokens.** Long answers make long judge prompts.
3. **`ConsensusJudge` is slower.** Its judges run at the same time, but each still takes a call.
4. **A custom judge can read anything on the result:** `result.data`, `result.duration_ms`,
   `result.error_message`.
5. **Name your criteria.** A judge does better with explicit instructions.

---

## Next Steps

- Use `MetricsJudge` for a first run
- Move to `LLMJudge` when the answers need reading
- Write a custom judge when you can check the answer by code

See also: [Challenge Strategies](strategies.md): control when Warriors challenge for leadership.
