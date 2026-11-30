from dataclasses import dataclass

# Phase constants (plain ints are faster than Enum in tight simulation loops)
BIDDING = 0
PLAYING = 1
ROUND_OVER = 2

SUITS = ("♣", "♦", "♥", "♠")
RANKS = ("2", "3", "4", "5", "6", "7", "8", "9", "T", "J", "Q", "K", "A")


def card_suit(card: int) -> int:
    return card // 13


def card_rank(card: int) -> int:
    return card % 13


def card_str(card: int) -> str:
    return f"{RANKS[card % 13]}{SUITS[card // 13]}"


def hand_str(hand: list[int]) -> str:
    return " ".join(card_str(c) for c in sorted(hand))


def is_void(void_mask: int, suit: int) -> bool:
    """Return True if a player's bitmask indicates they are known void in suit."""
    return (void_mask & (1 << suit)) != 0


@dataclass(slots=True)
class GameState:
    num_players: int
    hand_size: int
    dealer: int
    trump_suit: int | None                # hate playing with this
    phase: int
    active_player: int
    hands: list[list[int]]
    bids: list[int]                       # -1 means not bid yet
    tricks_won: list[int]
    current_trick: list[tuple[int, int]]  # (player_id, card)
    played_cards: list[int]
    known_voids: list[int]                # 4-bit mask per player (bit = 1 << suit)
    match_scores: list[int]               # cumulative scores across rounds

    def clone(self) -> "GameState":
        """Fast manual clone for MCTS rollouts (avoids copy.deepcopy)."""
        return GameState(
            num_players=self.num_players,
            hand_size=self.hand_size,
            dealer=self.dealer,
            trump_suit=self.trump_suit,
            phase=self.phase,
            active_player=self.active_player,
            hands=[h.copy() for h in self.hands],
            bids=self.bids.copy(),
            tricks_won=self.tricks_won.copy(),
            current_trick=self.current_trick.copy(),
            played_cards=self.played_cards.copy(),
            known_voids=self.known_voids.copy(),
            match_scores=self.match_scores.copy(),
        )


@dataclass(slots=True)
class Observation:
    """Information-hiding view passed to agents (never exposes opponent hands)."""
    player_id: int
    phase: int
    hand_size: int
    dealer: int
    trump_suit: int | None
    my_hand: list[int]
    bids: list[int]
    tricks_won: list[int]
    current_trick: list[tuple[int, int]]
    played_cards: list[int]
    known_voids: list[int]
    match_scores: list[int]