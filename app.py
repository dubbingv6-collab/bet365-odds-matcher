import streamlit as st
import pandas as pd
from datetime import date
from src.config import SEASONS, LEAGUES, CORE_ODDS, DB_PATH
from src.db import init_db, load_matches, match_count, last_update
from src.football_data import update_database
from src.matcher import find_odds_columns, match_history, valid_odds
from src.analytics import summarize, backtest

st.set_page_config(page_title='Bet365 Geçmiş Oran Analizi', page_icon='⚽', layout='wide')
init_db()

LABELS={
'B365H':'MS 1 · Erken oran','B365D':'MS X · Erken oran','B365A':'MS 2 · Erken oran',
'B365CH':'MS 1 · Kapanış oranı','B365CD':'MS X · Kapanış oranı','B365CA':'MS 2 · Kapanış oranı',
'B365>2.5':'2.5 Üst · Erken oran','B365<2.5':'2.5 Alt · Erken oran',
'B365C>2.5':'2.5 Üst · Kapanış oranı','B365C<2.5':'2.5 Alt · Kapanış oranı',
'B365AHH':'Asya handikap · Ev sahibi oranı','B365AHA':'Asya handikap · Deplasman oranı',
'B365CAHH':'Asya handikap · Ev sahibi kapanış','B365CAHA':'Asya handikap · Deplasman kapanış'}
def market_label(c): return f'{c} — {LABELS.get(c,"Bet365 · kaynak kolonu")}'

st.title('⚽ Bet365 Geçmiş Oran Eşleştirme')
st.caption('Yalnızca Football-data.co.uk tarihsel verisi · Bet365 oran kolonları · Android uyumlu web arayüzü')

with st.sidebar:
    st.header('Veri yönetimi')
    st.metric('Veri tabanındaki maç',f'{match_count():,}')
    lu=last_update()
    st.caption('Son kontrol: '+(lu['finished_at'][:19].replace('T',' ')+' UTC' if lu else 'Henüz yapılmadı'))
    if DB_PATH.exists():
        st.download_button('VERİ TABANINI YEDEKLE',DB_PATH.read_bytes(),file_name='odds_matcher.sqlite3',mime='application/vnd.sqlite3',use_container_width=True)
    st.divider()
    st.subheader('Football-data güncelle')
    selected_seasons=st.multiselect('Sezonlar',list(SEASONS),default=list(SEASONS))
    selected_leagues=st.multiselect('Ligler',list(LEAGUES),default=list(LEAGUES))
    if st.button('GÜNCELLE',type='primary',use_container_width=True):
        if not selected_seasons or not selected_leagues: st.warning('En az bir sezon ve lig seçmelisin.')
        else:
            bar=st.progress(0); status=st.empty()
            def progress(done,total,message):
                bar.progress(min(done/max(total,1),1.0)); status.write(message)
            with st.spinner('CSV dosyaları indiriliyor ve kayıtlar kontrol ediliyor...'):
                report=update_database(selected_seasons,selected_leagues,progress)
            st.success(f"Yeni: {report['added']} · Değişen: {report['updated']} · Aynı: {report['unchanged']} · Atlanan: {report['skipped']}")
            if report['errors']:
                st.warning('Bazı lig dosyaları alınamadı:')
                for e in report['errors']: st.write('• '+e)
            st.rerun()

matches=load_matches()
if not matches:
    st.info('Henüz veri yok. Sol menüden sezon ve ligleri seçip GÜNCELLE butonuna bas.')
    st.stop()

analysis_tab,backtest_tab,data_tab,about_tab=st.tabs(['🔎 Maç analizi','🧪 Geçmiş test','🗃️ Veri tabanı','ℹ️ Bilgi'])

with analysis_tab:
    st.subheader('Analiz edilecek maç')
    a,b,c=st.columns(3)
    home=a.text_input('Ev sahibi',placeholder='Örn. Arsenal')
    away=b.text_input('Deplasman',placeholder='Örn. Chelsea')
    match_day=c.date_input('Maç tarihi',value=date.today())
    st.markdown('#### Geçmiş maç havuzu')
    f1,f2,f3=st.columns(3)
    season_filter=f1.multiselect('Sezon',list(SEASONS),default=list(SEASONS),key='analysis_seasons')
    league_options=sorted({m['league_code'] for m in matches})
    league_filter=f2.multiselect('Lig',league_options,default=league_options,key='analysis_leagues')
    top_n=f3.selectbox('Gösterilecek benzer maç',[20,50,100,200,500],index=1)
    same_league=st.checkbox('Sadece seçilen maçın ligi (lig filtresinden tek lig seç)',value=False)
    role=st.selectbox('Takım rolü filtresi',['Filtre yok','Aynı ev sahibi takımı','Aynı deplasman takımı'])
    st.markdown('#### Bet365 oranları')
    st.caption('Sadece seçtiğin kolonlara oran gir. Girilen kolonlardan herhangi biri geçmiş maçta eksikse o maç eşleştirmeye alınmaz. Oranlar ondalık formatta ve 1.00’dan büyük olmalı.')
    odds_columns=find_odds_columns(matches)
    defaults=[x for x in ('B365H','B365D','B365A') if x in odds_columns]
    chosen=st.multiselect('Karşılaştırılacak tüm Bet365 market/kolonları',odds_columns,
        default=defaults,format_func=market_label)
    target_odds={}
    for start in range(0,len(chosen),3):
        cols=st.columns(3)
        for j,col in enumerate(chosen[start:start+3]):
            val=cols[j].number_input(market_label(col),min_value=0.0,value=0.0,step=0.01,format='%.2f',key='target_'+col)
            if val>1: target_odds[col]=val
    target_lines={}
    if any(x in chosen for x in ('B365AHH','B365AHA')):
        target_lines['AHh']=st.number_input('Asya handikap çizgisi (erken, AHh)',value=0.0,step=0.25,format='%.2f')
    if any(x in chosen for x in ('B365CAHH','B365CAHA')):
        target_lines['AHCh']=st.number_input('Asya handikap çizgisi (kapanış, AHCh)',value=0.0,step=0.25,format='%.2f')
    if st.button('GEÇMİŞ BENZER MAÇLARI BUL',type='primary',use_container_width=True):
        if not home.strip() or not away.strip(): st.error('Ev sahibi ve deplasman takımını yaz.')
        elif not target_odds: st.error('En az bir geçerli Bet365 oranı gir.')
        elif len(target_odds)!=len(chosen): st.error('Seçtiğin her kolon için oran gir veya boş bırakacağın kolonu seçimden çıkar.')
        elif same_league and len(league_filter)!=1: st.error('Aynı lig filtresi için Lig alanında tam bir lig seç.')
        else:
            filt_odds=dict(target_odds)
            filtered=[]
            for m in matches:
                if role=='Aynı ev sahibi takımı' and m.get('home_team','').casefold()!=home.casefold(): continue
                if role=='Aynı deplasman takımı' and m.get('away_team','').casefold()!=away.casefold(): continue
                filtered.append(m)
            results,error=match_history(filtered,filt_odds,top_n=top_n,seasons=season_filter,
                leagues=league_filter,same_league=league_filter[0] if same_league else None,
                before_date=str(match_day),required_values=target_lines)
            if error: st.warning(error)
            else:
                st.session_state['analysis_results']=results
                st.session_state['analysis_target']={'home':home,'away':away,'date':str(match_day),'odds':target_odds}
    if 'analysis_results' in st.session_state:
        results=st.session_state['analysis_results']; target=st.session_state['analysis_target']
        st.divider(); st.subheader(f"{target['home']} – {target['away']}")
        st.caption(f"Hedef tarih: {target['date']} · Benzer maç: {len(results)} · Mesafe: log-oran RMS")
        ah_line_key='AHCh' if any(x in chosen for x in ('B365CAHH','B365CAHA')) and not any(x in chosen for x in ('B365AHH','B365AHA')) else 'AHh'
        summary,market_table=summarize(results,handicap_line_key=ah_line_key)
        m1,m2,m3=st.columns(3)
        m1.metric('Eşleşen geçmiş maç',len(results))
        m2.metric('Skoru bulunan maç',summary.get('Skoru bulunan maç',0))
        m3.metric('Ortalama toplam gol',summary.get('Ortalama toplam gol','Veri yok'))
        st.markdown('#### En yakın geçmiş maçlar')
        st.dataframe(results.drop(columns=['_raw','match_key'],errors='ignore'),use_container_width=True,hide_index=True)
        st.markdown('#### Sonuç marketlerinin gerçekleşme oranları')
        st.caption('Her satır kendi geçerli örneklem sayısını gösterir. Yüzdeler geçmiş eşleşmelerin frekansıdır; gelecek maç olasılığı garantisi değildir.')
        if not market_table.empty: st.dataframe(market_table,use_container_width=True,hide_index=True)
        if summary:
            with st.expander('Skor, takım istatistikleri ve en sık skorlar'):
                st.json(summary)
        st.download_button('Analiz sonuçlarını CSV indir',results.drop(columns=['_raw'],errors='ignore').to_csv(index=False).encode('utf-8-sig'),
            file_name='bet365_benzer_maclar.csv',mime='text/csv',use_container_width=True)

with backtest_tab:
    st.subheader('Zaman sıralı geçmiş test')
    st.write('Her test maçında yalnızca daha önceki tarihli maçlar kullanılır. Hedef maçın kendi verisi ve sonraki maçlar benzer havuzuna alınmaz.')
    b1,b2,b3=st.columns(3)
    bt_seasons=b1.multiselect('Test sezonları',list(SEASONS),default=['2025/2026','2026/2027'],key='bt_seasons')
    bt_leagues=b2.multiselect('Test ligleri',sorted({m['league_code'] for m in matches}),default=sorted({m['league_code'] for m in matches}),key='bt_leagues')
    bt_n=b3.selectbox('Her maç için benzer sayısı',[20,50,100,200],index=1,key='bt_n')
    bt_min=st.number_input('Minimum geçmiş benzer maç sayısı',min_value=5,max_value=200,value=30,step=5)
    bt_cols=st.multiselect('Backtest oran kolonları',find_odds_columns(matches),default=[x for x in ('B365H','B365D','B365A') if x in find_odds_columns(matches)],format_func=market_label,key='bt_cols')
    st.caption('Backtestte oran kolonlarının hem test maçında hem de geçmiş maçlarda eksiksiz bulunması gerekir. Kaynak oranları Football-data erken alınmış/kapanış kolonlarıdır; manuel canlı oranla aynı zaman damgasını temsil etmez.')
    if st.button('BACKTEST ÇALIŞTIR',type='primary',use_container_width=True):
        if not bt_cols: st.error('En az bir Bet365 kolon seç.')
        else:
            with st.spinner('Zaman sıralı test çalışıyor...'):
                report=backtest(matches,bt_cols,min_history=int(bt_min),top_n=int(bt_n),seasons=bt_seasons,leagues=bt_leagues)
            st.session_state['backtest_report']=report
    if 'backtest_report' in st.session_state:
        report=st.session_state['backtest_report']
        if report.empty: st.warning('Seçimlere uygun, yeterli geçmiş örneklemli test maçı bulunamadı.')
        else:
            hit_rate=100*report['Tahmin isabetli'].astype(bool).mean()
            bm1,bm2=st.columns(2)
            bm1.metric('Test edilen maç',len(report))
            bm2.metric('En yüksek frekans seçiminin isabeti',f'{hit_rate:.1f}%')
            st.dataframe(report,use_container_width=True,hide_index=True)
            st.download_button('Backtest CSV indir',report.to_csv(index=False).encode('utf-8-sig'),
                file_name='bet365_backtest.csv',mime='text/csv',use_container_width=True)

with data_tab:
    st.subheader('Veri tabanı')
    st.write(f'Toplam kayıt: **{len(matches):,}**')
    df=pd.DataFrame([{'Sezon':m['season'],'Lig':m['league_code'],'Tarih':m['match_date'],
        'Ev sahibi':m['home_team'],'Deplasman':m['away_team'],
        'MS':f"{m['raw'].get('FTHG','')}-{m['raw'].get('FTAG','')}",
        'Bet365 MS1':m['raw'].get('B365H'),'Bet365 MSX':m['raw'].get('B365D'),
        'Bet365 MS2':m['raw'].get('B365A')} for m in matches])
    st.dataframe(df.head(1000),use_container_width=True,hide_index=True)
    st.caption('Ham CSV satırındaki tüm kolonlar SQLite içinde saklanır; ekranda ilk 1.000 maç gösterilir.')
    if lu:=last_update():
        st.write({'Durum':lu['status'],'Yeni':lu['added'],'Güncellenen':lu['updated'],
                  'Atlanan':lu['skipped'],'Hatalar':lu['errors']})

with about_tab:
    st.subheader('Veri ve hesaplama kuralları')
    st.markdown('''
- Tarihsel veri kaynağı yalnızca [Football-data.co.uk](https://www.football-data.co.uk/).
- Oran şirketi yalnızca Bet365. `B365` ile başlayan kolonlar otomatik keşfedilir.
- Her girilen oran eşit ağırlıktadır. Mesafe: `sqrt(mean(log(geçmiş oran / hedef oran)^2))`.
- Girilen marketlerden biri geçmiş maçta eksikse o maç tamamen elenir; eksik değer doldurulmaz.
- `B365H/D/A` erken alınmış fiyatları, `B365CH/CD/CA` kapanış fiyatlarını temsil eder. Erken fiyatlar gerçek açılış oranı olarak adlandırılmaz.
- Sonuç yüzdeleri sadece ilgili sonucun gerçek verisi bulunan maçlar üzerinden hesaplanır; örneklem her satırda gösterilir.
- 1X2, çifte şans, toplam gol, KG, ilk yarı ve devre/maç sonucu gerçek skor kolonlarından hesaplanır. Şut, korner ve kart ortalamaları yalnızca kaynakta mevcutsa görünür.
- Asya handikap, doğru skor ve çizgiye bağlı marketlerin ayrıntılı settlement'i için kaynakta handikap çizgisi/market tanımı bulunmalıdır; bu sürüm çizgi uydurmaz.
- Backtest walk-forward mantığıyla yalnızca test maçından önceki tarihlerden eşleştirme yapar.

**Önemli:** Bu araç istatistiksel inceleme içindir, bahis önerisi veya kazanç garantisi vermez. Futbol verilerinde eksik/hatalı kayıt olabilir. Football-data'daki güncel oran kolonlarıyla kullanıcının anlık oranlarının zamanlaması birebir aynı olmayabilir.
''')

st.caption('Kaynak: Football-data.co.uk · Bu uygulama bağımsızdır; Bet365 veya Football-data ile bağlantılı değildir.')
