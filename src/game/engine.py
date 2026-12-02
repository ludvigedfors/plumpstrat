import random
import time
from typing import Callable

from plumpstrat.src.game.rules import (
    ScoringFn,
    apply_action,
    default_scoring,
    get_legal_actions,
    get_observation,
)
from plumpstrat.src.game.state import BIDDING, ROUND_OVER, GameState, Observation

AgentFn = Callable[[Observation, list[int]], int]


class PlumpEngine:
    def __init__(
        self,
        num_players: int = 4,
        hand_schedule: tuple[int, ...] = (13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1),
        bidding_mode: str = "simultaneous",
        use_trump: bool = False,
        scoring_fn: ScoringFn = default_scoring,
    ) -> None:
        self.num_players = num_players
        self.hand_schedule = hand_schedule
        self.bidding_mode = bidding_mode
        self.use_trump = use_trump
        self.scoring_fn = scoring_fn

    def deal_round(
        self,
        hand_size: int,
        dealer: int,
        rng: random.Random,
        match_scores: list[int] | None = None,
    ) -> GameState:
        cards_needed = self.num_players * hand_size
        if cards_needed > 52:
            raise ValueError(f"Cannot deal {cards_needed} cards from a 52-card deck.")

        deck = list(range(52))
        rng.shuffle(deck)

        hands = [
            deck[i * hand_size : (i + 1) * hand_size]
            for i in range(self.num_players)
        ]

        # Flip top remaining card for trump if cards remain in the deck
        trump_suit = (
            deck[cards_needed] // 13
            if self.use_trump and cards_needed < 52
            else None
        )

        return GameState(
            num_players=self.num_players,
            hand_size=hand_size,
            dealer=dealer,
            trump_suit=trump_suit,
            phase=BIDDING,
            active_player=(dealer + 1) % self.num_players,
            hands=hands,
            bids=[-1] * self.num_players,
            tricks_won=[0] * self.num_players,
            current_trick=[],
            played_cards=[],
            known_voids=[0] * self.num_players,
            match_scores=(
                match_scores.copy()
                if match_scores is not None
                else [0] * self.num_players
            ),
        )

    def legal_actions(self, state: GameState) -> list[int]:
        return get_legal_actions(state, self.bidding_mode)

    def observe(self, state: GameState, player_id: int) -> Observation:
        return get_observation(state, player_id, self.bidding_mode)

    def step(self, state: GameState, action: int) -> GameState:
        return apply_action(state, action, self.scoring_fn)

    def play_round(
        self,
        agents: list[AgentFn],
        hand_size: int,
        dealer: int,
        rng: random.Random,
        match_scores: list[int] | None = None,
    ) -> GameState:
        state = self.deal_round(hand_size, dealer, rng, match_scores)
        while state.phase != ROUND_OVER:
            p = state.active_player
            obs = self.observe(state, p)
            legal = self.legal_actions(state)
            action = agents[p](obs, legal)
            self.step(state, action)
        return state

    def play_match(
        self,
        agents: list[AgentFn],
        rng: random.Random,
    ) -> list[int]:
        if len(agents) != self.num_players:
            raise ValueError(f"Expected {self.num_players} agents, got {len(agents)}.")

        scores = [0] * self.num_players
        dealer = rng.randrange(self.num_players)

        for hand_size in self.hand_schedule:
            final_state = self.play_round(agents, hand_size, dealer, rng, scores)
            scores = final_state.match_scores
            dealer = (dealer + 1) % self.num_players

        return scores


if __name__ == "__main__":
    rng = random.Random(42)
    engine = PlumpEngine(num_players=4, bidding_mode="simultaneous")

    def random_agent(obs: Observation, legal: list[int]) -> int:
        return rng.choice(legal)

    agents = [random_agent] * 4
    n_matches = 1_000
    t0 = time.perf_counter()

    totals = [0] * 4
    for _ in range(n_matches):
        res = engine.play_match(agents, rng)
        for i, s in enumerate(res):
            totals[i] += s

    elapsed = time.perf_counter() - t0
    total_rounds = n_matches * len(engine.hand_schedule)
    print(f"Ran {n_matches} matches ({total_rounds:,} rounds) in {elapsed:.3f}s")
    print(f"Throughput: {total_rounds / elapsed:,.0f} rounds/sec")
    print(f"Avg random match scores: {[round(t / n_matches, 2) for t in totals]}")