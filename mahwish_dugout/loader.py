"""functions that read players and teams from csv file"""

import csv
import json
from mahwish_dugout.models import Player, FantacyTeam, find_player

def load_players(path):
     """Return a dict of player id -> Player for every row in the CSV file at path."""
     players = {}
     with open(path, newline="", encoding="utf-8") as f:
        #DictReader turns each row into a dict keyed by the header names
        for row in csv.DictReader(f):
          player = Player.from_row(row)
          players[player.player_id] = player
     return players 


def team_from_row(row, players):
    """Return a FantasyTeam built from one row (a dict) of a teams CSV file.
 
    The CSV stores player ids such as "P012;P089", so we use the players
    dict to turn each id back into a real Player object.
    """
 
    team = FantacyTeam(row["team_name"], row["owner"])
 
    for player_id in row["players"].split(";"):
        team.add_player(find_player(players,player_id.strip()))
    
    team.set_captain(
        find_player(players,row["captain"].strip()),
         find_player(players,row["vice_captain"].strip()),)
 
    return team
 
 
def load_team(path, players):
    """Return the first team in a teams CSV file, or None if the file has no teams."""

    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
           return team_from_row(row, players)#REturn on the first row only 
    return None
 


# def team_from_row(row,players):
#     team = FantasyTeam(row["team_name"], row["owner_name"])



def load_teams(path, players):
    """return a list of every team is a teams CSV file. """
    teams =[]
    with open(path, newline = "", encoding = "utf-8") as f:
        for row in csv.DictReader(f):
            teams.append (team_from_row (row, players))
    return teams

def read_team_rows(path):
    """Return the raw rows of a teams csv file, without building any team. """

    with open(path, newline="", encoding="utf-8")as f:
        return list(csv.DictReader(f))

# ... at the bottom of the file ...
 
 
def read_team_entries(path):
    """Return the raw entries of a teams JSON file, without building any teams."""
 
    with open(path, encoding="utf-8") as f:
        return json.load(f)
 
 
def save_teams_json(path, teams):
    """Write a list of FantacyTeams to a JSON file."""
 
    data = [team.to_dict() for team in teams]
 
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
 
 
def load_teams_json(path, players):
    """Return a list of FantacyTeams read from a JSON file."""
 
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
 
    return [FantacyTeam.from_dict(entry, players) for entry in data]