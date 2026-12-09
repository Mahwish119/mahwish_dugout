"""uvicorn dugout.api :app --reload  then open http://127.0.0.1:8000/docs in a browser"""
from pydantic import BaseModel, Field
import csv
#from mahwish_dugout import season
from mahwish_dugout.errors import InvalidTeamError, PlayerNotFoundError
from fastapi import FastAPI, HTTPException 
from mahwish_dugout.loader import load_players, load_teams_json, save_teams_json
from mahwish_dugout.points import team_season_points, team_match_points
from mahwish_dugout.matches import load_match
from mahwish_dugout.models import FantacyTeam
from mahwish_dugout.tally import player_roles
from types import SimpleNamespace

from mahwish_dugout.rules import check_no_duplicates
PLAYERS_CSV = "data\\players.csv"
TEAMS_JSON= "data\\good_teams.json"
SAMPLE_TEAMS_CSV = "data\\sample_teams.csv"

app = FastAPI(
    title ="Dugout API",
    version = "2.0",
    description = "Browse the PSL player pool",
)

#Loaded once when the server starts, not on every request 
players = load_players(PLAYERS_CSV)
#registered teams: team_id -> FantacyTeam 
teams ={}

try:
    for team in load_teams_json(TEAMS_JSON, players):
        teams[len(teams)+1] = team

except FileNotFoundError:
    #No teams registered yet. The first post/ teams creates the file 
    pass

def next_team_id():
    """Team ids start at 1 and count up. The first post/ teams creates the file """
    return len(teams) + 1

def team_details(team_id, team):
    """return one registered team as a dict of plain values"""

    used = team.total_credits()

    return{
        "team_id": team_id,
        "team_name": team.team_name,
        "owner": team.owner,
        "players": [player.to_dict() for player in team.players],
        "captain": team.captain.name,
        "vice_captain": team.vice_captain.name,
        "credits_used": used,
        "credits_left": round(100-used, 1),
        "count_by _role": team.count_by_role(),
    }

class TeamIn(BaseModel):
    """The shape of the JSON body POST /teams expects."""
 
    team_name: str = Field(min_length=1, max_length=40)
    owner: str = Field(min_length=1, max_length=40)
    player_ids: list[str]
    captain: str
    vice_captain: str


@app.get("/health")
def health():
    """say that the server is up. The first thing to check when nothing works."""
    return {"status": "ok", "players": len(players), "teams": len(teams)}

@app.get("/players")
def list_players(role: str | None = None,
    franchise: str | None = None):
    """Return the pool, filtered by role and franchise."""
 
    found = []
 
    for player in players.values():
        if role and player.role != role.upper():
            continue
        if franchise and player.franchise.lower() != franchise.lower():
            continue
        found.append(player.to_dict())
 
    return {"count": len(found), "players": found}

@app.get("/players/{player_id}")
def get_player(player_id: str):
    """Return one player by id, or 404."""
 
    if player_id not in players:
        raise HTTPException(
            status_code=404,
            detail=f"No player with id {player_id}")
 
    return players[player_id].to_dict()

app.post("/teams", status_code=201)
def register_team(team_in: TeamIn):
    """Register a fantasy team.
    
    201 and the new tem id if the tream is leagal 
    404 if one of the player ids doesnot exist
    400 if the team exists but breaks the league rule 
    """
 
    try:
        # model_dump() turns the model back into a plain dict
        team = FantacyTeam.from_dict(team_in.model_dump(), players)
    except PlayerNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))
 
    try:
        team.validate()
    except InvalidTeamError as error:
        raise HTTPException(
            status_code=400,
            detail={"message": str(error),
            "problems": error.problems},
        )
    team_id = next_team_id()
    teams[team_id] = team
    save_teams_json(TEAMS_JSON, list(teams.values()))

    return team_details(team_id, team)


@app.get("/teams/{team_id}")
def get_team(team_id: int):
    """return one registered team by ig , or 404 if it was never registered """

    if team_id not in teams:
        raise HTTPException(status_code=404, detail=f"no team registered with id {team_id}")
    return team_details(team_id, teams[team_id])

@app.get("/teams")
def list_teams():
    """return every registered team, newest last."""

    return {
        "count": len(teams),
        "teams": [
            {
                "team_id": team_id,
                "team_name": team.team_name,
                "owner": team.owner,
                "credits_used": team.total_credits(), 
            }
            for team_id, team in sorted(teams.items())
        ],
    }

@app.get("/teams/{team_id}/points")
def get_team_points(team_id: int):
    """return the points scored by one registered team in each of the 12 matches"""
 
    if team_id not in teams:
        raise HTTPException(status_code=404, detail=f"no team registered with id {team_id}")
 
    team = teams[team_id]
    roles = player_roles(players)
    season = [load_match(f"data\\matches\\match_{number:02d}.json") for number in range(1, 13)]
    scored = team_season_points(team, season, roles)
    latest = team_season_points(team, season[-1:], roles)["players"] if season else[]
 
    return {
        "team_id": team_id,
        "team_name": team.team_name,
        "owner": team.owner,
        "matches_played": len(season),
        "total_points": scored["total"],
        "per_match": scored["per_match"],
        "players": latest,
    }
class TeamCheckRequest(BaseModel):
    team_name: str = "My Team"
    player_ids: list[str]


@app.get("/teams/check-duplicates")
def check_csv_duplicates():
    results = []
    with open(SAMPLE_TEAMS_CSV, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Split the semicolon-separated player IDs (e.g., "P059;P093;P115")
            raw_players = row.get("players") or ""
            player_ids = [pid.strip() for pid in raw_players.split(";") if pid.strip()]

            team = SimpleNamespace(
                name=row.get("team_name", "Unknown Team"),
                players=[SimpleNamespace(player_id=pid) for pid in player_ids]
            )

            errors = check_no_duplicates(team)
            results.append({
                "team_name": team.name,
                "is_valid": len(errors) == 0,
                "errors": errors,
            })

    return results

@app.post("/teams/check-duplicates")
def check_team_duplicates(payload: TeamCheckRequest):
    # Build a team structure compatible with check_no_duplicates(team)
    team = SimpleNamespace(
        name=payload.team_name,
        players=[SimpleNamespace(player_id=pid) for pid in payload.player_ids],
    )

    errors = check_no_duplicates(team)

    return {
        "team_name": payload.team_name,
        "is_valid": len(errors) == 0,
        "errors": errors,
    }
