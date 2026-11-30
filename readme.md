
# Plumpstrat

Research scaffold for building Plump card-game bots.

## What is included

- `src/plumpstrat/cards.py` - cards, deck generation, and deterministic seeded dealing.
- `src/plumpstrat/rules.py` - descending/ascending round schedule, exact-bid scoring, and
  the dealer's forbidden-total constraint.
- `src/plumpstrat/engine.py` - a playable multi-round game engine for 2-4 bots.
- `src/plumpstrat/bots/` - bot protocol plus random and heuristic baselines.
- `src/plumpstrat/equity.py` and `training.py` - Monte Carlo dataset starting points and
  a model adapter boundary for scikit-learn/PyTorch.
- `src/plumpstrat/ismcts.py` - an ISMCTS player shell with a safe random rollout baseline.
- `src/plumpstrat/tournament.py` - seeded matchups, Elo updates, and Wilson intervals.

The current engine models a single standard 52-card deck, no trump suit, and follows
the lead suit when possible. These are deliberately isolated assumptions so variants
can be added without changing bot interfaces.

## Run

From this directory:

```powershell
python -m pip install -e ".[dev]"
python -m pytest -q
plumpstrat
```

The project is intentionally runnable without optional ML or plotting dependencies.
Install `.[research]` when implementing the model-training and visualization stages.

