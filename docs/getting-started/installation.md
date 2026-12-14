# Installation

Install ORC and check that it imports.

---

## Standard Installation

Install ORC from PyPI:

```bash
pip install orc-arena
```

This installs `orc-arena` (import name `orc`) and `dynabots-core`, with no model SDKs. You can use it right away with stand-in agents that call no model.

---

## With LLM Providers

The provider classes in `dynabots-core` wrap the OpenAI, Anthropic and Ollama SDKs. Install the extra for the ones you use:

### OpenAI

```bash
pip install "orc-arena[openai]"
```

The OpenAI SDK reads the API key from the environment:

```bash
export OPENAI_API_KEY="sk-..."
```

### Anthropic (Claude)

```bash
pip install "orc-arena[anthropic]"
```

The Anthropic SDK reads the API key from the environment:

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

### Ollama (Local Models)

```bash
pip install "orc-arena[ollama]"
```

Requires an Ollama server running locally. No API key is needed. Get Ollama from [ollama.ai](https://ollama.ai).

```bash
ollama pull qwen2.5:7b  # or any model your machine can run
```

### All Providers

```bash
pip install "orc-arena[all]"
```

Installs all three SDKs.

---

## Development Installation

Clone the repository and install in editable mode:

```bash
git clone https://github.com/Lumi-node/ORC.git
cd ORC

pip install -e ".[dev]"  # adds pytest, pytest-asyncio, ruff and build
```

Run tests to verify:

```bash
pytest tests/ -v
```

Run the quick battle example (no model needed):

```bash
python examples/quick_battle.py
```

---

## Verify Installation

Check that ORC imports:

```bash
python -c "from orc import Arena, Warrior, Elder; print('Ready for battle')"
```

You should see:

```
Ready for battle
```

---

## Docker

The repository has a Dockerfile that installs ORC with the dev extra and runs `examples/quick_battle.py`. Build and run:

```bash
docker build -t orc .
docker run orc
```

---

## Python Compatibility

ORC requires **Python 3.10+**. Check your version:

```bash
python --version
```

---

## Next Steps

- **[Quick Start](quick-start.md)** — Run your first battle
- **[Core Concepts](concepts.md)** — Understand Warriors, Elders, and The Arena
- **[Model Showdown](../guides/model-showdown.md)** — Compare models head-to-head
