import random

from plumpstrat.src.game.engine import AgentFn, PlumpEngine
from plumpstrat.src.game.state import BIDDING, PLAYING, ROUND_OVER, SUITS, card_str, hand_str
from plumpstrat.src.game.player import human_agent
from plumpstrat.src.bots.greedybot import greedy_agent

def watch_round(
    engine: PlumpEngine,
    agents: list[AgentFn],
    hand_size: int,
    dealer: int,
    rng: random.Random,
    show_all_hands: bool = True,
) -> None:
    state = engine.deal_round(hand_size, dealer, rng)
    trump = SUITS[state.trump_suit] if state.trump_suit is not None else "None"

    print(f"=== Round: {hand_size} cards | Dealer: P{dealer} | Trump: {trump} ===")
    if show_all_hands:
        for i, hand in enumerate(state.hands):
            print(f"  P{i}: {hand_str(hand)}")

    trick_num = 1
    while state.phase != ROUND_OVER:
        p = state.active_player
        phase_before = state.phase
        is_lead = phase_before == PLAYING and len(state.current_trick) == 0
        prev_tricks = state.tricks_won.copy()
        prev_void = state.known_voids[p]

        obs = engine.observe(state, p)
        legal = engine.legal_actions(state)
        action = agents[p](obs, legal)
        engine.step(state, action)

        if phase_before == BIDDING and state.phase == PLAYING:
            bids_str = "  ".join(f"P{i}={b}" for i, b in enumerate(state.bids))
            print(f"\nBids: {bids_str}  (total={sum(state.bids)}/{hand_size})")

        elif phase_before == PLAYING:
            if is_lead:
                print(f"\nTrick {trick_num}:")

            # Detect if this play revealed a new void in state.known_voids[p]
            new_void = state.known_voids[p] ^ prev_void
            void_note = (
                f"  [void in {SUITS[new_void.bit_length() - 1]}]"
                if new_void
                else ""
            )
            print(f"  P{p} plays {card_str(action)}{void_note}")

            
            # apply_action clears current_trick as soon as the trick resolves
            if not state.current_trick:
                winner = next(
                    i for i in range(state.num_players)
                    if state.tricks_won[i] > prev_tricks[i]
                )
                
                print(
                    f"  -> P{winner} wins "
                    f"(tricks: {state.tricks_won[winner]}/{state.bids[winner]})"
                )
                trick_num += 1

    
    print("\n=== Round Result ===")
    for i in range(state.num_players):
        pts = engine.scoring_fn(state.bids[i], state.tricks_won[i])
        status = "HIT" if state.bids[i] == state.tricks_won[i] else "PLUMP"
        print(f"  P{i}: bid {state.bids[i]}, won {state.tricks_won[i]} -> +{pts} pts ({status})")


if __name__ == "__main__":
    rng = random.Random()
    engine = PlumpEngine(num_players=4, bidding_mode="simultaneous")
    bot = lambda obs, legal: rng.choice(legal)

    agents = [human_agent, greedy_agent, bot, bot]
    watch_round(engine, agents, hand_size=4, dealer=0, rng=rng)