import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.db import init_db
from src.football_data import update_database
from src.config import SEASONS, LEAGUES

init_db()
report = update_database(list(SEASONS), list(LEAGUES))
print(report)
if report['errors']:
    # Some league files can legitimately be absent for a season; report them.
    # Fail only if every requested source file failed.
    requested = len(SEASONS) * len(LEAGUES)
    if len(report['errors']) >= requested:
        raise SystemExit(1)
