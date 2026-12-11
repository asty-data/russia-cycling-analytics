"""Рост, рынок, самарские гонщики, распределение по России → result/deep.json (без имён)."""
import sys,json,re; sys.dont_write_bytecode=True; sys.path.insert(0,'scripts')
import pandas as pd,numpy as np, deep_market as M
pd.set_option('display.width',230,'display.max_colwidth',70)
MSK='Москва и Московская область'; SPB='Санкт-Петербург и Ленинградская область'; SAM='Самарская область'; D={}
# ---------- 1. рост: одни и те же гонки 2023–2026, записей в протоколе (для «Трёх гор», Сириуса и Муста-Тунтури — заявлено на велодистанции)
Y=[2023,2024,2025,2026]
A={'Москва и область':{'Садовое кольцо':(1530,1935,2588,2561),'Крылатские холмы':(178,242,357,445),'Granfondo Волоколамск':(1009,1048,980,1219),'Granfondo Руза':(834,817,707,674)},
 'Петербург и область':{'Петяярви':(401,424,465,560),'Ореховый':(540,584,621,591),'Токсовский':(537,502,501,486),'Лемболовский':(495,503,583,531),'Коскиярви':(382,403,407,328)},
 'Остальные регионы':{'Три горы, весна (Сочи)':(891,1052,1604,1427),'Сириус Автодром':(351,329,272,331),'Муста-Тунтури (Мурманская)':(172,186,135,159),'Царь Грейдер (Новгородская)':(69,161,336,368)}}  # 2023–2025 в архиве есть только финишировавшие, поэтому и 2026 — финишировавшие
d=pd.read_csv('data/races_all.csv'); d=d[d.is_race&(d.n>0)&d.year.isin(Y)&~d.url.astype(str).str.contains('russiarunning|sportident')].copy()
def ser(t):
    t=re.sub(r'20\d\d|«|»|"|\(|\)|[.,:#№|–—/-]',' ',t.lower().replace('ё','е')); t=re.sub(r'\b[ivx]+\b|\b\d+(-?й|-?я|-?ый|-?ой)?\b',' ',t)
    return ' '.join(re.sub(r'\b(этап|гонка|велогонка|веломарафон|марафон|традиционн\w+|открыт\w+|кубок|чемпионат|первенство|янв\w+|фев\w+|март\w*|апр\w+|ма[йя]|июн\w|июл\w|авг\w+|сен\w+|окт\w+|ноя\w+|дек\w+)\b',' ',t).split())
d['s']=d.title.map(ser); d=d[(d.s!='')&~d.region.astype(str).str.contains('Моск|Петерб|Ленингр')&~d.s.str.contains('трековому|царь')]
k=d.pivot_table(index=['region','s'],columns='year',values='n',aggfunc='mean')[Y].dropna()
for (rg,s),v in k.iterrows(): A['Остальные регионы'][f'{s} ({rg})']=tuple(float(x) for x in v)
G={}
for g,x in A.items():
    t=pd.DataFrame(x,index=Y).T; rt=(t[2026]/t[2023]-1); G[g]=dict(series={a:[round(q) for q in b] for a,b in x.items()},n=len(t),sum=[round(v) for v in t.sum()],growth=float(t[2026].sum()/t[2023].sum()-1),median=float(rt.median()),up=int((rt>.1).sum()),down=int((rt<-.1).sum()))
    print(g,{a:b for a,b in G[g].items() if a!='series'}); print(t.assign(r=(rt*100).round()).round().to_string())
allr=pd.concat([pd.DataFrame(x,index=Y).T for x in A.values()]); D['median_all']=float((allr[2026]/allr[2023]-1).median()); dl=(allr[2026]-allr[2023]).sort_values(ascending=False); G['total']=dict(n=len(allr),sum=[round(v) for v in allr.sum()],gain=round(dl.sum()),top4=dl.head(4).round().to_dict(),rest=[round(v) for v in allr.drop(dl.index[:4]).sum()],top=[round(v) for v in allr.loc[dl.index[:4]].sum()]); print(G['total']); D['growth']=G
# ---------- 2. рынок
D['market']={y:M.model(y) for y in (2025,2026)}; D['under']=M.UNDER
POP=M.POP.set_index('region').population; cp={'Москва и область':POP['Москва']+POP['Московская область'],'Петербург и область':POP['Санкт-Петербург']+POP['Ленинградская область']}; cp['Остальные регионы']=POP.sum()-sum(cp.values()); D['pop']={a:int(b) for a,b in cp.items()}
for nm in('низ','середина','верх'):
    b=D['market'][2026][nm]['по группам']; r_={g:b[g]/cp[g]*1000 for g in b}; D['market'][2026][nm]['на 1000']=r_; print(nm,D['market'][2026][nm])
b=D['market'][2026]['середина']['по группам']; capr=(b['Москва и область']+b['Петербург и область'])/(cp['Москва и область']+cp['Петербург и область'])
x=M.M[(M.M.year==2026)&(M.M.g=='Остальные регионы')&M.M.region.notna()].copy(); q=x[x.n<300].n.median(); x['e']=x.n.fillna(q); e=x.groupby('region').e.sum(); e=pd.DataFrame({'e':e,'pop':[M.pop_of(i) for i in e.index]}); e=pd.concat([e,pd.DataFrame([dict(e=0,pop=POP[i]) for i in POP.index if i not in e.index and i not in M.CAP2])]).dropna(); e['r']=e.e/e['pop']*1000; p75=e.r.quantile(.75); reach=(np.maximum(e.r,p75)*e['pop']/1000).sum()
D['capacity']=dict(cap_rate=capr,p75=float(p75),median=float(e.r.median()),reach=float(reach+b['Москва и область']+b['Петербург и область']),top=float(capr*cp['Остальные регионы']/1+b['Москва и область']+b['Петербург и область']),now=D['market'][2026]['середина']['старты']); print(D['capacity']); print(e.sort_values('r',ascending=False).head(14).round(2).to_string())
# ---------- 3–4. протоколы
S=pd.read_parquet('result/starts_new.parquet'); S=S[S.year.between(2022,2026)&~S.kid&~S.dup&S.regR.notna()].copy()
D['base']=dict(starts=len(S),riders=int(S.key.nunique()),events=int(S.groupby(['ev','date']).ngroups),regions=int(S.regR.nunique()),home=int(S.homeR.notna().sum()),src=S.src.value_counts().to_dict(),years=S.year.value_counts().sort_index().to_dict()); print(D['base'])
h=S[S.homeR.notna()]; py=h.groupby(['key','year']).size(); D['freq']={y:dict(people=int((py.xs(y,level=1)).size),mean=float(py.xs(y,level=1).mean()),one=float((py.xs(y,level=1)==1).mean()),two=float((py.xs(y,level=1)==2).mean()),more=float((py.xs(y,level=1)>=3).mean())) for y in range(2022,2027)}; print(D['freq'])
aw=h.homeR!=h.regR; D['away']=dict(all=float(aw.mean()),by_year=aw.groupby(h.year).mean().round(3).to_dict(),people=float(aw.groupby(h.key).any().mean())); print(D['away'])
H=h.groupby('homeR').agg(people=('key','nunique'),starts=('key','size')); H['away']=aw.groupby(h.homeR).mean(); H['mlnpop']=[sum(POP.get(a,0) for a,c in {'Москва':MSK,'Московская область':MSK,'Санкт-Петербург':SPB,'Ленинградская область':SPB}.items() if c==i)/1e6 or (M.pop_of(i) or np.nan)/1e6 for i in H.index]; H['per100k']=H.people/H.mlnpop/10; print(H.sort_values('people',ascending=False).head(25).round(2).to_string())
D['homes']=[dict(region=i,**{a:(None if pd.isna(b) else round(float(b),3)) for a,b in v.items()}) for i,v in H.sort_values('people',ascending=False).iterrows()]
F=h.groupby(['key']).size().sort_values(ascending=False); D['top10share']=float(F.head(len(F)//10).sum()/F.sum()); print('10% гонщиков делают',D['top10share'])
z=h[h.homeR==SAM]; o=z[z.regR!=SAM].copy(); o['rel']=o.place/o.field
eb=o.race.fillna('').str.contains('e-?bike',case=False); pod=o[(o.place<=3)&~eb&(o.field>=10)]; t10=o[(o.place<=10)&~eb&(o.field>=30)]
D['samara']=dict(people=int(z.key.nunique()),starts=len(z),away_people=int(o.key.nunique()),away_starts=len(o),away_events=int(o.groupby(['title']).ngroups),by_region=[dict(region=i,people=int(v.key.nunique()),starts=len(v)) for i,v in sorted(o.groupby('regR'),key=lambda t:-t[1].key.nunique())],by_year={int(y):int(v.key.nunique()) for y,v in o.groupby('year')},podium=len(pod),podium_people=int(pod.key.nunique()),top10=len(t10),top10_people=int(t10.key.nunique()),ranked=int((o.place.notna()&~eb&(o.field>=10)).sum()),median_rel=float(o[~eb&(o.field>=10)].rel.median()),
 events=[dict(title=t,date=d_,region=r_,n=int(v.key.nunique()),best=None if v.place.isna().all() else int(v.place.min()),field=None if v.place.isna().all() else int(v.loc[v.place.idxmin(),'field']),rel=None if v.rel.isna().all() else round(float(v.rel.median()),2)) for (d_,t,r_),v in o.groupby(['date','title','regR'])])
r3=z[z.year>=2024]; D['samara'].update(share=float(o[o.year>=2024].key.nunique()/r3.key.nunique()),share_n=int(r3.key.nunique()),share_away=int(o[o.year>=2024].key.nunique()),home_seen=len(set(o.key)&set(S[S.regR==SAM].key)),off=(lambda q:dict(ranked=int((q.place.notna()&(q.field>=10)).sum()),podium=int(((q.place<=3)&(q.field>=10)).sum()),podium_people=int(q[(q.place<=3)&(q.field>=10)].key.nunique()),top10=int(((q.place<=10)&(q.field>=30)).sum()),top10_people=int(q[(q.place<=10)&(q.field>=30)].key.nunique()),median=float(q[q.field>=10].rel.median()),half=float((q[q.field>=10].rel.dropna()<=.5).mean())))(o[~eb&o.src.isin(['rz','rr'])]),home_events=int(S[S.regR==SAM].groupby(['ev','date']).ngroups))
print({a:b for a,b in D['samara'].items() if a!='events'}); print(pd.DataFrame(D['samara']['events']).sort_values('n',ascending=False).head(50).to_string()); print(pod[['src','date','title','race','sex','place','field']].to_string())
q=o.assign(t=o.title.str.lower().str.replace(r'\W+',' ',regex=True)); C={'Tour de Tatarstan (Альметьевск)':'tatneft|tour de tatarstan','Gran Fondo Казань':'fondo.*казан|казан.*fondo|granfondo.*kazan|kazan','«Три горы» и Сириус (Сочи)':'три горы|3 горы|сириус|сочи|sochi|автодром|laura','«Садовое кольцо» (Москва)':'садовое','«Евразия» (Екатеринбург)':'евраз|eurasia'}
D['samara']['series']=[dict(name=n,people=int(q[q.t.str.contains(c)].key.nunique()),starts=int(q.t.str.contains(c).sum())) for n,c in C.items()]; print(D['samara']['series'],D['samara']['off']); print(q[q.regR=='Республика Татарстан'].groupby(['date','title']).key.nunique().to_string()); print(q[~q.t.str.contains('|'.join(C.values()))&(q.regR!='Республика Татарстан')].groupby(['regR','title']).key.nunique().sort_values(ascending=False).head(12).to_string())
D['travel']=[dict(home=a,region=b,starts=len(v),riders=int(v.key.nunique())) for (a,b),v in h.groupby(['homeR','regR'])]
D['tin']=[dict(region=r,starts=len(v),events=int(v.groupby(['ev','date']).ngroups),away_share=float((v.homeR!=r).mean())) for r,v in h.groupby('regR')]
tt=S[S.title.str.contains('tatarstan',case=False)]; t25=tt[tt.year==2025]; D['samara']['tdt']=dict(years={int(y):[int(v.key.nunique()),int(v[v.homeR==SAM].key.nunique())] for y,v in tt.groupby('year')},home25=t25.homeR.value_counts().head(8).to_dict(),known25=int(t25.homeR.notna().sum())); print(D['samara']['tdt'])
json.dump(D,open('result/deep.json','w'),ensure_ascii=False,default=float)
