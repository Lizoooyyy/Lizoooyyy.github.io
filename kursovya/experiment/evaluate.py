"""Проверка по отложенным данным и сценарии чувствительности."""
from career_rec import *
import numpy as np
from pathlib import Path
import json

def spans(tags):
    i=0
    while i<len(tags):
        if tags[i]=='O':
            i+=1
            continue
        j=i+1
        while j<len(tags) and tags[j]=='I':
            j+=1
        yield i,j
        i=j

def phrases(tokens, lex):
    i=0
    while i<len(tokens):
        for phrase in lex.get(tokens[i],[]):
            j=i+len(phrase)
            if tokens[i:j]==phrase:
                yield i,j
                i=j
                break
        else:
            i+=1

def score_spans():
    rows=[]
    for label in ('knowledge','skill'):
        lex={}
        for line in Path('train.json').read_text('utf8').splitlines():
            item=json.loads(line)
            t=tuple(s.casefold() for s in item['tokens'])
            for i,j in spans(item['tags_'+label]):
                lex.setdefault(t[i],set()).add(t[i:j])
        lex={s:sorted(v,key=len,reverse=True) for s,v in lex.items()}
        for line in Path('test.json').read_text('utf8').splitlines():
            item=json.loads(line)
            t=tuple(s.casefold() for s in item['tokens'])
            gold=set(spans(item['tags_'+label]))
            pred=set(phrases(t,lex))
            rows.append([item['idx'],item['source'],label,
                         len(pred&gold),len(pred-gold),len(gold-pred)])
    df=pd.DataFrame(rows,columns='id source label TP FP FN'.split())
    out=df.groupby(['id','source','label']).sum()
    out.to_csv('skillspan_counts.csv')
    return out

def extraction():
    if Path('train.json').exists() and Path('test.json').exists():
        score_spans()
    res=pd.read_csv('skillspan_counts.csv')
    print('Документов SkillSpan:',res.id.nunique())
    for col in ['label','source',None]:
        for label,z in (res.groupby(col) if col else [('all',res)]):
            t,p,n=z[['TP','FP','FN']].sum()
            print(label,t,p,n,round(t/(t+p),4),round(t/(t+n),4),
                  round(2*t/(2*t+p+n),4))

def evaluate():
    df=pd.read_csv('vacancies.csv').fillna('')
    train=df[df.week<3]
    test=df[df.week==3]
    model=fit(train)
    counts,vec,P,need,graph=model
    print(pd.crosstab(df.role,df.week))
    print('Дуги:',sum(map(len,graph.values())))
    shares=(counts+1)/(counts.sum()+len(counts))
    print(shares.assign(D=demand(counts)).round(5))
    pd.DataFrame(recommend(model,'sql python excel statistics pandas'.split(),
                 'DA',k=6)).to_csv('routes.csv',index=False)
    base=(.5,.35,.15,.1)
    scenarios=[('base',base,.6)]
    for i,(name,lo,hi) in enumerate([('alpha',.25,.75),('beta',0,.7),
                          ('gamma',0,.4),('lambda',0,.3)]):
        for val in (lo,hi):
            w=list(base)
            w[i]=val
            scenarios.append((name+str(val),tuple(w),.6))
    scenarios.extend([('rho0',base,0),('rho1',base,1)])
    cache={}
    def run(skills,start=None,w=base,rho=.6):
        key=(skills,start,w,rho)
        if key not in cache:
            cache[key]=recommend(model,skills.split(),start,w,rho)
        return cache[key]
    results=[]
    changes=[]
    for v in test.itertuples():
        s=v.skills
        if not run(s): continue
        for name,w in [('model',base),('cos',(1,0,0,0)),('D',(0,1,0,0)),
                       ('coverage',(0,0,1,0))]:
            rec=run(s,None,w)
            roles=[z['role'] for z in rec]
            results.append([v.id,v.role,name,*roles,int(v.role==roles[0]),
                            int(v.role in roles)])
        ref=run(s,v.role)
        for name,w,rho in scenarios:
            z=run(s,v.role,w,rho)
            changes.append([name,v.id,z[0]['role'],int(z[0]['role']!=ref[0]['role']),
                 int([a['role'] for a in z]!=[a['role'] for a in ref]),z[0]['steps']])
    out=pd.DataFrame(results,columns='id true method r1 r2 r3 hit1 hit3'.split())
    out.to_csv('holdout.csv',index=False)
    print(out.groupby('method')[['hit1','hit3']].agg(['size','sum','mean']))
    print(out.groupby(['method','true']).hit1.mean().groupby('method').mean())
    print(out[out.method=='model'].groupby('true').hit1.agg(['sum','size']))
    a=pd.DataFrame(changes,columns='mode id first diff1 diff3 steps'.split())
    b=a.groupby('mode',sort=False).agg({'diff1':'sum','diff3':'sum','steps':'mean','first':'nunique'})
    print(b)
    b.to_csv('sensitivity.csv')
    for t in [.3,.4,.5,.6]:
        g=fit(train,threshold=t)[-1]
        print(t,sum(map(len,g.values())),sum(len(shortest(g,a))-1 for a in g))
    print('Уникальные профили:',len(set((v.role,v.skills) for v in test.itertuples() if run(v.skills))))

def checks():
    g={'a':{'b':.9,'c':.2},'b':{},'c':{'b':.3},'d':{}}
    paths=shortest(g,'a')
    assert paths['b']==(.5,('a','c','b')) and 'd' not in paths
    data=pd.read_csv('vacancies.csv').fillna('')
    model=fit(data[data.week<3])
    model[-1]['DA']={}
    assert not recommend(model,['sql'],'DA')
    assert not recommend(model,[])
    assert recommend(model,['sql'])[0]['steps'] is None
    print('Тесты пройдены')

if __name__=='__main__':
    checks()
    extraction()
    evaluate()
