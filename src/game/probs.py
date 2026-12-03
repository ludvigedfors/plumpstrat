
from dataclasses import dataclass
import math
from plumpstrat.src.game.state import Observation

# Precomputed C(n, k) table for n <= 52, k <= 13
_COMB = [[math.comb(n, k) for k in range(14)] for n in range(53)]


def _comb(n: int, k: int) -> int:
    """Bounds-safe binomial coefficient."""
    if k < 0 or k > n:
        return 0
    return _COMB[n][k]

@dataclass(slots=True)
class UnseenContext:
    """Precomputed once per turn; read-only input for all card probability functions."""
    unseen_by_suit: tuple[tuple[int, ...], ...]   # 4 tuples of unseen card ints (0-51)
    unseen_total: int                             # total unseen cards (includes undealt stub)
    opponents_to_act: list[tuple[int, int, int]]  # (player_id, cards_left, void_mask)

    

def build_unseen_context(obs: Observation) -> UnseenContext:
    '''Build a context object for unseen cards once from obs'''
    pass


def beats_current_trick(obs: Observation, card: int)-> bool:
    '''probability that a card beats the current trick'''
    pass

def p_survives_suit(ctx: UnseenContext, obs: Observation, card: int)-> float:
    '''probability that a card of the current suit will survive'''
    pass

def p_not_trumped(ctx: UnseenContext, obs: Observation, card: int)-> float:
    '''probability that a card of the current suit will not be trumped'''
    pass

def p_win_trick(ctx: UnseenContext, obs: Observation, card: int) -> float: 
    '''total win probability of card'''
    if not beats_current_trick(obs, card):
        return 0.0
    return p_survives_suit(ctx, obs, card) * p_not_trumped(ctx, obs, card)

def future_danger(ctx: UnseenContext, obs: Observation, card: int) -> float:
    '''probability that a card will win a trick in the future if held onto'''
    pass



