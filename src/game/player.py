from plumpstrat.src.game.state import BIDDING, SUITS, Observation, card_str, hand_str
from plumpstrat.src.game.probs import build_unseen_context, future_danger, p_win_trick

def human_agent(obs: Observation, legal: list[int]) -> int:
    trump = SUITS[obs.trump_suit] if obs.trump_suit is not None else "None"

    if obs.phase == BIDDING:
        print(f"\n[P{obs.player_id} BID] Trump: {trump} | Hand: {hand_str(obs.my_hand)}")
        while True:
            raw = input(f"  Enter bid {legal}: ").strip()
            if raw.isdigit() and int(raw) in legal:
                return int(raw)
            print("  Invalid bid, try again.")

    # PLAYING phase: sort legal cards so you can pick by index (0, 1, 2...)
    options = sorted(legal)
    trick_str = " ".join(f"P{p}:{card_str(c)}" for p, c in obs.current_trick) or "(you lead)"
    print(
        f"\n[P{obs.player_id} PLAY] Trump: {trump} | "
        f"Tricks: {obs.tricks_won[obs.player_id]}/{obs.bids[obs.player_id]} | "
        f"Trick: {trick_str}"
    )
    print(f"  Hand:  {hand_str(obs.my_hand)}")
    print("  Legal: " + "  ".join(f"[{i}] {card_str(c)}" for i, c in enumerate(options)))
    # inspect_turn(obs, legal) # Toggle if want to see probs, very cluttery

    while True:
        prompt = "  Pick index (Enter for [0]): " if len(options) == 1 else "  Pick index: "
        raw = input(prompt).strip()
        if raw == "" and len(options) == 1:
            return options[0]
        if raw.isdigit() and 0 <= int(raw) < len(options):
            return options[int(raw)]
        print("  Invalid choice, try again.")


def inspect_turn(obs: Observation, legal: list[int]) -> None:
    ctx = build_unseen_context(obs)  # <-- populated once here
    i = 0
    for card in sorted(legal):
        pw = p_win_trick(ctx, obs, card)
        fd = future_danger(ctx, obs, card)
        print(f"  [{i}]{card_str(card)}: p_win={pw:.2f}, future_danger={fd:.2f}")
        i += 1  