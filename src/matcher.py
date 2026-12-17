import math
import numpy as np
import pandas as pd


def valid_odds(value):
    try:
        x = float(value)
        return math.isfinite(x) and x > 1.0
    except (TypeError, ValueError):
        return False


def find_odds_columns(matches):
    cols = set()
    for match in matches:
        for col, value in match['raw'].items():
            # Strict bookmaker filter: never include market averages or another bookmaker.
            if col.startswith('B365') and valid_odds(value):
                cols.add(col)
    return sorted(cols, key=lambda x: (0 if x in ('B365H','B365D','B365A') else 1, x))


def match_history(matches, target_odds, top_n=50, seasons=None, leagues=None,
                  same_league=None, before_date=None, role=None, required_values=None):
    features = {k: float(v) for k, v in target_odds.items() if valid_odds(v)}
    if not features:
        return pd.DataFrame(), 'Karşılaştırma için geçerli oran girilmedi.'
    rows = []
    for m in matches:
        if seasons and m['season'] not in seasons: continue
        if leagues and m['league_code'] not in leagues: continue
        if same_league and m['league_code'] != same_league: continue
        if before_date and m.get('match_date') and m['match_date'] >= str(before_date): continue
        if role == 'home' and m.get('home_team','').casefold() != target_odds.get('__home_team','').casefold(): continue
        if role == 'away' and m.get('away_team','').casefold() != target_odds.get('__away_team','').casefold(): continue
        raw, deltas = m['raw'], []
        metadata_ok = True
        for meta_col, meta_value in (required_values or {}).items():
            try:
                if abs(float(raw.get(meta_col)) - float(meta_value)) > 1e-6:
                    metadata_ok = False
                    break
            except (TypeError, ValueError):
                metadata_ok = False
                break
        if not metadata_ok:
            continue
        for col, target in features.items():
            value = raw.get(col)
            if not valid_odds(value):
                break
            deltas.append(math.log(float(value) / target))
        if len(deltas) != len(features): continue
        distance = float(np.sqrt(np.mean(np.square(deltas))))
        raw = m['raw']
        rows.append({'Tarih':m.get('match_date'), 'Sezon':m.get('season'),
            'Lig':m.get('league_name'), 'Ev Sahibi':m.get('home_team'),
            'Deplasman':m.get('away_team'), 'Skor':score(raw, 'FTHG','FTAG'),
            'İY Skor':score(raw, 'HTHG','HTAG'), 'Mesafe':distance,
            'match_key':m['match_key'], '_raw':raw})
    if not rows:
        return pd.DataFrame(), 'Girilen tüm oranları eksiksiz taşıyan uygun geçmiş maç bulunamadı.'
    return pd.DataFrame(rows).sort_values(['Mesafe','Tarih'], ascending=[True,False]).head(int(top_n)).reset_index(drop=True), None


def score(raw, home_key, away_key):
    h, a = raw.get(home_key), raw.get(away_key)
    try:
        if h is None or a is None: return ''
        return f'{int(float(h))}-{int(float(a))}'
    except (TypeError, ValueError): return ''
