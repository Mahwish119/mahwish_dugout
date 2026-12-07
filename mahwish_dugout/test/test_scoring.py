# from dugout.points import highest_bonus
# import highest_bonus
# import RUNS_BONUS
from dugout.points import highest_bonus, RUNS_BONUS

def test_fifty_earns_sixteeen():
    """A player who scores 50 runs earns 16 points."""
    runs = [0]*5 + [10]*5
    legal = [1]*10
    card = {"runs_off_bat": runs, "legal_ball": legal}
    assert highest_bonus(50, RUNS_BONUS) == 16