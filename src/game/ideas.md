
All cards in deck 0-51
suit: card // 13
rank: card % 13 -- 0 = 2, 1 = 3, ..., 12 = ace

Hands are lists of integers
13-1-13plays

scoring: TBD

state.py: Defines the two data containers (GameState for full ground truth, Observation for the agent-safe view), phase constants (BIDDING, PLAYING, ROUND_OVER), and tiny card/bitmask utilities (card_suit(card), card_rank(card), is_void(void_mask, suit), plus debug formatters card_str(card) and hand_str(hand)).

rules.py: Pure functions that read or mutate a GameState. It knows the rules of Plump, but nothing about matches, shuffling, or agents.

engine.py: Holds the PlumpEngine class, which stores match configuration (num_players, hand_schedule, bidding_mode, use_trump, scoring_fn), deals cards, and loops over agents by calling into rules.py.

