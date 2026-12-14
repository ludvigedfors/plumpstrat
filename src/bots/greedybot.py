
from plumpstrat.src.game.state import BIDDING, SUITS, Observation, card_str, hand_str
from plumpstrat.src.game.probs import build_unseen_context, future_danger, p_win_trick


def greedy_agent(obs: Observation, legal: list[int]) -> int:
    '''Greedy agent that picks the card with the highest probability of winning the trick.'''   
    ctx = build_unseen_context(obs)

    if obs.phase == BIDDING:
        # expected_tricks = sum(
        #     p_win_trick(ctx, obs, card) for card in obs.my_hand
        # )
        expected_tricks = sum(1 for card in obs.my_hand if card % 13 > 10)  # count Q, K, A as expected tricks

        return min(legal, key=lambda bid: abs(bid - expected_tricks))

    if obs.tricks_won[obs.player_id] < obs.bids[obs.player_id]:
        best_card = max(legal, key=lambda card: 
                                (p_win_trick(ctx, obs, card),-future_danger(ctx, obs, card),),
                )
        return best_card
    elif obs.tricks_won[obs.player_id] >= obs.bids[obs.player_id]:
        # already met bid, play lowest card to avoid winning more tricks
        worst_card = min(legal, key=lambda card:
                                (p_win_trick(ctx, obs, card),future_danger(ctx, obs, card),),
                )
        return worst_card
    
    