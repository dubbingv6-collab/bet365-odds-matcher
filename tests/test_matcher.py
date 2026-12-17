from src.matcher import match_history
from src.analytics import summarize


def sample(key, day, odds, hg=2, ag=1):
    return {'match_key':key,'season':'2024/2025','league_code':'E0',
        'league_name':'England','match_date':day,'home_team':'Home','away_team':'Away',
        'raw':{**odds,'FTHG':hg,'FTAG':ag,'HTHG':1,'HTAG':0}}


def test_missing_market_excludes_match():
    matches=[sample('a','2024-08-01',{'B365H':2,'B365D':3,'B365A':4}),
             sample('b','2024-08-02',{'B365H':2.1,'B365D':3.1})]
    result,error=match_history(matches,{'B365H':2,'B365D':3,'B365A':4})
    assert error is None and len(result)==1 and result.iloc[0]['match_key']=='a'


def test_distance_is_equal_weight_log_ratio_rms():
    matches=[sample('a','2024-08-01',{'B365H':2,'B365D':4})]
    result,error=match_history(matches,{'B365H':2,'B365D':2})
    assert error is None
    assert abs(result.iloc[0]['Mesafe']-(0.5*(0**2+__import__('math').log(2)**2))**0.5)<1e-10


def test_future_and_same_day_matches_are_excluded():
    matches=[sample('old','2024-08-01',{'B365H':2}),
             sample('same','2024-08-02',{'B365H':2}),
             sample('future','2024-08-03',{'B365H':2})]
    result,error=match_history(matches,{'B365H':2},before_date='2024-08-02')
    assert error is None and result['match_key'].tolist()==['old']


def test_market_summary_uses_available_score_rows():
    import pandas as pd
    df=pd.DataFrame([{'_raw':{'FTHG':2,'FTAG':1,'HTHG':1,'HTAG':0}},
                     {'_raw':{'FTHG':0,'FTAG':0}}])
    summary,table=summarize(df)
    ms1=table[table['Market / Sonuç']=='MS1'].iloc[0]
    assert ms1['Örneklem']==2 and ms1['Gerçekleşen']==1
    assert summary['Skoru bulunan maç']==2


def test_required_handicap_line_is_matched_exactly():
    matches=[sample('line-a','2024-08-01',{'B365AHH':1.9},hg=2,ag=1),
             sample('line-b','2024-08-02',{'B365AHH':1.9},hg=2,ag=1)]
    matches[0]['raw']['AHh']=-0.5
    matches[1]['raw']['AHh']=-1.0
    result,error=match_history(matches,{'B365AHH':1.9},required_values={'AHh':-0.5})
    assert error is None and result['match_key'].tolist()==['line-a']
