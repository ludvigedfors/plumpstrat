from typing import Callable
from plumpstrat.src.game.state import BIDDING, PLAYING, ROUND_OVER, GameState, Observation

ScoringFn = Callable[[int, int], int]


def default_scoring(bid: int, tricks_won: int) -> int:
    """5 for hitting a 0-bid, 10 + bid for hitting >= 1, 0 on miss."""
    if bid != tricks_won:
        return 0
    return 5 if bid == 0 else 10 + bid


def get_legal_actions(
    state: GameState,
    bidding_mode: str = "simultaneous",
) -> list[int]:
    if state.phase == BIDDING:
        actions = list(range(state.hand_size + 1))
        if bidding_mode == "sequential" and state.active_player == state.dealer:
            forbidden = state.hand_size - sum(b for b in state.bids if b >= 0)
            if 0 <= forbidden <= state.hand_size:
                actions.remove(forbidden)
        return actions

    if state.phase == PLAYING:
        hand = state.hands[state.active_player]
        if not state.current_trick:
            return hand.copy()

        led_suit = state.current_trick[0][1] // 13
        matching = [c for c in hand if c // 13 == led_suit]
        return matching if matching else hand.copy()

    return []


def trick_winner(trick: list[tuple[int, int]], trump_suit: int | None) -> int:
    """Return player_id who won the trick."""
    best_player, best_card = trick[0]
    best_suit = best_card // 13
    best_rank = best_card % 13

    for player, card in trick[1:]:
        suit = card // 13
        rank = card % 13
        if suit == best_suit:
            if rank > best_rank:
                best_player, best_rank = player, rank
        elif trump_suit is not None and suit == trump_suit:
            best_player, best_suit, best_rank = player, suit, rank

    return best_player


def apply_action(
    state: GameState,
    action: int,
    scoring_fn: ScoringFn = default_scoring,
) -> GameState:
    """Advance state in place with a legal action (bid or card 0-51)."""
    p = state.active_player

    if state.phase == BIDDING:
        state.bids[p] = action
        if p == state.dealer:
            # Bidding starts at (dealer + 1) % N, so dealer is always last
            state.phase = PLAYING
            order = (
                (state.dealer + 1 + i) % state.num_players
                for i in range(state.num_players)
            )
            state.active_player = max(order, key=lambda pid: state.bids[pid])
        else:
            state.active_player = (p + 1) % state.num_players
        return state

    if state.phase == PLAYING:
        state.hands[p].remove(action)

        # Track void if player failed to follow the led suit
        if state.current_trick:
            led_suit = state.current_trick[0][1] // 13
            if (action // 13) != led_suit:
                state.known_voids[p] |= 1 << led_suit

        state.current_trick.append((p, action))
        state.played_cards.append(action)

        if len(state.current_trick) == state.num_players:
            winner = trick_winner(state.current_trick, state.trump_suit)
            state.tricks_won[winner] += 1
            state.current_trick.clear()

            if not state.hands[winner]:
                state.phase = ROUND_OVER
                for i in range(state.num_players):
                    state.match_scores[i] += scoring_fn(
                        state.bids[i], state.tricks_won[i]
                    )
            else:
                state.active_player = winner
        else:
            state.active_player = (p + 1) % state.num_players

    return state


def get_observation(
    state: GameState,
    player_id: int,
    bidding_mode: str = "simultaneous",
) -> Observation:
    """Build an agent-safe view. Hides all bids during simultaneous bidding."""
    if state.phase == BIDDING and bidding_mode == "simultaneous":
        visible_bids = [-1] * state.num_players
    else:
        visible_bids = state.bids.copy()

    return Observation(
        player_id=player_id,
        phase=state.phase,
        hand_size=state.hand_size,
        dealer=state.dealer,
        trump_suit=state.trump_suit,
        my_hand=state.hands[player_id].copy(),
        bids=visible_bids,
        tricks_won=state.tricks_won.copy(),
        current_trick=state.current_trick.copy(),
        played_cards=state.played_cards.copy(),
        known_voids=state.known_voids.copy(),
        match_scores=state.match_scores.copy(),
    )   