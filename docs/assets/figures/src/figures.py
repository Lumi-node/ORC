#!/usr/bin/env python3
"""README figures for ORC. Run: python3 figures.py  (writes into the folder above)."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from figkit import Fig  # noqa: E402

OUT = HERE.parent


def round_() -> Fig:
    """One task through the Arena, as orc/arena/arena.py and orc/arena/trial.py run it."""
    f = Fig(
        780, 350,
        "One task in the Arena. A task for the database domain arrives. If no other agent "
        "that claims the domain challenges, the current leader handles it alone. If one "
        "does, the leader and that challenger both attempt the task, the judge scores the "
        "two attempts, and the winner becomes the leader that handles the next tasks of "
        "the domain. A tie keeps the leader.",
    )
    f.tag(24, 22, "One task in the Arena")

    f.box(24, 112, 124, 60, "Task", "domain: database", id="task")
    f.box(190, 112, 128, 60, "Arena", "finds the leader", id="arena")
    f.link("task", "arena")

    # A challenge: the leader and one challenger attempt the same task.
    f.group(370, 40, 262, 172, id="trial")
    f.tag(386, 59, "If a challenger steps in")
    f.box(386, 72, 120, 50, "Leader", "attempts it", id="lead")
    f.box(386, 144, 120, 50, "Challenger", "attempts it", id="chal")
    f.box(530, 72, 88, 122, "Judge", "scores both", id="judge")
    f.link("arena", "lead", a_at=0.3)
    f.link("arena", "chal", a_at=0.7)
    f.link("lead", "judge", b_at=25 / 122)
    f.link("chal", "judge", b_at=97 / 122)

    f.box(664, 91, 96, 84, "Winner", "leads the domain", kind="accent", id="win")
    f.link("judge", "win")

    # No challenge: the leader runs the task by itself.
    f.box(386, 252, 232, 48, "Leader handles it alone", id="alone")
    f.link("arena", "alone", a_side="b", b_side="l")
    f.text(262, 236, "no challenger", "note")
    f.arrow((712, 175), (618, 276), via=[(712, 276)], dashed=True, _ends=("win", "alone"))
    f.text(652, 296, "next tasks", "note", "middle")

    f.text(24, 336, "The leader handles every task in its domain until a challenger is "
           "scored higher. A tie keeps the leader.", "say")
    return f


if __name__ == "__main__":
    print(round_().save(OUT / "round"))
