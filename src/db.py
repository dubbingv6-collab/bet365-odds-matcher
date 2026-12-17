import json
import sqlite3
from datetime import datetime, timezone
from .config import DATA_DIR, DB_PATH


def connect():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=60)
    con.row_factory = sqlite3.Row
    con.execute('PRAGMA journal_mode=WAL')
    con.execute('PRAGMA foreign_keys=ON')
    con.execute('PRAGMA busy_timeout=60000')
    return con


def init_db():
    with connect() as con:
        con.execute('''CREATE TABLE IF NOT EXISTS matches (
            match_key TEXT PRIMARY KEY, season TEXT NOT NULL, league_code TEXT NOT NULL,
            league_name TEXT NOT NULL, match_date TEXT, home_team TEXT, away_team TEXT,
            raw_json TEXT NOT NULL, source_updated_at TEXT NOT NULL)''')
        con.execute('''CREATE TABLE IF NOT EXISTS update_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT, started_at TEXT NOT NULL,
            finished_at TEXT, status TEXT NOT NULL, added INTEGER DEFAULT 0,
            updated INTEGER DEFAULT 0, skipped INTEGER DEFAULT 0, errors TEXT)''')
        con.execute('CREATE INDEX IF NOT EXISTS idx_matches_date ON matches(match_date)')
        con.execute('CREATE INDEX IF NOT EXISTS idx_matches_season ON matches(season)')
        con.execute('CREATE INDEX IF NOT EXISTS idx_matches_league ON matches(league_code)')


def upsert_matches(records):
    added = updated = unchanged = 0
    with connect() as con:
        for record in records:
            payload = json.dumps(record['raw'], ensure_ascii=False, default=str, sort_keys=True)
            old = con.execute('SELECT raw_json, league_name FROM matches WHERE match_key=?',
                              (record['match_key'],)).fetchone()
            now = datetime.now(timezone.utc).isoformat()
            if old is None:
                con.execute('''INSERT INTO matches VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''', (
                    record['match_key'], record['season'], record['league_code'],
                    record['league_name'], record.get('match_date'), record.get('home_team'),
                    record.get('away_team'), payload, now))
                added += 1
            elif old['raw_json'] == payload and old['league_name'] == record['league_name']:
                unchanged += 1
            else:
                con.execute('''UPDATE matches SET league_name=?, match_date=?, home_team=?,
                    away_team=?, raw_json=?, source_updated_at=? WHERE match_key=?''', (
                    record['league_name'], record.get('match_date'), record.get('home_team'),
                    record.get('away_team'), payload, now, record['match_key']))
                updated += 1
    return {'added': added, 'updated': updated, 'unchanged': unchanged}


def upsert_match(record):
    counts = upsert_matches([record])
    return 'added' if counts['added'] else ('updated' if counts['updated'] else 'unchanged')


def load_matches(seasons=None, leagues=None):
    query, args = 'SELECT * FROM matches WHERE 1=1', []
    if seasons:
        query += ' AND season IN (' + ','.join('?' for _ in seasons) + ')'
        args.extend(seasons)
    if leagues:
        query += ' AND league_code IN (' + ','.join('?' for _ in leagues) + ')'
        args.extend(leagues)
    query += ' ORDER BY match_date DESC'
    with connect() as con:
        rows = con.execute(query, args).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item['raw'] = json.loads(item.pop('raw_json'))
        result.append(item)
    return result


def log_update(started_at, status, added=0, updated=0, skipped=0, errors=None):
    with connect() as con:
        con.execute('''INSERT INTO update_log(started_at, finished_at, status,
            added, updated, skipped, errors) VALUES (?, ?, ?, ?, ?, ?, ?)''', (
            started_at, datetime.now(timezone.utc).isoformat(), status, added,
            updated, skipped, json.dumps(errors or [], ensure_ascii=False)))


def last_update():
    with connect() as con:
        row = con.execute('SELECT * FROM update_log ORDER BY id DESC LIMIT 1').fetchone()
    return dict(row) if row else None


def match_count():
    with connect() as con:
        return con.execute('SELECT COUNT(*) FROM matches').fetchone()[0]
