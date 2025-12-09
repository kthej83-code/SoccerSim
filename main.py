import random
import time
import json
import os
import glob
from typing import Dict, Any, List, Tuple
from collections import defaultdict

# ====================================================================
# 1. FILE UTILITY & PERSISTENCE
# ====================================================================

def load_team_data(filepath: str) -> Dict[str, Any] | None:
    """Attempts to load team data from a specific JSON file."""
    try:
        # Added encoding='utf-8' to correctly handle special characters (e.g., from Yugoslavia)
        with open(filepath, 'r', encoding='utf-8') as f: 
            data = json.load(f)
            return data
    except json.JSONDecodeError:
        print(f"❌ Error decoding JSON from {filepath}. Check file syntax.")
        return None
    except FileNotFoundError:
        return None
    except Exception as e:
        print(f"❌ An unexpected error occurred while reading {filepath}: {e}")
        return None

def load_all_teams_from_directory(directory: str) -> Dict[str, Dict[str, Any]]:
    """
    Scans the specified (pre-selected) directory for all team.*.json files, 
    loads them, and uses the 'name' field within the JSON as the dictionary key.
    """
    
    file_list = glob.glob(os.path.join(directory, 'team.*.json'))
    
    all_teams_data = {}
    
    print(f"🔎 Found {len(file_list)} potential team files in the selected league. Loading data...")
    
    for filepath in file_list:
        data = load_team_data(filepath)
        if data and "name" in data:
            # Using .upper() for consistent dictionary keys
            team_name = data["name"].upper() 
            all_teams_data[team_name] = data
            print(f"✅ Loaded: {team_name}")
        else:
            print(f"⚠️ Skipped file {filepath}: Missing or invalid 'name' field or file content error.")

    if len(all_teams_data) < 2:
        print("FATAL ERROR: Need at least two valid teams to start a match. Please check JSON files.")
    
    return all_teams_data

def scan_data_directory(base_dir="data") -> Dict[str, List[str]]:
    """
    Scans for available seasons and countries within the base data directory.
    Returns: {'1984-85': ['ENGLAND', 'ARGENTINA', ...], ...}
    """
    available_leagues = {}
    
    if not os.path.exists(base_dir):
        print(f"FATAL ERROR: Base data directory not found at '{base_dir}'.")
        return {}

    teams_path = os.path.join(base_dir, 'teams')
    
    if not os.path.exists(teams_path):
        print(f"FATAL ERROR: Could not find 'teams' subfolder at '{teams_path}'. Please ensure your teams are in a folder structure like 'data/teams/1984-85/CLUB_TEAMS/EUROPE/ENGLAND'.")
        return {}
        
    # 1. Scan Seasons (e.g., '1984-85') - starts from data/teams
    for season_dir in os.listdir(teams_path):
        # We assume CLUB_TEAMS subfolder exists inside the season folder
        season_path = os.path.join(teams_path, season_dir, 'CLUB_TEAMS')
        if os.path.isdir(season_path):
            available_leagues[season_dir] = []
            
            # 2. Scan Regions (e.g., 'EUROPE', 'SOUTHAMERICA')
            for region_dir in os.listdir(season_path):
                region_path = os.path.join(season_path, region_dir)
                if os.path.isdir(region_path):
                    
                    # 3. Scan Countries (e.g., 'ENGLAND', 'ARGENTINA')
                    for country_dir in os.listdir(region_path):
                        country_path = os.path.join(region_path, country_dir)
                        # Check if it's a directory and contains at least one JSON file
                        if os.path.isdir(country_path) and any(f.endswith('.json') for f in os.listdir(country_path)):
                             available_leagues[season_dir].append(country_dir)

    return available_leagues

def get_user_league_selection(available_leagues: Dict[str, List[str]]) -> tuple[str, str] | tuple[None, None]:
    """Prompts the user to select a season and a country."""
    
    if not available_leagues:
        print("No leagues found in the data directory.")
        return None, None
        
    print("\n--- League Selection ---")
    
    # 1. Select Season
    seasons = sorted(available_leagues.keys())
    print("\nAvailable Seasons:")
    for i, season in enumerate(seasons):
        # Only show seasons that have at least one league
        if available_leagues[season]:
            print(f"[{i+1}] {season}")
        
    while True:
        try:
            # Allow user to quit from this menu
            choice = input(f"Select Season (1-{len(seasons)}) or type 'q' to exit: ")
            if choice.lower() == 'q':
                return None, None
                
            season_index = int(choice) - 1
            if 0 <= season_index < len(seasons) and available_leagues[seasons[season_index]]:
                selected_season = seasons[season_index]
                break
            else:
                print("Invalid choice or no leagues available for that season. Please try again.")
        except ValueError:
            print("Invalid input. Please enter a number or 'q'.")

    # 2. Select Country
    countries = sorted(available_leagues[selected_season])
    print(f"\nAvailable Leagues for {selected_season}:")
    for i, country in enumerate(countries):
        print(f"[{i+1}] {country}")
        
    while True:
        try:
            # Allow user to quit from this menu
            choice = input(f"Select Country/League (1-{len(countries)}) or type 'q' to go back: ")
            if choice.lower() == 'q':
                return None, None
                
            country_index = int(choice) - 1
            if 0 <= country_index < len(countries):
                selected_country = countries[country_index]
                break
            else:
                print("Invalid choice. Please select a number from the list.")
        except ValueError:
            print("Invalid input. Please enter a number or 'q'.")

    return selected_season, selected_country


def generate_schedule(teams: List[str]) -> List[List[tuple[str, str]]]:
    """
    Generates a double round-robin schedule (Home and Away) for a list of teams 
    using the Circle Method.
    
    Returns: A list of rounds, where each round is a list of (HomeTeam, AwayTeam) fixtures.
    """
    N = len(teams)
    
    if N < 2:
        return []

    team_list = teams[:] 

    # 1. Handle Odd Number of Teams (N)
    if N % 2 != 0:
        team_list.append("BYE")
        N += 1
    
    fixed_team = team_list[0]
    rotating_teams = team_list[1:]
    
    schedule = []
    
    num_rounds = N - 1

    for round_num in range(num_rounds):
        # 1a. Pairings for this round
        pairings = []
        
        # Pair the fixed team with the rotating team at the current round index
        opponent_index = round_num % (N - 1)
        pairings.append((fixed_team, rotating_teams[opponent_index]))

        # 1b. Pair the rest of the teams
        for i in range(1, N // 2):
            team1_index = (round_num + i) % (N - 1)
            team2_index = (round_num - i) % (N - 1)
            
            if team2_index < 0:
                team2_index += (N - 1)

            pairings.append((rotating_teams[team1_index], rotating_teams[team2_index]))
            
        # 2. Assign Home/Away and Handle BYE for the first half
        round_1_fixtures = []
        
        for team_a, team_b in pairings:
            # Skip the BYE fixture
            if team_a == "BYE" or team_b == "BYE":
                continue 

            # Determine who is Home and who is Away for this round
            # Basic alternation logic:
            # If fixed_team is home: (fixed_team, opponent) -> Home
            # If fixed_team is away: (fixed_team, opponent) -> Away
            
            home_team, away_team = team_a, team_b
            
            # Simple alternating logic to assign home status
            if team_a == fixed_team:
                if round_num % 2 == 1:
                    home_team, away_team = team_b, team_a # Reverse if odd round
                else:
                    home_team, away_team = team_a, team_b
            else:
                 # Standard pairing - alternate home/away status based on index
                if (round_num % 2 == 1 and pairings.index((team_a, team_b)) % 2 == 0) or \
                   (round_num % 2 == 0 and pairings.index((team_a, team_b)) % 2 == 1):
                    home_team, away_team = team_b, team_a
                else:
                    home_team, away_team = team_a, team_b

            round_1_fixtures.append((home_team, away_team))
            
        schedule.append(round_1_fixtures)

    # 3. Combine for Double Round-Robin
    # The second half of the season is just the reverse of the first half's fixtures
    full_schedule = schedule + [
        [(away, home) for home, away in r] for r in schedule
    ]

    return full_schedule


def get_match_action_choice(home_team_name: str, away_team_name: str) -> bool:
    """
    Prompts the user on whether to run a specific match with commentary.
    Returns: True for full commentary (slow), False for instant result (fast).
    """
    print("\n--------------------------------------------------")
    print(f"Match: {home_team_name} vs {away_team_name}")
    print("--------------------------------------------------")
    print("[1] Watch with full commentary (Slow)")
    print("[2] Instant result (Fast)")
    
    while True:
        choice = input("Select action (1 or 2): ").strip()
        if choice == '1':
            return True
        elif choice == '2':
            return False
        else:
            print("Invalid choice. Please enter '1' or '2'.")

def get_save_filepath(league_name: str, season: str) -> str:
    """Generates the standardized save file path for a league."""
    save_dir = os.path.join("data", "saves")
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
    filename = f"{league_name.upper()}_{season}_save.json"
    return os.path.join(save_dir, filename)

def save_league_progress(league_data: Dict[str, Any], league_name: str, season: str):
    """Writes the current league state to a JSON file."""
    filepath = get_save_filepath(league_name, season)
    try:
        # Convert Team objects back into a savable JSON structure, including player persistence
        team_data_for_save = {}
        for team_name, team_obj in league_data['teams'].items():
            team_dict = {
                "name": team_obj.name,
                "stadium": team_obj.stadium,
                "tactics": team_obj.tactics,
                # Note: Formation/Strength were previously determined in __init__
                # For persistence, we only need the player data
                "players": []
            }
            # Iterate through all players (starters + substitutes)
            for player in team_obj.all_players:
                # Use the Player.to_dict method for clean persistence if available, 
                # otherwise manually construct it.
                player_dict = player.to_dict() # Assuming Player class has a .to_dict() method now
                team_dict["players"].append(player_dict)
                
            team_data_for_save[team_name] = team_dict

        # Create the final save structure
        final_save_data = {
            'selected_league': league_data['selected_league'],
            'selected_season': league_data['selected_season'],
            'total_rounds': league_data['total_rounds'],
            'last_completed_round': league_data['last_completed_round'],
            'standings': league_data['standings'],
            'schedule_remaining': league_data['schedule_remaining'],
            'ALL_TEAM_DATA_PERSISTENCE': team_data_for_save # Save the updated team data
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(final_save_data, f, indent=4)
            
        print(f"\n✅ **PROGRESS SAVED:** League state saved to {filepath}.")
        
    except Exception as e:
        print(f"\n❌ ERROR: Could not save league progress to file. Error: {e}")

def load_league_progress(league_name: str, season: str) -> Dict[str, Any] | None:
    """Attempts to load saved league state from a JSON file."""
    filepath = get_save_filepath(league_name, season)
    if not os.path.exists(filepath):
        return None
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"\n❌ ERROR: Could not load league progress from file. Error: {e}")
        return None

# ====================================================================
# 2. CORE CLASSES: PLAYER, TEAM, LEAGUETABLE
# ====================================================================

def parse_formation(formation_str: str) -> Dict[str, int]:
    """
    Parses a formation string (e.g., '442') into role requirements for 
    DEFENDER, MIDFIELDER, and ATTACKER. Assumes 1 GOALKEEPER.
    """
    if not formation_str or len(formation_str) != 3:
        print(f"Warning: Invalid formation '{formation_str}'. Defaulting to 442.")
        formation_str = '442' 
    
    try:
        def_count = int(formation_str[0])
        mid_count = int(formation_str[1])
        att_count = int(formation_str[2])
    except ValueError:
        print(f"Warning: Invalid formation numbers in '{formation_str}'. Defaulting to 442.")
        def_count, mid_count, att_count = 4, 4, 2
        
    if def_count + mid_count + att_count != 10:
        print(f"Warning: Formation {formation_str} sums to {def_count+mid_count+att_count} (not 10 outfield players). Defaulting to 442.")
        return {'DEFENDER': 4, 'MIDFIELDER': 4, 'ATTACKER': 2}

    return {
        'DEFENDER': def_count,
        'MIDFIELDER': mid_count,
        'ATTACKER': att_count
    }

class Player:
    def __init__(self, data: Dict[str, Any]):
        self.name = data.get("name")
        self.age = data.get("age", 25)
        self.country = data.get("country", "ENG")
        self.role = data.get("role")
        
        DEFAULT_SKILL_VALUE = 5
        OUTFIELD_SKILLS = ['passing', 'shooting', 'tackling', 'control', 'speed', 'finishing', 'dribbling', 'creativity', 'heading']
        GOALKEEPER_SKILLS = ['handling', 'reflexes']
        
        expected_skills = GOALKEEPER_SKILLS if self.role == 'GOALKEEPER' else OUTFIELD_SKILLS

        self.skills = {}
        for skill in expected_skills:
            skill_value = data.get('skills', {}).get(skill, data.get(skill, DEFAULT_SKILL_VALUE))
            self.skills[skill] = skill_value
            
        # --- PERSISTENCE AMENDMENT: Persistent Player Attributes ---
        self.injury_duration = data.get("injury_duration", 0) # Rounds missed due to injury
        self.suspension_rounds = data.get("suspension_rounds", 0) # Rounds missed due to red card/accumulation
        
        self.goals = data.get("goals", 0)
        self.fouls_total = data.get("fouls", 0) 
        self.yellow_cards_total = data.get("yellow_cards", 0)
        self.red_cards_total = data.get("red_cards", 0)
        
        # Match-Only Stats
        self.fatigue = 0.0
        self.card_status = 0 # 0=None, 1=Yellow, 2=Red (Only active during match)
        self.is_injured_match = False # Only active during match
        self.is_subbed = False
        
        self.sub_priority = self._calculate_sub_priority()
        
    def reset_match_stats(self):
        """Resets stats that only apply for the current match."""
        self.fatigue = 0.0
        self.card_status = 0
        self.is_injured_match = False
        self.is_subbed = False

    @property
    def is_available(self) -> bool:
        """Checks if the player is available for selection (not injured or suspended)."""
        return self.injury_duration <= 0 and self.suspension_rounds <= 0

    @property
    def value(self):
        """Calculates a role-specific value for ranking the player."""
        if self.role == 'GOALKEEPER':
            return (self.skills.get('handling', 5) * 5) + (self.skills.get('reflexes', 5) * 5)
        elif self.role == 'DEFENDER':
            return (self.skills.get('tackling', 5) * 4) + (self.skills.get('heading', 5) * 3) + (self.skills.get('control', 5) * 1.5) + (self.skills.get('speed', 5) * 1.5) + sum(self.skills.values()) * 0.1
        elif self.role == 'MIDFIELDER':
            return (self.skills.get('passing', 5) * 3) + (self.skills.get('control', 5) * 3) + (self.skills.get('creativity', 5) * 2) + (self.skills.get('tackling', 5) * 1.5) + (self.skills.get('speed', 5) * 0.5) + sum(self.skills.values()) * 0.1
        elif self.role == 'ATTACKER':
            return (self.skills.get('finishing', 5) * 4) + (self.skills.get('shooting', 5) * 3) + (self.skills.get('dribbling', 5) * 2) + (self.skills.get('speed', 5) * 1.5) + sum(self.skills.values()) * 0.1
        else:
            return sum(self.skills.values())

    def get_skill(self, skill_name: str) -> int:
        base_skill = self.skills.get(skill_name, 5) 
        # Apply fatigue penalty to skill
        penalty = 1.0 - (self.fatigue * 0.5)
        return max(1, int(base_skill * penalty))

    def _calculate_sub_priority(self):
        if self.role == 'GOALKEEPER': return 0
        priority_map = {'DEFENDER': 0.5, 'ATTACKER': 0.9, 'MIDFIELDER': 0.7} 
        return priority_map.get(self.role, 0.5)

    def to_dict(self):
        """Prepares player data for JSON serialization (saving persistence)."""
        return {
            'name': self.name,
            'age': self.age,
            'country': self.country,
            'role': self.role,
            'skills': self.skills,
            'sub_priority': self.sub_priority,
            
            # Persistence data
            'injury_duration': self.injury_duration,
            'suspension_rounds': self.suspension_rounds,
            'yellow_cards': self.yellow_cards_total,
            'red_cards': self.red_cards_total,
            'goals': self.goals,
            'fouls': self.fouls_total,
        }

    def __repr__(self):
        status = ""
        if not self.is_available:
            if self.injury_duration > 0: status = f" (Injured: {self.injury_duration} Rds)"
            elif self.suspension_rounds > 0: status = f" (Suspended: {self.suspension_rounds} Rds)"
            
        return f"{self.name} ({self.role}){status}"

class Team:
    def __init__(self, data: Dict[str, Any]):
        self.name = data["name"]
        self.stadium = data["stadium"]
        self.tactics = data["tactics"]
        self.formation = data.get("formation", data["tactics"]) # Use tactics as formation str
        
        # Deep copy is used here to ensure that a team object created 
        players_data_copy = json.loads(json.dumps(data["players"]))
        self.all_players: List[Player] = [Player(p) for p in players_data_copy]
        
        self.starters: List[Player] = []
        self.substitutes: List[Player] = []
        self.pitch_players: List[Player] = []
        
        # Match/Season State (Initialised based on persistence/new season)
        self.subs_made = 0
        self.score = 0
        self.possession_steps = 0 
        self.attempts = 0
        self.shots_on_target = 0
        self.corners = 0
        self.fouls = 0
        self.yellow_cards = 0 # Match yellow cards
        self.red_cards = 0 # Match red cards

        self._select_squad()
        # Recalculate strength based on the selected starting 11
        self.strength = sum(p.value for p in self.starters) 

    def _select_squad(self):
        """Selects the starting XI and substitutes based on role and availability."""
        
        available_players = [p for p in self.all_players if p.is_available]
        
        if len(available_players) < 11:
            raise ValueError(f"Team {self.name} only has {len(available_players)} available players. Need 11 to field a team.")
            
        # 1. Parse the formation to get position counts
        position_counts = parse_formation(self.formation)
        
        # 2. Sort all available players by role and by value (best first)
        gk_list = sorted([p for p in available_players if p.role == 'GOALKEEPER'], key=lambda p: p.value, reverse=True)
        def_list = sorted([p for p in available_players if p.role == 'DEFENDER'], key=lambda p: p.value, reverse=True)
        mid_list = sorted([p for p in available_players if p.role == 'MIDFIELDER'], key=lambda p: p.value, reverse=True)
        att_list = sorted([p for p in available_players if p.role == 'ATTACKER'], key=lambda p: p.value, reverse=True)

        # 3. Select the starting 11 based on the formation requirements (ORDERED)
        starters = []
        
        # Goalkeeper (always 1)
        if gk_list:
            starters.append(gk_list.pop(0))
        else:
             raise ValueError(f"Team {self.name} is missing an available GOALKEEPER!")
             
        starters.extend(def_list[:position_counts['DEFENDER']])
        starters.extend(mid_list[:position_counts['MIDFIELDER']])
        starters.extend(att_list[:position_counts['ATTACKER']])

        if len(starters) != 11:
             raise ValueError(f"Could not select 11 players for the {self.formation} formation for {self.name}. Check player roles and availability.")

        self.starters = starters
        self.pitch_players = self.starters.copy()
        
        # 4. Determine substitutes (up to max available)
        starter_names = {p.name for p in self.starters}
        remaining_available = [p for p in available_players if p.name not in starter_names]
        self.substitutes = sorted(remaining_available, key=lambda p: p.value, reverse=True)
        
        # Reset match-only stats for all selected players
        for p in self.starters + self.substitutes:
            p.reset_match_stats()


    def get_player_by_role(self, roles: List[str]) -> Player | None:
        """
        Randomly selects a player from the pitch based on a list of preferred roles.
        """
        eligible_players = [
            p for p in self.pitch_players 
            if p.role in roles 
            and p.card_status != 2 
            and not p.is_injured_match
        ]
        
        if not eligible_players:
            return None
            
        player_weights = [p.value for p in eligible_players]
        
        return random.choices(eligible_players, weights=player_weights, k=1)[0]
    
    def to_dict(self):
        """Prepares team data for JSON serialization (saving persistence)."""
        return {
            'name': self.name,
            'stadium': self.stadium,
            'tactics': self.tactics,
            'formation': self.formation,
            'strength': self.strength,
            'players': [p.to_dict() for p in self.all_players],
        }

class LeagueTable:
    def __init__(self, team_names: List[str]):
        self.standings = {
            name: {
                'P': 0, 'W': 0, 'D': 0, 'L': 0, 
                'GF': 0, 'GA': 0, 'GD': 0, 'PTS': 0
            } for name in team_names if name != "BYE"
        }
        self.current_round = 0

    def update_table(self, home_team_name, away_team_name, home_score, away_score):
        
        h_stats = self.standings.get(home_team_name, self._default_stats())
        a_stats = self.standings.get(away_team_name, self._default_stats())
        
        if home_team_name == "BYE" or away_team_name == "BYE": return

        h_stats['P'] += 1
        a_stats['P'] += 1
        h_stats['GF'] += home_score
        h_stats['GA'] += away_score
        a_stats['GF'] += away_score
        a_stats['GA'] += home_score

        if home_score > away_score:
            h_stats['W'] += 1
            a_stats['L'] += 1
            h_stats['PTS'] += 3
        elif home_score < away_score:
            h_stats['L'] += 1
            a_stats['W'] += 1
            a_stats['PTS'] += 3
        else:
            h_stats['D'] += 1
            a_stats['D'] += 1
            h_stats['PTS'] += 1
            a_stats['PTS'] += 1

        h_stats['GD'] = h_stats['GF'] - h_stats['GA']
        a_stats['GD'] = a_stats['GF'] - a_stats['GA']

        self.standings[home_team_name] = h_stats
        self.standings[away_team_name] = a_stats

    def _default_stats(self):
        return {'P': 0, 'W': 0, 'D': 0, 'L': 0, 'GF': 0, 'GA': 0, 'GD': 0, 'PTS': 0}

    def display_table(self, num_teams_in_league: int, league_name: str, total_rounds: int):
        sorted_teams = sorted(
            self.standings.items(),
            key=lambda item: (item[1]['PTS'], item[1]['GD'], item[1]['GF'], item[0]),
            reverse=True
        )
        
        display_teams = [ (name, stats) for name, stats in sorted_teams if name != "BYE" ]
        
        print("\n" + "=" * 80)
        print(f"🏆 {league_name.upper()} LEAGUE TABLE - Round {self.current_round} of {total_rounds} 🏆")
        print("=" * 80)
        
        print(f"| {'POS':<3} | {'TEAM':<20} | {'P':>3} | {'W':>3} | {'D':>3} | {'L':>3} | {'GF':>3} | {'GA':>3} | {'GD':>3} | {'PTS':>3} |")
        print("|:---:|:---------------------|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|")

        for i, (name, stats) in enumerate(display_teams):
            pos = i + 1
            print(f"| {pos:^3} | {name:<20} | {stats['P']:>3} | {stats['W']:>3} | {stats['D']:>3} | {stats['L']:>3} | {stats['GF']:>3} | {stats['GA']:>3} | {stats['GD']:>3} | {stats['PTS']:>3} |")
        
        print("=" * 80)

# ====================================================================
# 3. MATCH ENGINE LOGIC (With resolve_event FIX)
# ====================================================================

def resolve_event(poss_player: 'Player', def_player: 'Player', poss_team: 'Team', def_team: 'Team', event_type: str) -> Tuple[str | None, 'Team', bool]:
    """Resolves a specific high-impact event (Goal, Card, Foul, Save, Miss, Injury, Penalty, Corner Kick).
    
    Returns: (message, new_poss_team, ball_reset)
    """
    
    if event_type == "SHOT":
        poss_team.attempts += 1
        gk = next((p for p in def_team.pitch_players if p.role == 'GOALKEEPER' and p.card_status != 2 and not p.is_injured_match), None)
        
        if not gk: 
            poss_team.score += 1
            poss_player.goals += 1
            return f"SHOT! {def_team.name} has no GK! **GOAL!** {poss_player.name} taps it in! {poss_team.name} {poss_team.score}-{def_team.score} {def_team.name}!", def_team, True 

        shooter_skill = poss_player.get_skill('shooting') + poss_player.get_skill('finishing') + poss_player.get_skill('creativity')
        gk_skill = gk.get_skill('handling') + gk.get_skill('reflexes') 
        
        goal_prob = (shooter_skill * 0.05) / (gk_skill * 0.1 + 10) 
        
        if random.random() < goal_prob:
            poss_team.shots_on_target += 1
            poss_player.goals += 1
            poss_player.fatigue = min(1.0, poss_player.fatigue + 0.05)
            poss_team.score += 1
            return f"**GOAL!!!** The net ripples! {poss_player.name} fires it home! {poss_team.name} {poss_team.score}-{def_team.score} {def_team.name}!", def_team, True
        
        elif random.random() < 0.55: 
            poss_team.shots_on_target += 1
            def_team.corners += 1 
            gk.fatigue = min(1.0, gk.fatigue + 0.02)
            return f"SENSATIONAL **SAVE**! {gk.name}'s fingertip intervention denies {poss_player.name}! It's a **Corner Kick** to {poss_team.name}.", poss_team, False
        
        else:
            if random.random() < 0.4: 
                # Find a defender who might have blocked it if def_player isn't one
                defender = next((p for p in def_team.pitch_players if p.role == 'DEFENDER' and p.card_status != 2 and not p.is_injured_match), def_player)
                return f"**BLOCKED!** Superb defensive block by {defender.name} to smother the effort from {poss_player.name}.", def_team, True
            else:
                return f"**MISS!** A brilliant chance for {poss_player.name}, but the shot is scuffed and drifts wide of the post.", def_team, True
            
    if event_type == "FOUL":
        def_team.fouls += 1
        def_player.fouls_total += 1 # Track total fouls committed
        
        tackle_skill = def_player.get_skill('tackling')
        foul_prob = (10 - tackle_skill) * 0.08 + (def_player.fatigue * 0.25) 
        
        if random.random() < foul_prob:
            def_player.fatigue = min(1.0, def_player.fatigue + 0.01)
            
            # --- Card/Suspension Logic ---
            if def_player.card_status == 1:
                def_player.card_status = 2
                def_player.red_cards_total += 1
                def_player.suspension_rounds = 1 # Red Card = 1 match suspension
                def_team.red_cards += 1
                return f"**RED CARD!!!** {def_player.name} is off for a second bookable offense! {def_team.name} are down to {len([p for p in def_team.pitch_players if p.card_status != 2 and not p.is_injured_match])} men!", def_team, True
            
            if random.random() < 0.05: 
                def_player.card_status = 2
                def_player.red_cards_total += 1
                def_player.suspension_rounds = 1 # Straight Red = 1 match suspension
                def_team.red_cards += 1
                return f"**RED CARD!!!** Vicious tackle by {def_player.name}! He's straight off! {def_team.name} are down to {len([p for p in def_team.pitch_players if p.card_status != 2 and not p.is_injured_match])} men!", def_team, True

            # --- Injury Logic ---
            if random.random() < 0.10:
                poss_player.is_injured_match = True
                poss_player.injury_duration = random.randint(2, 8) # Injury lasts 2-8 rounds
                return f"**INJURY!** {poss_player.name} is down and needs treatment after a challenge from {def_player.name}. Looks serious! Expected out for {poss_player.injury_duration} rounds.", poss_team, True
            
            # --- Penalty/Card Logic ---
            if random.random() < 0.35 and def_player.role in ['DEFENDER', 'GOALKEEPER']:
                # Penalty Kick: Assume goal is scored for simplicity
                poss_player.goals += 1
                poss_team.score += 1
                return f"**PENALTY!** {def_player.name} brings down {poss_player.name} in the box! The kick is taken and scores! {poss_team.name} {poss_team.score}-{def_team.score} {def_team.name}!", def_team, True
            
            if random.random() < 0.35: 
                def_player.card_status = 1
                def_player.yellow_cards_total += 1 # Track total yellow cards
                def_team.yellow_cards += 1
                return f"**YELLOW CARD!** {def_player.name} is booked for a late, cynical challenge. Free Kick to {poss_team.name}.", poss_team, False
            
            else:
                return f"Foul committed by {def_player.name}. Free Kick for {poss_team.name}.", poss_team, False

    # 🛑 THE FIX: Essential default return to prevent TypeError if event_type is unhandled.
    return None, poss_team, False


def resolve_possession_step(poss_player: 'Player', def_player: 'Player', poss_team: 'Team', def_team: 'Team', is_home_possessor: bool) -> Tuple[bool, str | None, 'Team', bool]:
    
    poss_power = poss_player.get_skill('control') + poss_player.get_skill('passing') + poss_player.get_skill('dribbling') + poss_player.get_skill('creativity')
    def_power = def_player.get_skill('tackling') + def_player.get_skill('speed')
    
    strength_diff = poss_team.strength - def_team.strength
    
    # Base modifier for strength difference (1.0 = equal)
    modifier = 1.0 + (strength_diff / (poss_team.strength + def_team.strength + 1)) * 1.5 
    
    # --- ADDED HOME FIELD ADVANTAGE MODIFIER ---
    if is_home_possessor:
        modifier += 0.1 
    
    poss_prob = (poss_power * modifier) / (poss_power * modifier + def_power + 10)
    
    major_event_roll = random.random() 
    
    poss_player.fatigue = min(1.0, poss_player.fatigue + 0.005)
    def_player.fatigue = min(1.0, def_player.fatigue + 0.005)

    if major_event_roll < 0.08: 
        event = random.choice(["SHOT"] * 7 + ["FOUL"] * 3)
        message, new_poss_team, ball_reset = resolve_event(poss_player, def_player, poss_team, def_team, event)
        return False, message, new_poss_team, ball_reset
    
    if random.random() < poss_prob:
        return True, None, poss_team, False
    else:
        return False, None, def_team, False


class CommentaryMatch:
    def __init__(self, home_team_data: Dict[str, Any], away_team_data: Dict[str, Any], max_time=90, print_commentary=True):
        # Team creation will automatically select the best available 11 and reset match-time stats
        self.home_team = Team(home_team_data) 
        self.away_team = Team(away_team_data)
        self.print_commentary = print_commentary
        
        self.current_time = 0
        self.max_time = max_time
        self.injury_time = 0
        
        self.current_possessor = random.choice([self.home_team, self.away_team])
        self.ball_position = 50
        self.is_paused = False 
        self.total_possession_steps = 0 

    def _determine_defender(self):
        return self.away_team if self.current_possessor == self.home_team else self.home_team

    def _determine_involved_roles(self):
        """Determines the effective roles involved based on ball position."""
        effective_pos = self.ball_position if self.current_possessor == self.home_team else 100 - self.ball_position

        if effective_pos < 30: # In defense/midfield
            poss_roles, def_roles = ['DEFENDER', 'MIDFIELDER'], ['ATTACKER', 'MIDFIELDER']
        elif effective_pos < 70: # Midfield battle
            poss_roles, def_roles = ['MIDFIELDER'], ['MIDFIELDER']
        else: # In attack
            poss_roles, def_roles = ['ATTACKER', 'MIDFIELDER'], ['DEFENDER', 'MIDFIELDER']

        return poss_roles, def_roles

    def _do_substitution(self, team: 'Team'):
        
        if team.subs_made >= 3 or not team.substitutes:
            return None
        
        injured_outfield_player = next((p for p in team.pitch_players if p.is_injured_match and p.role != 'GOALKEEPER'), None)
        injured_gk = next((p for p in team.pitch_players if p.is_injured_match and p.role == 'GOALKEEPER'), None)
        
        sub_out = None
        
        # 1. Handle GK Injury (must sub in a GK)
        if injured_gk:
            sub_in = next((p for p in team.substitutes if p.role == 'GOALKEEPER' and not p.is_subbed), None)
            if not sub_in: return None
            sub_out = injured_gk
            reason = "due to injury"
        # 2. Handle Outfield Injury (must sub in best available)
        elif injured_outfield_player:
            sub_in = next((p for p in team.substitutes if p.role != 'GOALKEEPER' and not p.is_subbed), None)
            if not sub_in: return None
            sub_out = injured_outfield_player
            reason = "due to injury"
        # 3. Tactical Substitution (sub out tired/low priority, sub in best available)
        else:
            sub_in = next((p for p in team.substitutes if p.role != 'GOALKEEPER' and not p.is_subbed), None)
            if not sub_in: return None
            
            subbable_players = [p for p in team.pitch_players if p.role != 'GOALKEEPER' and p.card_status != 2 and not p.is_injured_match]
            if not subbable_players: return None
            
            # Sub out the player with the highest fatigue priority score (sub_priority handles role preference)
            sub_out = max(subbable_players, key=lambda p: p.fatigue * p.sub_priority * 10)
            
            if sub_out.fatigue < 0.4 and self.current_time < 75:
                return None
                
            reason = "for tactical reasons"
        
        if not sub_out or not sub_in: return None
        
        # Perform the swap on the pitch
        team.pitch_players.remove(sub_out)
        team.pitch_players.append(sub_in)
        
        sub_out.is_subbed = True
        sub_in.is_subbed = True
        
        try:
              team.substitutes.remove(sub_in)
        except ValueError:
             pass 

        team.subs_made += 1
        
        return f"**SUBSTITUTION!** {team.name} brings on {sub_in.name} ({sub_in.role}) for {sub_out.name} ({sub_out.role}) {reason}."
        
    def _advance_clock(self):
        """Advances the match clock by one minute."""
        if self.current_time < 45:
            self.current_time += 1
            return True
        elif self.current_time == 45:
            self.is_paused = True
            return True
        elif self.current_time > 45 and self.current_time < 90:
            self.current_time += 1
            return True
        elif self.current_time == 90:
            injury_time_factor = self.home_team.red_cards + self.away_team.red_cards + self.home_team.subs_made + self.away_team.subs_made
            self.injury_time = random.randint(1, 3) + injury_time_factor
            self.injury_time = min(7, self.injury_time)
            if self.print_commentary:
                print(f"\n\n*** 90+0' Added time: {self.injury_time} minutes ***")
            self.max_time = 90 + self.injury_time
            self.current_time += 1
            return True
        elif self.current_time > 90 and self.current_time <= self.max_time:
            self.current_time += 1
            return True
        
        return False
        
    def _handle_half_time_pause(self):
        """Displays half-time stats and waits for user input."""
        if not self.print_commentary: return
        
        print("\n\n" + "=" * 70)
        print("⏸️ *** HALF TIME BREAK! *** ⏸️")
        print(f"SCORE: **{self.home_team.name} {self.home_team.score} - {self.away_team.score} {self.away_team.name}**")
        print("-" * 70)
        
        self._print_match_stats(self.home_team, self.away_team)
        
        input("\n--- Press ENTER to start the Second Half ---")
        self.is_paused = False 

    def simulate_minute(self):
        
        if not self._advance_clock():
            return False
        
        minute = self.current_time
        H_TEAM = self.home_team
        A_TEAM = self.away_team
        
        if self.is_paused:
            self._handle_half_time_pause()
            self.current_time = 46
            minute = self.current_time
            if self.print_commentary:
                print("\n46' ⚽ KICK-OFF! The second half begins.")
        
        if self.print_commentary:
            print(f"\r{minute}' {H_TEAM.name} {H_TEAM.score}-{A_TEAM.score} {A_TEAM.name}", end="", flush=True) 
            time.sleep(1.5) 
            
            if minute == 1:
                print(f"\n{minute}' ⚽ KICK-OFF! The game starts.")
        
        # 2. Substitution Check 
        sub_message = None
        if minute >= 60 and random.random() < 0.35: 
            team_to_sub = random.choice([H_TEAM, A_TEAM])
            sub_message = self._do_substitution(team_to_sub)
        
        if sub_message and self.print_commentary: 
            print(f"\n{minute}' 📢 {sub_message}")
        
        # 3. Core Match Action 
        steps_per_minute = 5
        
        for _ in range(steps_per_minute):
            poss_roles, def_roles = self._determine_involved_roles()

            poss_player = self.current_possessor.get_player_by_role(poss_roles)
            def_player = self._determine_defender().get_player_by_role(def_roles)
            
            if not poss_player or not def_player: continue
            
            is_home_possessor = (self.current_possessor == H_TEAM)

            possession_maintained, message, new_poss_team, ball_reset = resolve_possession_step(
                poss_player, def_player, self.current_possessor, self._determine_defender(), is_home_possessor
            )
            
            self.current_possessor.possession_steps += 1
            self.total_possession_steps += 1

            if message and self.print_commentary:
                print(f"\n{minute}' 🔥 {message}")
                
            if new_poss_team != self.current_possessor:
                self.current_possessor = new_poss_team
            
            if ball_reset:
                self.ball_position = 50
            else:
                move_distance = random.randint(5, 10)
                if self.current_possessor == H_TEAM:
                    self.ball_position = min(100, self.ball_position + move_distance)
                else:
                    self.ball_position = max(0, self.ball_position - move_distance)
            
        return True
    
    def simulate_instant_result(self):
        """Simulates the entire match instantly."""
        
        total_steps = 450 + random.randint(0, 50) 
        
        H_TEAM = self.home_team
        A_TEAM = self.away_team

        for step in range(total_steps):
            
            poss_roles, def_roles = self._determine_involved_roles()

            poss_player = self.current_possessor.get_player_by_role(poss_roles)
            def_player = self._determine_defender().get_player_by_role(def_roles)
            
            if not poss_player or not def_player: continue
            
            is_home_possessor = (self.current_possessor == H_TEAM)

            possession_maintained, message, new_poss_team, ball_reset = resolve_possession_step(
                poss_player, def_player, self.current_possessor, self._determine_defender(), is_home_possessor
            )
            
            self.current_possessor.possession_steps += 1
            self.total_possession_steps += 1

            if new_poss_team != self.current_possessor:
                self.current_possessor = new_poss_team
            
            if ball_reset:
                self.ball_position = 50
            else:
                move_distance = random.randint(5, 10)
                if self.current_possessor == H_TEAM:
                    self.ball_position = min(100, self.ball_position + move_distance)
                else:
                    self.ball_position = max(0, self.ball_position - move_distance)
                    
        return H_TEAM.score, A_TEAM.score


    def simulate_match(self):
        
        H_TEAM = self.home_team
        A_TEAM = self.away_team

        if self.print_commentary:
            print("=" * 70)
            print(f"🏟️ MATCHDAY SIMULATION: {H_TEAM.name} ({H_TEAM.formation}) vs {A_TEAM.name} ({A_TEAM.formation})")
            print(f"📍 Location: {H_TEAM.stadium}")
            print("-" * 70)
            print(f"**{H_TEAM.name} Starters**:", ", ".join([p.name for p in H_TEAM.starters]))
            print(f"**{A_TEAM.name} Starters**:", ", ".join([p.name for p in A_TEAM.starters]))
            print("-" * 70)
            
            self._print_unavailable_players(H_TEAM)
            self._print_unavailable_players(A_TEAM)
            print("-" * 70)
            
            while self.current_time <= self.max_time:
                if not self.simulate_minute():
                    break
            
            print("\n\n" + "=" * 70)
            print("🎉 **FINAL WHISTLE!**")
            print(f"FINAL SCORE: **{H_TEAM.name} {H_TEAM.score} - {A_TEAM.score} {A_TEAM.name}**")
            print("=" * 70)
            
            self._print_match_stats(H_TEAM, A_TEAM, final=True)
            
            print("\n### ⚽ Goalscorers")
            self._print_scorers(H_TEAM, A_TEAM)
            
            print("-" * 70)
            
            return H_TEAM.score, A_TEAM.score
            
        else:
            # INSTANT RESULT MODE
            home_score, away_score = self.simulate_instant_result()
            return home_score, away_score

    def _print_unavailable_players(self, team: 'Team'):
        """Prints players unavailable for the current match due to persistent stats."""
        unavailable = [p for p in team.all_players if not p.is_available]
        if unavailable:
            status_list = []
            for p in unavailable:
                if p.injury_duration > 0:
                    status_list.append(f"{p.name} (Inj: {p.injury_duration} Rds)")
                elif p.suspension_rounds > 0:
                    status_list.append(f"{p.name} (Susp: {p.suspension_rounds} Rds)")
            
            if status_list:
                print(f"⚠️ **{team.name} Unavailable:** {', '.join(status_list)}")


    def _print_match_stats(self, H_TEAM: 'Team', A_TEAM: 'Team', final=False):
        """Prints the statistical summary of the match."""
        if not self.print_commentary: return
        
        if self.total_possession_steps > 0:
            h_pos_pc = round((H_TEAM.possession_steps / self.total_possession_steps) * 100)
            a_pos_pc = 100 - h_pos_pc 
        else:
            h_pos_pc = 50
            a_pos_pc = 50
        
        header = "Final Match Statistics" if final else "Half-Time Match Statistics"

        print(f"### 📊 {header}")
        print(f"| Stat | {H_TEAM.name} | {A_TEAM.name} |")
        print("|:---|:---:|:---:|")
        print(f"| **Possession** | **{h_pos_pc}%** | **{a_pos_pc}%** |")
        print(f"| Attempts | {H_TEAM.attempts} | {A_TEAM.attempts} |")
        print(f"| Shots On Target | {H_TEAM.shots_on_target} | {A_TEAM.shots_on_target} |")
        print(f"| Fouls Committed | {H_TEAM.fouls} | {A_TEAM.fouls} |")
        print(f"| Corners | {H_TEAM.corners} | {A_TEAM.corners} |")
        print(f"| Yellow Cards (Match) | {H_TEAM.yellow_cards} | {A_TEAM.yellow_cards} |")
        print(f"| Red Cards (Match) | {H_TEAM.red_cards} | {A_TEAM.red_cards} |")
        print(f"| Subs Made | {H_TEAM.subs_made} | {A_TEAM.subs_made} |")


    def _print_scorers(self, H_TEAM: 'Team', A_TEAM: 'Team'):
        """Prints the list of goalscorers."""
        if not self.print_commentary: return
        
        home_scorers = [p for p in H_TEAM.all_players if p.goals > 0 and p.is_available]
        away_scorers = [p for p in A_TEAM.all_players if p.goals > 0 and p.is_available]
        
        if home_scorers:
            print(f"- {H_TEAM.name}: {', '.join([f'{p.name} ({p.goals})' for p in home_scorers])}")
        else:
            print(f"- {H_TEAM.name}: None")

        if away_scorers:
            print(f"- {A_TEAM.name}: {', '.join([f'{p.name} ({p.goals})' for p in away_scorers])}")
        else:
            print(f"- {A_TEAM.name}: None")

# ====================================================================
# 4. EXECUTION LOGIC & PERSISTENCE
# ====================================================================

def load_initial_or_persisted_team_data(all_team_data: Dict[str, Dict[str, Any]], persisted_team_data: Dict[str, Dict[str, Any]] | None) -> Dict[str, Dict[str, Any]]:
    """Merges initial team data with player persistence data if available."""
    if not persisted_team_data:
        return all_team_data
    
    # Create a deep copy of the base team data to overlay persistence info
    merged_data = json.loads(json.dumps(all_team_data))
    
    for team_name, persistent_team in persisted_team_data.items():
        if team_name in merged_data:
            initial_players_map = {p['name']: p for p in merged_data[team_name]['players']}
            
            for p_player in persistent_team['players']:
                p_name = p_player['name']
                if p_name in initial_players_map:
                    # Overlay persistence data onto the base player data
                    initial_players_map[p_name]['injury_duration'] = p_player.get('injury_duration', 0)
                    initial_players_map[p_name]['suspension_rounds'] = p_player.get('suspension_rounds', 0)
                    initial_players_map[p_name]['goals'] = p_player.get('goals', 0)
                    initial_players_map[p_name]['fouls'] = p_player.get('fouls', 0)
                    initial_players_map[p_name]['yellow_cards'] = p_player.get('yellow_cards', 0)
                    initial_players_map[p_name]['red_cards'] = p_player.get('red_cards', 0)

    return merged_data

def update_persistence_after_match(team: 'Team'):
    """Updates persistent stats like suspension and injury duration."""
    for player in team.all_players:
        
        # 1. Injury Reduction
        if player.injury_duration > 0:
            player.injury_duration -= 1
            if player.injury_duration < 0: player.injury_duration = 0
            
        # 2. Suspension Reduction
        if player.suspension_rounds > 0:
            player.suspension_rounds -= 1
            if player.suspension_rounds < 0: player.suspension_rounds = 0

def run_single_match_mode(ALL_TEAM_DATA: Dict[str, Dict[str, Any]], team_names: List[str]):
    """Prompts the user for two teams and runs a single match simulation."""
    
    print("\n--- Team Selection for Single Match ---")
    
    for i, name in enumerate(team_names):
        print(f"[{i+1}] {name}")
        
    def get_selection(prompt):
        while True:
            try:
                choice = input(f"\nSelect {prompt} (1-{len(team_names)}): ")
                index = int(choice) - 1
                if 0 <= index < len(team_names):
                    selected_name = team_names[index]
                    return selected_name, ALL_TEAM_DATA[selected_name]
                else:
                    print("Invalid choice. Please select a number from the list.")
            except ValueError:
                print("Invalid input. Please enter a number.")

    home_name, home_data = get_selection("Home Team")
    
    while True:
        away_name, away_data = get_selection("Away Team")
        if away_name != home_name:
            break
        print(f"{away_name} is already the Home Team. Please choose a different Away Team.")

    print(f"\nMatch Selected: **{home_name} vs {away_name}**\n")

    try:
        match = CommentaryMatch(home_data, away_data, print_commentary=True)
        match.simulate_match()
    except ValueError as e:
        print(f"FATAL ERROR during single match setup: {e}")


def run_league_simulation_mode(ALL_TEAM_DATA: Dict[str, Dict[str, Any]], team_names: List[str], selected_league: str, selected_season: str, saved_state: Dict[str, Any] | None):
    """Generates the schedule or loads state, and runs an entire league season."""
    
    # --- INITIALIZATION ---
    
    persisted_team_data = saved_state.get('ALL_TEAM_DATA_PERSISTENCE') if saved_state else None
    
    # Merge base team data with persistence data (injuries, suspensions, goals, etc.)
    full_persisted_data = load_initial_or_persisted_team_data(ALL_TEAM_DATA, persisted_team_data)
    
    # Create Team objects (these will carry all match-time and persistent data)
    league_teams = {}
    
    # We must ensure team objects are created using the data structure that includes persistence
    try:
        for name in team_names:
            if name != "BYE":
                # Team.__init__ uses full_persisted_data to initialise Player objects with persistence
                league_teams[name] = Team(full_persisted_data[name])
    except ValueError as e:
        print(f"\nFATAL TEAM SELECTION ERROR: {e}")
        print("Please check your team JSON files to ensure all required players are available for the formation.")
        return 
    
    
    if saved_state:
        # Load Existing State
        print("\n" + "=" * 50)
        print(f"🔄 Resuming **{selected_league.upper()}** League Simulation 🔄")
        print("=" * 50)
        
        league_schedule = saved_state['schedule_remaining']
        league_table = LeagueTable([name for name in team_names if name != "BYE"])
        league_table.standings = saved_state['standings']
        
        total_rounds = saved_state['total_rounds']
        start_round = saved_state['last_completed_round'] + 1
        
        print(f"Resuming from Round {start_round}...")
        league_table.display_table(len(team_names), selected_league, total_rounds)
        
    else:
        # Start New Season
        print("\n" + "=" * 50)
        print(f"⚽ Starting **{selected_league.upper()}** League Simulation ({len(team_names)} teams) ⚽")
        print("=" * 50)
        
        league_schedule = generate_schedule(team_names)
        league_table = LeagueTable([name for name in team_names if name != "BYE"])
        total_rounds = len(league_schedule)
        start_round = 1


    # --- SIMULATION LOOP ---
    
    for i in range(len(league_schedule)):
        round_fixtures = league_schedule[i]
        round_num = start_round + i
        league_table.current_round = round_num
        
        print(f"\n--- 📅 ROUND {round_num} of {total_rounds} ---")

        for home_team_name, away_team_name in round_fixtures:
            
            if home_team_name == "BYE" or away_team_name == "BYE": continue
            
            # The *data* passed to CommentaryMatch must contain the current persistence state,
            # which is correctly represented in the Player objects inside league_teams.
            H_TEAM_OBJ = league_teams[home_team_name]
            A_TEAM_OBJ = league_teams[away_team_name]
            
            # Recreate the data structures for the match engine using the current persistent Player objects
            # This ensures the match uses the current injury/suspension status
            home_match_data = H_TEAM_OBJ.to_dict() 
            away_match_data = A_TEAM_OBJ.to_dict()
            
            commentary_on = get_match_action_choice(home_team_name, away_team_name)

            try:
                # CommentaryMatch init calls Team init, which re-reads player data 
                # (which now contains persistence) and selects the available starters.
                match = CommentaryMatch(home_match_data, away_match_data, print_commentary=commentary_on)
                
                home_score, away_score = match.simulate_match()
                
                if not commentary_on:
                    print(f"  > **RESULT:** {home_team_name} {home_score} - {away_score} {away_team_name}")
                
                league_table.update_table(home_team_name, away_team_name, home_score, away_score)
                
                # Update persistent status (injuries/suspensions/goals) 
                # and reduce turn counts for the next round
                
                # 1. Update persistence in the match objects
                update_persistence_after_match(match.home_team) 
                update_persistence_after_match(match.away_team)
                
                # 2. Update the main league_teams reference after the match (crucial for accurate saving)
                league_teams[H_TEAM_OBJ.name] = match.home_team
                league_teams[A_TEAM_OBJ.name] = match.away_team
                
            except Exception as e:
                print(f"\n❌ **FATAL MATCH ERROR** in Round {round_num}: {home_team_name} vs {away_team_name}")
                print(f"  Error: {e}")
                print("  Stopping league simulation to prevent further data corruption.")
                return 
        
        # --- SAVE PROGRESS AFTER ROUND COMPLETION ---
        schedule_remaining = league_schedule[i+1:] 

        save_data = {
            'selected_league': selected_league,
            'selected_season': selected_season,
            'total_rounds': total_rounds,
            'last_completed_round': round_num,
            'standings': league_table.standings,
            'schedule_remaining': schedule_remaining,
            'teams': league_teams 
        }
        save_league_progress(save_data, selected_league, selected_season)

        # 3. Display table and pause
        if round_num % 5 == 0 or round_num == total_rounds:
             league_table.display_table(len(team_names), selected_league, total_rounds)
        
        if round_num % 10 == 0 and round_num < total_rounds:
            input("\n--- Press ENTER to continue the League Simulation ---")


    # --- SEASON COMPLETE ---
    print("\n" + "=" * 80)
    print("👑 **SEASON COMPLETE!**")
    league_table.display_table(len(team_names), selected_league, total_rounds)
    print("=" * 80)
    

if __name__ == '__main__':
    
    # --- STEP 1: INITIAL LOAD ---
    base_data_path = "data" 
    available_leagues = scan_data_directory(base_data_path)
    
    if not available_leagues:
        print("No leagues found in the data directory. Exiting.")
        exit()

    while True:
        
        # --- 1. LEAGUE SELECTION ---
        selected_season, selected_country = get_user_league_selection(available_leagues)
        
        if not selected_country:
            break 
            
        # --- 2. LOAD TEAMS FOR SELECTED LEAGUE ---
        target_dir = None
        # Find the correct directory path based on the selected season and country
        region_scan_path = os.path.join(base_data_path, 'teams', selected_season, 'CLUB_TEAMS')
        
        if os.path.isdir(region_scan_path):
            for region in os.listdir(region_scan_path):
                test_path = os.path.join(region_scan_path, region, selected_country)
                if os.path.isdir(test_path):
                    target_dir = test_path
                    break
                
        if not target_dir:
            print(f"FATAL ERROR: Could not find the selected league directory for {selected_country} in {selected_season}. Returning to menu.")
            continue

        print(f"\nLoading teams from: {target_dir}")
        ALL_TEAM_DATA = load_all_teams_from_directory(target_dir) 
        
        team_names = list(ALL_TEAM_DATA.keys())
        
        if len(team_names) < 2:
            print("Insufficient number of teams loaded. Returning to menu.")
            continue
            
        # --- 3. CHOOSE MODE ---
        print("\n--- Simulation Mode Selection ---")
        print("[1] Run Single Match with commentary")
        print(f"[2] Run Full League Simulation for {selected_country} ({len(team_names)} teams)")
        print("[3] Exit Program")
        
        mode_selected = False
        while not mode_selected:
            mode_choice = input("\nSelect Mode (1, 2, or 3): ")
            if mode_choice == '1':
                run_single_match_mode(ALL_TEAM_DATA, team_names)
                mode_selected = True
            elif mode_choice == '2':
                # --- LEAGUE MODE WITH SAVE/LOAD CHECK ---
                saved_state = load_league_progress(selected_country, selected_season)
                
                if saved_state:
                    print("\n**SAVE FILE FOUND!**")
                    action = input("[1] Resume Saved Game (Round " + str(saved_state['last_completed_round'] + 1) + ") or [2] Start New Season? (1/2): ")
                    if action == '2':
                        saved_state = None 
                
                run_league_simulation_mode(ALL_TEAM_DATA, team_names, selected_country, selected_season, saved_state)
                mode_selected = True
            elif mode_choice == '3':
                print("Exiting program. Goodbye!")
                exit()
            else:
                print("Invalid choice. Please enter '1', '2', or '3'.")
        
        input("\n--- Test Complete. Press ENTER to return to the League Selection Menu ---")
        
    print("Program finished.")