from datetime import datetime, timezone
from io import BytesIO
import pandas as pd
import requests
from .config import BASE_URL, SEASONS, LEAGUES
from .db import upsert_matches, log_update

HEADERS = {'User-Agent': 'Mozilla/5.0 (compatible; Bet365HistoricalMatcher/2.0; +https://github.com/)'}


def _clean_value(value):
    if pd.isna(value): return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    return text or None


def _date_string(value):
    if value is None: return None
    parsed = pd.to_datetime(value, dayfirst=True, errors='coerce')
    return None if pd.isna(parsed) else parsed.strftime('%Y-%m-%d')


def fetch_csv(season_code, league_code, timeout=35):
    url = BASE_URL.format(season=season_code, league=league_code)
    response = requests.get(url, headers=HEADERS, timeout=timeout)
    response.raise_for_status()
    content=response.content
    if not content.strip(): raise ValueError('CSV dosyası boş.')
    # HTML error pages sometimes return HTTP 200; reject them explicitly.
    if content.lstrip().lower().startswith((b'<!doctype html',b'<html')):
        raise ValueError('Kaynak CSV yerine HTML sayfası döndürdü.')
    try:
        frame=pd.read_csv(BytesIO(content),encoding='utf-8-sig',low_memory=False)
    except UnicodeDecodeError:
        frame=pd.read_csv(BytesIO(content),encoding='latin-1',low_memory=False)
    frame.columns=[str(c).replace('\ufeff','').strip() for c in frame.columns]
    return frame


def update_database(season_names, league_codes, progress=None):
    started=datetime.now(timezone.utc).isoformat()
    added=updated=skipped=unchanged=0
    errors=[]
    tasks=[(s,SEASONS[s],l) for s in season_names for l in league_codes]
    total=max(len(tasks),1)
    for index,(season_name,season_code,league_code) in enumerate(tasks,1):
        if progress: progress(index-1,total,f'{season_name} · {league_code} indiriliyor')
        try:
            frame=fetch_csv(season_code,league_code)
            required={'Date','HomeTeam','AwayTeam'}
            if not required.issubset(frame.columns):
                raise ValueError('Gerekli kolonlar bulunamadı: '+', '.join(sorted(required-set(frame.columns))))
            league_name=LEAGUES.get(league_code,league_code)
            batch=[]
            for _,row in frame.iterrows():
                raw={str(k):_clean_value(v) for k,v in row.to_dict().items()}
                match_date=_date_string(raw.get('Date'))
                home,away=raw.get('HomeTeam'),raw.get('AwayTeam')
                if not home or not away or not match_date:
                    skipped+=1; continue
                key='|'.join([season_code,league_code,match_date,str(home),str(away)])
                batch.append({'match_key':key,'season':season_name,
                    'league_code':league_code,'league_name':league_name,
                    'match_date':match_date,'home_team':str(home),'away_team':str(away),'raw':raw})
            counts=upsert_matches(batch)
            added+=counts['added']; updated+=counts['updated']; unchanged+=counts['unchanged']
        except requests.HTTPError as exc:
            errors.append(f'{season_name}/{league_code}: HTTP {exc}')
        except requests.RequestException as exc:
            errors.append(f'{season_name}/{league_code}: bağlantı hatası: {exc}')
        except Exception as exc:
            errors.append(f'{season_name}/{league_code}: {type(exc).__name__}: {exc}')
    if progress: progress(total,total,'Güncelleme tamamlandı')
    log_update(started,'success' if not errors else ('partial' if added+updated+unchanged else 'failed'),
               added,updated,skipped,errors)
    return {'added':added,'updated':updated,'unchanged':unchanged,
            'skipped':skipped,'errors':errors}
