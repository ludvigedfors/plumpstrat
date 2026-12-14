
from dataclasses import dataclass
import math
from plumpstrat.src.game.state import Observation, is_void

# Precomputed C(n, k) table for n <= 52, k <= 13
_COMB = [[math.comb(n, k) for k in range(53)] for n in range(53)]


def _comb(n: int, k: int) -> int:
    '''Bounds-safe binomial coefficient.'''
    if k < 0 or k > n:
        return 0
    return _COMB[n][k]

@dataclass(slots=True)
class UnseenContext:
    '''Precomputed once per turn; read-only input for all card probability functions.'''
    unseen_by_suit: tuple[tuple[int, ...], ...]   # 4 tuples of unseen card ints (0-51)
    unseen_total: int                             # total unseen cards (includes undealt stub)
    opponents_to_act: list[tuple[int, int, int]]  # (player_id, cards_left, void_mask)

    

def build_unseen_context(obs: Observation) -> UnseenContext:
    '''Build a context object for unseen cards once from obs'''     
    # played_cards already includes cards in current_trick
    seen = set(obs.my_hand)
    seen.update(obs.played_cards)

    by_suit: list[list[int]] = [[], [], [], []]
    for card in range(52):
        if card not in seen:
            by_suit[card // 13].append(card)

    unseen_by_suit = tuple(tuple(suit_cards) for suit_cards in by_suit)
    unseen_total = 52 - len(seen)

    num_players = len(obs.bids)
    acted = {player_id for player_id, _ in obs.current_trick}
    acted.add(obs.player_id)

    # every opponent who didnt play in this trick still holds len(my_hand) cards
    cards_left = len(obs.my_hand)
    opponents_to_act: list[tuple[int, int, int]] = []
    for offset in range(1, num_players):
        p = (obs.player_id + offset) % num_players
        if p not in acted:
            opponents_to_act.append((p, cards_left, obs.known_voids[p]))

    return UnseenContext(
        unseen_by_suit=unseen_by_suit,
        unseen_total=unseen_total,
        opponents_to_act=opponents_to_act,
    )


def beats_current_trick(obs: Observation, card: int)-> bool:
    '''True if card beats the current winning card on the table (or if you lead).'''    
    if not obs.current_trick:
        return True

    # Find the current winning suit and rank on the table
    best_card = obs.current_trick[0][1]                     # leading card
    best_suit = best_card // 13                             # leading suit
    best_rank = best_card % 13                              # leading rank


    for _, played in obs.current_trick[1:]: # compare all cards in the current trick
        suit = played // 13 
        rank = played % 13
        if suit == best_suit:  
            if rank > best_rank:                # updates best card if same suit and higher rank
                best_rank = rank
        elif obs.trump_suit is not None and suit == obs.trump_suit: # if i ever want to use trump suits, i hate it
            best_suit = suit
            best_rank = rank

    # Compare our candidate card against the current winner
    my_suit = card // 13
    my_rank = card % 13
    if my_suit == best_suit:
        return my_rank > best_rank
    return obs.trump_suit is not None and my_suit == obs.trump_suit
    

def p_survives_suit(ctx: UnseenContext, obs: Observation, card: int)-> float:
    '''probability that a card of the current suit will survive'''
    if not ctx.opponents_to_act:
        return 1.0

    suit = card // 13
    higher = sum(1 for c in ctx.unseen_by_suit[suit] if c > card) # how many cards of suit that are higher and unseen
    if higher == 0:
        return 1.0

    # players known void in this suit cannot hold higher cards, so exclude their
    # cards from both the draw count (r_elig) and the unseen pool (u_elig)
    r_elig = 0
    void_cards = 0
    for _, cards_left, void_mask in ctx.opponents_to_act:   # cards left and what the others DONT have
        if is_void(void_mask, suit):
            void_cards += cards_left                        # no. of cards void in suit
        else:
            r_elig += cards_left                            # no. of potential valid draws of suit from opponents who are not void in suit

    if r_elig == 0:
        return 1.0

    u_elig = ctx.unseen_total - void_cards
    denom = _comb(u_elig, r_elig)
    if denom == 0:
        return 1.0
    return _comb(u_elig - higher, r_elig) / denom           # probability that all draws of suit from opponents are lower than card 

def p_not_trumped(ctx: UnseenContext, obs: Observation, card: int)-> float:
    '''probability no opponent still to act is void in led suit and holds a trump.'''
    trump = obs.trump_suit
    if trump is None or (card // 13) == trump or not ctx.opponents_to_act: # playing with trumps, trump suit is played or no opponents left
        return 1.0

    n_trump = len(ctx.unseen_by_suit[trump])
    if n_trump == 0:                                                       # no trump cards left
        return 1.0

    led_suit = obs.current_trick[0][1] // 13 if obs.current_trick else card // 13
    n_led = len(ctx.unseen_by_suit[led_suit])
    u = ctx.unseen_total

    prob_safe = 1.0
    for _, h, void_mask in ctx.opponents_to_act: # (trump logic)
        if is_void(void_mask, trump):
            continue

        if is_void(void_mask, led_suit):
            # Already known void in led suit: only needs >= 1 trump out of non-led cards
            denom = _comb(u - n_led, h)
            p_ruff = 0.0 if denom == 0 else 1.0 - (_comb(u - n_led - n_trump, h) / denom)
        else:
            # Must hold 0 led-suit cards AND >= 1 trump card
            denom = _comb(u, h)
            p_ruff = (
                0.0
                if denom == 0
                else (_comb(u - n_led, h) - _comb(u - n_led - n_trump, h)) / denom
            )

        prob_safe *= 1.0 - p_ruff

    return prob_safe

def p_win_trick(ctx: UnseenContext, obs: Observation, card: int) -> float: 
    '''total win probability of card'''
    if not beats_current_trick(obs, card):
        return 0.0
    return p_survives_suit(ctx, obs, card) * p_not_trumped(ctx, obs, card)

def future_danger(ctx: UnseenContext, obs: Observation, card: int) -> float:
    '''probability that a card will win a trick in the future if held onto (highest card of suit)'''
    next_h = len(obs.my_hand) - 1
    if next_h <= 0:
        return 0.0

    suit = card // 13
    higher = sum(1 for c in ctx.unseen_by_suit[suit] if c > card)
    if higher == 0:
        return 1.0

    # Evaluate against ALL opponents (not just those left in the current trick)
    r_elig = 0
    void_cards = 0
    for p in range(len(obs.bids)):
        if p == obs.player_id:
            continue
        if is_void(obs.known_voids[p], suit):
            void_cards += next_h                # no. of cards void in suit
        else:
            r_elig += next_h                    # no. of potential valid draws of suit from opponents who are not void in suit  

    if r_elig == 0:
        return 1.0

    u_elig = ctx.unseen_total - void_cards
    denom = _comb(u_elig, r_elig)
    if denom == 0:
        return 1.0
    return _comb(u_elig - higher, r_elig) / denom



