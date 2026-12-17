import math
import pandas as pd

STAT_PAIRS = {
    'Şut': ('HS','AS'), 'İsabetli şut': ('HST','AST'), 'Korner': ('HC','AC'),
    'Faul': ('HF','AF'), 'Sarı kart': ('HY','AY'), 'Kırmızı kart': ('HR','AR'),
    'Ofsayt': ('HO','AO'), 'Direkten dönen': ('HHW','AHW'),
}


def num(raw, key):
    try:
        x = float(raw.get(key))
        return x if math.isfinite(x) else None
    except (TypeError, ValueError): return None


def _pct(count, n):
    return round(100 * count / n, 1) if n else None


def summarize(matches_df, handicap_line_key="AHh"):
    if matches_df is None or matches_df.empty: return {}, pd.DataFrame()
    raws = list(matches_df['_raw'])
    rows, summary = [], {'Eşleşen maç': len(raws)}
    def add(label, predicate, keys=('FTHG','FTAG')):
        vals = [(num(r, keys[0]), num(r, keys[1])) for r in raws]
        valid = [(a,b) for a,b in vals if a is not None and b is not None]
        if not valid: return
        count = sum(bool(predicate(a,b)) for a,b in valid)
        rows.append({'Market / Sonuç':label, 'Gerçekleşen':count,
                     'Örneklem':len(valid), 'Gerçekleşme (%)':_pct(count,len(valid))})
    add('MS1', lambda h,a:h>a); add('MSX', lambda h,a:h==a); add('MS2', lambda h,a:h<a)
    add('1X', lambda h,a:h>=a); add('X2', lambda h,a:h<=a); add('12', lambda h,a:h!=a)
    for line in (0.5,1.5,2.5,3.5,4.5):
        add(f'{line} Üst', lambda h,a,l=line:h+a>l)
        add(f'{line} Alt', lambda h,a,l=line:h+a<l)
    add('KG Var', lambda h,a:h>0 and a>0); add('KG Yok', lambda h,a:h==0 or a==0)
    add('Ev sahibi gol atar', lambda h,a:h>0); add('Deplasman gol atar', lambda h,a:a>0)
    add('Ev sahibi gol yemeden', lambda h,a:a==0); add('Deplasman gol yemeden', lambda h,a:h==0)
    # Half-time outcomes
    add('İY 1', lambda h,a:h>a, ('HTHG','HTAG'))
    add('İY X', lambda h,a:h==a, ('HTHG','HTAG'))
    add('İY 2', lambda h,a:h<a, ('HTHG','HTAG'))
    # Half-time/full-time combination
    combo = {}
    for r in raws:
        hh,ha,fh,fa = num(r,'HTHG'),num(r,'HTAG'),num(r,'FTHG'),num(r,'FTAG')
        if None in (hh,ha,fh,fa): continue
        def outcome(x,y): return '1' if x>y else ('X' if x==y else '2')
        key = outcome(hh,ha)+'/'+outcome(fh,fa)
        combo[key] = combo.get(key,0)+1
    combo_n = sum(combo.values())
    for k,v in sorted(combo.items()):
        rows.append({'Market / Sonuç':f'Devre / Maç {k}', 'Gerçekleşen':v,
                     'Örneklem':combo_n, 'Gerçekleşme (%)':_pct(v,combo_n)})
    # Asian handicap settlement is calculated only when the source line is present.
    # For whole/half goal lines this gives win/push/loss. Quarter lines are split
    # into two adjacent half-stakes to represent half-win/half-loss correctly.
    ah_groups = {'AH Ev sahibi Kazandı':0.0,'AH İade':0.0,'AH Kaybetti':0.0,
                 'AH Deplasman Kazandı':0.0,'AH Deplasman İade':0.0,'AH Deplasman Kaybetti':0.0}
    ah_n=0
    for r in raws:
        hg,ag,line=num(r,'FTHG'),num(r,'FTAG'),num(r,handicap_line_key)
        if hg is None or ag is None or line is None: continue
        ah_n+=1
        def settle(diff, handicap):
            # Return stake fractions (win, push, loss); split quarter lines.
            q=round(handicap*4)/4
            if abs(q*2-round(q*2))<1e-8:
                adj=diff+q
                return (1,0,0) if adj>1e-8 else ((0,1,0) if abs(adj)<=1e-8 else (0,0,1))
            low=math.floor(q*2)/2
            high=low+0.5
            results=[]
            for ln in (low,high):
                adj=diff+ln
                results.append((1,0,0) if adj>1e-8 else ((0,1,0) if abs(adj)<=1e-8 else (0,0,1)))
            return tuple((results[0][i]+results[1][i])/2 for i in range(3))
        w,p,l=settle(hg-ag,line)
        ah_groups['AH Ev sahibi Kazandı']+=w; ah_groups['AH İade']+=p; ah_groups['AH Kaybetti']+=l
        # Away line is the opposite of the home line.
        w,p,l=settle(ag-hg,-line)
        ah_groups['AH Deplasman Kazandı']+=w; ah_groups['AH Deplasman İade']+=p; ah_groups['AH Deplasman Kaybetti']+=l
    if ah_n:
        for label,count in ah_groups.items():
            rows.append({'Market / Sonuç':label,'Gerçekleşen':round(count,2),
                         'Örneklem':ah_n,'Gerçekleşme (%)':_pct(count,ah_n)})

    # Score and match stats summaries, only when present.
    score_rows = [(num(r,'FTHG'),num(r,'FTAG')) for r in raws]
    scores = [(h,a) for h,a in score_rows if h is not None and a is not None]
    if scores:
        summary['Skoru bulunan maç'] = len(scores)
        summary['Ortalama toplam gol'] = round(sum(h+a for h,a in scores)/len(scores),2)
        summary['Ortalama ev sahibi golü'] = round(sum(h for h,a in scores)/len(scores),2)
        summary['Ortalama deplasman golü'] = round(sum(a for h,a in scores)/len(scores),2)
        score_counts = {}
        for h,a in scores: score_counts[f'{int(h)}-{int(a)}'] = score_counts.get(f'{int(h)}-{int(a)}',0)+1
        summary['En sık skorlar'] = sorted(score_counts.items(), key=lambda x:(-x[1],x[0]))[:10]
    for label,(hk,ak) in STAT_PAIRS.items():
        vals=[(num(r,hk),num(r,ak)) for r in raws]
        vals=[(h,a) for h,a in vals if h is not None and a is not None]
        if vals:
            summary[f'{label} ortalaması']={'Ev':round(sum(h for h,a in vals)/len(vals),2),
                'Dep':round(sum(a for h,a in vals)/len(vals),2),'Örneklem':len(vals)}
    return summary, pd.DataFrame(rows)


def backtest(matches, odds_columns, min_history=30, top_n=50, seasons=None, leagues=None):
    """Expanding walk-forward: each test fixture sees strictly earlier matches only."""
    ordered = sorted(matches, key=lambda m: (m.get('match_date') or '',m['match_key']))
    records=[]
    from .matcher import match_history, valid_odds
    for idx, target in enumerate(ordered):
        if seasons and target['season'] not in seasons: continue
        if leagues and target['league_code'] not in leagues: continue
        odds={c:target['raw'].get(c) for c in odds_columns}
        if not odds or any(not valid_odds(v) for v in odds.values()): continue
        prior=ordered[:idx]
        required={}
        if any(c in odds_columns for c in ('B365AHH','B365AHA')):
            required['AHh']=target['raw'].get('AHh')
        if any(c in odds_columns for c in ('B365CAHH','B365CAHA')):
            required['AHCh']=target['raw'].get('AHCh')
        if any(v is None for v in required.values()): continue
        similar, err=match_history(prior,odds,top_n=top_n,before_date=target.get('match_date'),
                                  leagues=leagues,required_values=required)
        if err or len(similar)<min_history: continue
        h,a=num(target['raw'],'FTHG'),num(target['raw'],'FTAG')
        if h is None or a is None: continue
        score_sample=sum(1 for raw in similar['_raw'] if num(raw,'FTHG') is not None and num(raw,'FTAG') is not None)
        if score_sample < min_history: continue
        rates={'MS1':_rate(similar,'home'),'MSX':_rate(similar,'draw'),'MS2':_rate(similar,'away')}
        predicted=max(rates,key=lambda k: rates[k] if rates[k] is not None else -1)
        actual='MS1' if h>a else ('MSX' if h==a else 'MS2')
        records.append({'Tarih':target.get('match_date'),'Lig':target.get('league_name'),
            'Maç':f"{target.get('home_team')} - {target.get('away_team')}",
            'Tahmin örneklemi':len(similar),'Skor örneklemi':score_sample,'Gerçek skor':f'{int(h)}-{int(a)}',
            'En yakın mesafe':round(float(similar.iloc[0]['Mesafe']),4),
            'Gerçek sonuç':actual,'En yüksek frekans tahmini':predicted,
            'Tahmin isabetli':predicted==actual,
            'Benzerlerde MS1 (%)':rates['MS1'],
            'Benzerlerde MSX (%)':rates['MSX'],
            'Benzerlerde MS2 (%)':rates['MS2']})
    return pd.DataFrame(records)


def _rate(df, kind):
    n=0; c=0
    for raw in df['_raw']:
        h,a=num(raw,'FTHG'),num(raw,'FTAG')
        if h is None or a is None: continue
        n+=1; c+= (h>a if kind=='home' else h==a if kind=='draw' else h<a)
    return _pct(c,n)
