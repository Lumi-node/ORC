# Model Showdown

Compare models head-to-head on your own tasks with ORC.

You have several models, such as a hosted one and some local ones, and want to know which
does best on the tasks you really send. Put each in a Warrior, let an Elder judge, and read the
leaderboard.

---

## Setup: Three Warriors, Three Models

This compares three models on data analysis tasks. It needs an OpenAI key, an Anthropic key
and a running Ollama server, and installs with `pip install "orc-arena[all]"`.

```python
import asyncio

from anthropic import AsyncAnthropic
from openai import AsyncOpenAI

from dynabots_core.providers import AnthropicProvider, OllamaProvider, OpenAIProvider
from orc import Elder, LLMJudge, TheArena, Warrior


async def main():
    # A model for the judge itself
    judge_llm = OllamaProvider(model="qwen2.5:72b")

    # Warriors, each using a different model
    gpt4_warrior = Warrior(
        name="GPT-4o",
        llm_client=OpenAIProvider(AsyncOpenAI(), model="gpt-4o"),
        system_prompt="""You are an expert data analyst.
Analyze the provided data thoroughly. Provide insights,
identify patterns, and recommend actions. Be concise but thorough.""",
        domains=["data_analysis", "reporting"],
    )

    claude_warrior = Warrior(
        name="Claude",
        llm_client=AnthropicProvider(AsyncAnthropic(), model="claude-opus-5-5"),
        system_prompt="""You are a meticulous data analyst.
Examine data carefully, look for edge cases, and provide
comprehensive analysis with clear recommendations.""",
        domains=["data_analysis", "reporting"],
    )

    ollama_warrior = Warrior(
        name="Llama",
        llm_client=OllamaProvider(model="llama3.1:70b"),
        system_prompt="""You are a data analyst.
Analyze the data provided and offer insights and recommendations
based on what you observe.""",
        domains=["data_analysis", "reporting"],
    )

    # Elder judge using an LLMJudge
    elder = Elder(
        judge=LLMJudge(
            llm=judge_llm,
            criteria=[
                "accuracy",
                "insight_quality",
                "actionability",
                "clarity",
                "completeness",
            ],
        )
    )

    # Enter The Arena
    arena = TheArena(
        warriors=[gpt4_warrior, claude_warrior, ollama_warrior],
        elder=elder,
        challenge_probability=0.9,  # high, so most tasks become trials
    )

    print("=" * 70)
    print("MODEL SHOWDOWN: DATA ANALYSIS")
    print("=" * 70)
    print(f"Judge: {judge_llm.model}")
    print()

    # Data analysis tasks
    tasks = [
        """Analyze this sales data:
        Q1: 50k revenue, 100 customers
        Q2: 65k revenue, 130 customers
        Q3: 72k revenue, 145 customers
        Q4: 89k revenue, 180 customers

        What trends do you see? What should the company focus on next quarter?""",

        """A/B test results:
        Control (no email): 2.1% conversion rate, 10k users
        Treatment (email):  3.5% conversion rate, 10k users

        Is the difference significant? What's the business impact?""",

        """Customer churn analysis:
        Total customers: 5000
        Churned this month: 250
        Top churn reasons: Price (40%), Feature gaps (35%), Support (25%)

        What's the annual impact? What should we prioritize?""",

        """Product usage patterns:
        Feature A: 80% daily active users use it
        Feature B: 45% daily active users use it
        Feature C: 12% daily active users use it
        Support tickets mention Feature C 60% of the time.

        What does this tell us? What's one hypothesis to test?""",

        """Revenue per customer (RPC):
        Month 1: $50/customer
        Month 3: $55/customer
        Month 6: $48/customer
        Month 9: $44/customer

        Something's wrong. What's likely happening? How would you investigate?""",
    ]

    # Run the showdown
    for i, task in enumerate(tasks, 1):
        print(f"\n--- TASK {i} ---")
        print(task[:100] + "...")
        result = await arena.battle(task, domain="data_analysis")
        print(f"Winner: {result.winner}")
        if result.was_challenged and result.verdict:
            print(f"Verdict: {result.verdict.reasoning[:200]}...")

    # Final leaderboard
    print("\n" + "=" * 70)
    print("FINAL LEADERBOARD")
    print("=" * 70)

    for i, entry in enumerate(arena.get_leaderboard("data_analysis"), 1):
        crown = " CHAMPION" if entry["is_warlord"] else ""
        print(
            f"{i}. {entry['agent']:15s} "
            f"Rep: {entry['reputation']:.3f}  "
            f"W:{entry['wins']} L:{entry['losses']}{crown}"
        )


if __name__ == "__main__":
    asyncio.run(main())
```

The first Warrior in the list, GPT-4o, starts as the leader of both domains. Each task becomes a
trial only when a challenger passes the random draw (90% here) and is out of its 300-second
cooldown, so with three Warriors and five tasks, some tasks run without a trial.

---

## Setup: Local Ollama (No API Keys)

No API keys? Compare local models through Ollama. Install with `pip install "orc-arena[ollama]"`
and pull the models first:

```bash
ollama pull qwen2.5:7b
ollama pull llama3.1:8b
ollama pull mistral:latest
```

```python
from dynabots_core.providers import OllamaProvider
from orc import Elder, LLMJudge, TheArena, Warrior

judge_llm = OllamaProvider(model="qwen2.5:7b")

qwen = Warrior(
    name="Qwen",
    llm_client=OllamaProvider(model="qwen2.5:7b"),
    system_prompt="You are a data analyst...",
    domains=["data_analysis"],
)

llama = Warrior(
    name="Llama",
    llm_client=OllamaProvider(model="llama3.1:8b"),
    system_prompt="You are a data analyst...",
    domains=["data_analysis"],
)

mistral = Warrior(
    name="Mistral",
    llm_client=OllamaProvider(model="mistral:latest"),
    system_prompt="You are a data analyst...",
    domains=["data_analysis"],
)

elder = Elder(judge=LLMJudge(judge_llm, criteria=["accuracy", "clarity"]))
arena = TheArena(warriors=[qwen, llama, mistral], elder=elder, challenge_probability=0.9)
```

The repository also has a ready-made script,
[`examples/model_showdown.py`](https://github.com/Lumi-node/ORC/blob/main/examples/model_showdown.py).
It picks up to three of your installed Ollama models, runs them on five coding tasks with an
`LLMJudge`, and falls back to stand-in Warriors when Ollama is not available.

---

## Reading the Output

The script above prints, for each task, the winner and, when a trial ran, the first 200
characters of the judge's reasoning. The final leaderboard has one line per Warrior: its
reputation in the domain, its trial wins and losses, and `CHAMPION` for the current leader.

What the numbers mean:

- **Wins and losses count trials only.** A task that drew no challenge is handled by the leader
  alone and scores nothing.
- **Reputation** starts at 0.5. A challenger's win moves it by 0.1 and a defence by 0.05, so a
  short run mostly shows who was drawn to challenge.
- **The judge is one model's opinion.** The leader's answer is always shown first, as
  Submission A, and the judge may favour one position. Nothing in the repository measures how
  well an `LLMJudge` agrees with a person or a benchmark.
- **A few tasks are an anecdote.** Use many tasks of the kind you care about before you act on
  the result.

---

## Comparing Prompts

The same model with different system prompts. This assumes the
`elder` from above:

```python
from openai import AsyncOpenAI

from dynabots_core.providers import OpenAIProvider
from orc import TheArena, Warrior

llm = OpenAIProvider(AsyncOpenAI(), model="gpt-4o")

# Analytical prompt
analyst = Warrior(
    name="Analyst-Prompt",
    llm_client=llm,
    system_prompt="""You are a data analyst.
Focus on numbers, trends, and statistical significance.
Be precise and avoid speculation.""",
    domains=["data_analysis"],
)

# Strategic prompt
strategist = Warrior(
    name="Strategist-Prompt",
    llm_client=llm,
    system_prompt="""You are a business strategist.
Analyze data for strategic insights and recommendations.
Think about competitive advantage and market dynamics.""",
    domains=["data_analysis"],
)

# Creative prompt
creative = Warrior(
    name="Creative-Prompt",
    llm_client=llm,
    system_prompt="""You are a creative data storyteller.
Find compelling narratives in the data. Make insights memorable.
Use metaphors and examples to explain findings.""",
    domains=["data_analysis"],
)

arena = TheArena(
    warriors=[analyst, strategist, creative],
    elder=elder,
    challenge_probability=0.9,
)

# Run tasks with arena.battle(task, domain="data_analysis"), then read
# arena.get_leaderboard("data_analysis")
```

---

## Notes

1. **Your own tasks.** The contest uses the tasks you send, so the result says something about
   those tasks and nothing about benchmarks.
2. **Cost.** A trial runs the task twice, plus one judge call. Cost is not tracked: the Arena
   passes no cost to the judge.
3. **Iterating.** Adding a Warrior with a new model or prompt and running the tasks again shows
   where it lands.
4. **Routing.** The domain leaders can be read from `arena.get_warlord(domain)` and used to
   choose a model, if you decide that the leaderboard is evidence enough.

---

## Custom Judge Criteria

For domain-specific evaluation:

```python
elder = Elder(
    judge=LLMJudge(
        llm=judge_llm,
        criteria=[
            "technical_accuracy - Does the analysis correctly interpret the data?",
            "business_insight - Does it reveal actionable business insights?",
            "clarity - Is the explanation clear to a non-technical stakeholder?",
            "depth - Does it go beyond surface-level observations?",
            "risk_awareness - Does it identify potential pitfalls or risks?",
        ],
    )
)
```

The criteria are listed in the judge's prompt. `LLMJudge` also takes a `system_prompt=` that
replaces the default one; a replacement must still ask for the JSON reply the judge parses (see
[Custom Judges](custom-judges.md)).

---

See also: [Custom Judges](custom-judges.md) for building domain-specific evaluation logic.
