"""Read one real match file and print what happened in it."""
 
import json
import sys
from mahwish_dugout.matches import (
    batter_card,
    innings_runs,
    load_match,
    match_summary,
    top_scorers,
)
title = ["runs","balls", "fours", "sixes" ]
index=0
print("leadig scores")

for number in range(1,5):
    match = load_match(f"data\\matches\\match_{number:02d}.json")
    print(number, title[index], batter_card(match, "Fakhar Zaman"))
    index=index+1


print()