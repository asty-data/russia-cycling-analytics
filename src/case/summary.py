"""Итоговые таблицы по result/calendar.parquet. Соцсети в счёт гонок не входят."""
import sys; sys.path.insert(0,'src')
import pandas as pd
from deep.regions_profile import fed_of,POP
import re
def key(x): return re.sub(r'республика|область|край|автономный округ|[^а-яё]',' ',str(x).lower()).split()[:1]
def pop_of(x):  # в репо pop_of сравнивает первые 12 букв и путает республики
    m=POP[POP.region==x]
    if not len(m): m=POP[[key(v)==key(x) and bool(key(x)) for v in POP.region]]
    return int(m.population.iloc[0]) if len(m)==1 else None
OFF=r'чемпионат|первенств|кубок рос|всероссийск|межрегиональн|международные соревн|соревнования самарской|соревнования по велоспорту|областные соревн|спорту глухих|спартакиад|универсиад|спорту лиц|триал'
HUB={'hub-data','telegram','vk'}
pd.set_option('display.width',220,'display.max_rows',200,'display.max_columns',30,'display.max_colwidth',70)
c=pd.read_parquet('result/calendar.parquet'); b=c[~c.social_only&c.kind.isin(['гонка','покатушка','бревет','фестиваль'])].copy()
b['округ']=b.region.map(fed_of); b['гревел']=(b.discipline=='гревел')|b.title.str.contains(r'гр[еэ]в[еэ]л|gravel|гравийн',case=False,regex=True)
b['гревел']&=~b.title.str.contains(r'циклокросс|треклокро|стритткросс|modder cx|херасик|рогейн|rogaine|кросс-кантри',case=False,regex=True)
b['уровень']=b.title.str.contains(OFF,case=False,regex=True).map({True:'официальные соревнования',False:'любительские и прочие'}).where(b.kind=='гонка','')
b['только_hub']=b.sources.map(lambda x:set(x.split(', '))<=HUB)
r=b[b.kind=='гонка']; L=r[(r['уровень']!='официальные соревнования')]
t=pd.DataFrame({'гонок 2025':r[r.year==2025].groupby('region').size(),'гонок 2026':r[r.year==2026].groupby('region').size(),
 'из них любительских 2026':L[L.year==2026].groupby('region').size(),'любительских 2026 без hub-data':L[(L.year==2026)&~L['только_hub']].groupby('region').size(),'гонок МТБ':r[r.discipline.str.lower()=='мтб'].groupby('region').size(),'гонок шоссе':r[r.discipline=='шоссе'].groupby('region').size(),'гонок гревел':r[r['гревел']].groupby('region').size(),
 'покатушек':b[b.kind=='покатушка'].groupby('region').size(),'бреветов':b[b.kind=='бревет'].groupby('region').size(),'месяцев с гонками 2026':r[r.year==2026].groupby('region').month.nunique()}).fillna(0).astype(int)
t.insert(0,'округ',t.index.map(fed_of)); t['население']=t.index.map(pop_of); t['любительских на 1 млн (без hub-data)']=(t['любительских 2026 без hub-data']/pd.to_numeric(t['население'])*1e6).round(1)
t=t.sort_values('гонок 2026',ascending=False); t.index.name='регион'
cal=b[['date','title','kind','discipline','уровень','city','region','округ','participants','sources','url']].sort_values('date'); cal['date']=cal.date.dt.date
cal.columns=['дата','событие','вид','дисциплина','уровень','город','регион','округ','участников','источники','ссылка']
with pd.ExcelWriter('result/Велогонки России 2025–2026.xlsx',engine='xlsxwriter',engine_kwargs={'options':{'strings_to_urls':False,'strings_to_formulas':False}}) as w:
    pd.DataFrame({'О данных':['Собрано 10.12.2026. Считаются события, найденные в открытых календарях, а не все проведённые в России.','Источники: сводный календарь на 13.11.2026 (включая старые записи RideHub), dodofo, MyFinish, results.zone, «Всем бревет», hub-data.','2025 и 2026 годы напрямую не сравнивать: у 2026 года больше источников.',f'Регион не определён у {r.region.isna().sum()} гонок из {len(r)}.','Уровень (официальные/любительские) определён по названию. Дни многодневок могут быть отдельными строками. hub-data подробно ведёт Самарскую область, поэтому для сравнения регионов есть столбец без него.','Посты Telegram и ВК в счёт гонок не входят. Возможны отдельные дубли.']}).to_excel(w,sheet_name='О данных',index=False)
    t.to_excel(w,sheet_name='Регионы'); cal.to_excel(w,sheet_name='Календарь',index=False)
    for n,f in (('Регионы',t.reset_index()),('Календарь',cal)):
        s=w.sheets[n]; s.freeze_panes(1,0); s.autofilter(0,0,len(f),f.shape[1]-1); s.set_column(0,f.shape[1]-1,16)
    w.sheets['Календарь'].set_column(1,1,55); w.sheets['Регионы'].set_column(0,0,32); w.sheets['О данных'].set_column(0,0,130)
if __name__=='__main__':
    print(len(r),r.year.value_counts().to_dict(),'без региона',r.region.isna().sum(),'регионов',r.region.nunique()); print('любит.',L.year.value_counts().to_dict(),'без региона 2026',L[L.year==2026].region.isna().sum())
    k=t.drop(columns=['месяцев с гонками 2026','гонок МТБ','гонок шоссе','бреветов']); k.columns=['окр','25','26','люб26','люб26безhub','грев','покат','нас','на1млн']
    print(k[k.нас.isna()]); print(k.sort_values('люб26безhub',ascending=False).head(15)); print(k[k.окр=='Приволжский'])
    Q=L[(L.year==2026)&~L['только_hub']&L.region.notna()]; z=Q.region.value_counts(); print('сумма',z.sum(),'топ4 МСК+СПб',z[['Москва','Московская область','Санкт-Петербург','Ленинградская область']].sum())
    print('округа',Q['округ'].value_counts().to_dict()); print('месяцы люб26',L[L.year==2026].groupby('month').size().to_dict())
    g=r[r['гревел']&(r.year==2026)]; print('гревел26',len(g),g.region.value_counts(dropna=False).to_dict())
    print(L[(L.year==2026)&(L['округ']=='Приволжский')].groupby('month').size().to_dict())
    print(L.sample(25,random_state=3)[['date','title','region']].to_string())
