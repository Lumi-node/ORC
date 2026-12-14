# Built With

ORC is built on one package of shared interfaces.

---

## dynabots-core

ORC imports its agent, judge, provider and result types from
**[dynabots-core](https://github.com/Lumi-node/Dynabots-core)**, a small package of shared
primitives for the DynaBots family of orchestration frameworks. `pip install orc-arena` installs
it alongside ORC.

### What dynabots-core provides

- **Agent protocol:** the interface an agent has to satisfy (`name`, `capabilities`, `process_task`)
- **Judge protocol:** `evaluate(task, submissions)` returning a `Verdict`, plus the `Submission` type
- **LLMProvider protocol:** one interface over models, with provider classes for OpenAI,
  Anthropic and Ollama
- **TaskResult:** the outcome of a task (success, failure, no action, partial, skipped)
- **Storage protocols:** among them `ReputationStore`, which the Arena can write reputation to

The OpenAI, Anthropic and Ollama SDKs are optional extras of `orc-arena` (`[openai]`,
`[anthropic]`, `[ollama]`), not requirements.

### Why protocols?

ORC asks only that an object has the right methods. Your own agent class, judge or provider
works as long as it matches.

**Want to use ORC with a custom agent?** Give it `name`, `capabilities` and an async
`process_task`. **Want a custom judge?** Give it an async `evaluate`. ORC does not check
anything else.

### This repository's copy

This repository also keeps a `dynabots_core/` folder: a copy of the package. It is not part of
the `orc-arena` wheel, which depends on the `dynabots-core` release on PyPI.

---

## Links

- [dynabots-core on GitHub](https://github.com/Lumi-node/Dynabots-core)
- [dynabots-core on PyPI](https://pypi.org/project/dynabots-core/)
- [ORC on GitHub](https://github.com/Lumi-node/ORC)
- [ORC on PyPI](https://pypi.org/project/orc-arena/)

---

## Open Source

ORC is open source under **Apache 2.0**. Issues and pull requests are welcome on
[GitHub](https://github.com/Lumi-node/ORC).

The horde grows stronger together.
