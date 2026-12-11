"""Объём рынка любительских велогонок: факт по календарю → оценка с тремя сценариями."""
import sys,json,re; sys.path.insert(0,'src/case'); sys.dont_write_bytecode=True
import pandas as pd,numpy as np
exec(open('src/case/summary.py').read().split("with pd.ExcelWriter")[0])
L=L.copy(); MASS=r'велофестивал|велопарад|зсд|велопробег|промышленный велозаезд|велозаезд в честь|велофест|день строителя|детск|беговел|самокат|триатлон|дуатлон|акватлон|забег|полумарафон|мультиспорт|swimrun|трейл|ironstar|космический марафон|атомный марафон|просмотр круга|покатушк|катим в никуда'
L['mass']=L.title.str.contains(MASS,case=False,regex=True)
# RussiaRunning считает бег и вело вместе: берём только велодистанции
rr={}
for l in open('data/protocols/rr_catalog.jsonl'):
    e=json.loads(l); it=e.get('raceItems') or []; rr[e['code'].lower()]=(sum(x.get('participantsCount') or 0 for x in it if x.get('disciplineCode')=='cycling'),sum(x.get('participantsCount') or 0 for x in it))
def fix(x):
    m=re.search(r'russiarunning\.com/event/([^/?#]+)',str(x.url)); 
    if not m or m[1].lower() not in rr: return x.participants
    v=rr[m[1].lower()][0]; return v or np.nan
L['n']=L.apply(fix,axis=1); print('исправлено RR:',((L.n!=L.participants)&L.participants.notna()).sum())
L['cap']=L.region.isin(['Москва','Московская область','Санкт-Петербург','Ленинградская область'])

CAP2={"Москва":"Москва и область","Московская область":"Москва и область","Санкт-Петербург":"Петербург и область","Ленинградская область":"Петербург и область"}
L['g']=L.region.map(CAP2).fillna('Остальные регионы')
STOP=set('велогонка гонка веломарафон марафон этап кубок по на в и с г год 2025 2026 the race заезд групповая индивидуальная санкт петербурга петербург москва московский день велозаезд область'.split())
tok=lambda t:{w[:6] for w in re.findall(r'[a-zа-я]{3,}',str(t).lower().replace('ё','е')) if w not in STOP}
# Дополняем число участников из свежих протоколов
E=[]
for l in open('data/protocols/rr_catalog.jsonl'):
    e=json.loads(l); v=sum(x.get('participantsCount') or 0 for x in e.get('raceItems') or [] if x.get('disciplineCode')=='cycling')
    if v>=10: E.append((pd.Timestamp(e['beginDate'][:10]),tok(e['title']+' '+str(e.get('place'))),v,'rr'))
import os
if os.path.exists('result/starts_new.parquet'):
    S=pd.read_parquet('result/starts_new.parquet'); S=S[S.src!='rr']
    for (_,d,t),v in S.groupby(['ev','date','title']).key.nunique().items(): E.append((pd.Timestamp(d),tok(t),v,'prot'))
MON=dict(zip('января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split(),range(1,13)))
for l in open('data/protocols/fat.jsonl'):
    e=json.loads(l); m=re.match(r'(\d+) (\S+) (\d{4})',e.get('date') or ''); v=sum(n for k,n in e['races'].items() if k.endswith('|ok'))
    if m and v: E.append((pd.Timestamp(int(m[3]),MON[m[2]],int(m[1])),tok(e['title']),v,'fat'))
idx={}
for d,t,v,s_ in E: idx.setdefault(d,[]).append((t,v,s_))
def fill(x):
    t=tok(x.title)|tok(x.city); best=None
    for q,v,s_ in idx.get(pd.Timestamp(x.date.date()),[]):
        c=len((tok(x.title))&q); 
        if c>=min(2,len(tok(x.title)) or 9) and (best is None or c>best[0]): best=(c,v)
    return best[1] if best else np.nan
M=L[~L.mass].copy(); M['n']=M.n.where(M.n>0); miss=M.n.isna(); M.loc[miss,'n']=M[miss].apply(fill,axis=1); M['filled']=miss&M.n.notna()
# Повторы: один день, один регион, похожее название
M=M.sort_values(['date','n'],ascending=[True,False]); drop=[]
for _,h in M.groupby([M.date.dt.date,'g']):
    keep=[]
    for i,x in h.iterrows():
        a=tok(x.title)
        if any(a and b and (len(a&b)/min(len(a),len(b))>=.67) and (pd.isna(x.n) or x.n==n or len(a&b)>=2) for b,n in keep): drop.append(i)
        else: keep.append((a,x.n))
D=M.loc[drop]; M=M.drop(drop)
TIER=lambda n:0 if n<100 else 1 if n<300 else 2
FEE={'низ':(500,1000,2000),'середина':(800,1500,3000),'верх':(1200,2000,4500)}
def model(y):
    x=M[M.year==y]; out={'гонок':len(x),'с числом':int(x.n.notna().sum()),'факт стартов':int(x.n.sum())}
    for nm in FEE:
        st=mon=0; by={}
        for g,h in x.groupby('g'):
            k=h.n.dropna(); u=h.n.isna().sum(); q=k[k<300]  # большие гонки без протокола — редкость, пропуски считаем по обычным
            per={'низ':q.quantile(.25),'середина':q.median(),'верх':q.mean()}[nm]; mult=UNDER if (nm=='верх' and g=='Остальные регионы') else 1
            s0=k.sum()+u*per; sm=q.sum()+u*per; add=(mult-1)*sm; f=FEE[nm]
            by[g]=int(s0+add); st+=s0+add; mon+=sum(v*f[TIER(v)] for v in k)+(u*per+add)*f[0]
        out[nm]={'старты':int(st),'взносы_млн':round(mon/1e6,1),'по группам':by}
    return out
sm=r[(r.region=='Самарская область')&(r['уровень']!='официальные соревнования')&(r.year==2026)]; UNDER=len(sm)/max(1,(~sm['только_hub']).sum())
if __name__=='__main__':
    print('Самара: всего',len(sm),'видно на площадках',(~sm['только_hub']).sum(),'коэф',round(UNDER,2)); print('дополнено',M.groupby('year').filled.sum().to_dict(),'повторов',len(D))
    print(D.sample(min(25,len(D)),random_state=2)[['date','title','region','n']].to_string()); print(M[M.filled].sort_values('n',ascending=False).head(25)[['date','title','region','n']].to_string())
    for y in (2025,2026): print(y,json.dumps(model(y),ensure_ascii=False)); x=M[(M.year==y)&M.n.notna()]; print(x.groupby('g').n.agg(['size','sum','median']).to_string(), 'доля столиц',x[x.g!='Остальные регионы'].n.sum()/x.n.sum(),'≥300:',(x.n>=300).sum(),x[x.n>=300].n.sum()/x.n.sum())
