from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = APP_DIR / "data"
DB_PATH = DATA_DIR / "odds_matcher.sqlite3"

SEASONS = {
    "2024/2025": "2425",
    "2025/2026": "2526",
    "2026/2027": "2627",
}

# Football-data league codes. Missing files are skipped and reported.
LEAGUES = {
    "E0": "England Premier League",
    "E1": "England Championship",
    "E2": "England League One",
    "E3": "England League Two",
    "EC": "England National League",
    "SC0": "Scotland Premiership",
    "SC1": "Scotland Championship",
    "SC2": "Scotland League One",
    "SC3": "Scotland League Two",
    "D1": "Germany Bundesliga",
    "D2": "Germany 2. Bundesliga",
    "I1": "Italy Serie A",
    "I2": "Italy Serie B",
    "SP1": "Spain La Liga",
    "SP2": "Spain Segunda",
    "F1": "France Ligue 1",
    "F2": "France Ligue 2",
    "N1": "Netherlands Eredivisie",
    "B1": "Belgium First Division",
    "P1": "Portugal Primeira Liga",
    "T1": "Turkey Super Lig",
    "G1": "Greece Super League",
}
BASE_URL = "https://www.football-data.co.uk/mmz4281/{season}/{league}.csv"

# Bet365 1X2 early and closing columns.
CORE_ODDS = {
    "B365H": "Bet365 MS1 (erken)",
    "B365D": "Bet365 MSX (erken)",
    "B365A": "Bet365 MS2 (erken)",
    "B365CH": "Bet365 MS1 (kapanış)",
    "B365CD": "Bet365 MSX (kapanış)",
    "B365CA": "Bet365 MS2 (kapanış)",
}
