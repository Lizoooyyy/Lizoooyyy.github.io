from evaluate import *
from prepare import patterns
import re
def run_extra():
    rows=[]
    for label in ('knowledge','skill'):
        lex={}
        for line in Path('train.json').read_text('utf8').splitlines():
            item=json.loads(line)
            t=tuple(s.casefold() for s in item['tokens'])
            for i,j in spans(item['tags_'+label]):
                lex.setdefault(t[i],set()).add(t[i:j])
        lex={s:sorted(v,key=len,reverse=True) for s,v in lex.items()}
        total,correct=Counter(),Counter()
        for line in Path('train.json').read_text('utf8').splitlines():
            item=json.loads(line)
            t=tuple(s.casefold() for s in item['tokens'])
            gold=set(spans(item['tags_'+label]))
            for i,j in phrases(t,lex):
                total[t[i:j]]+=1
                correct[t[i:j]]+=int((i,j) in gold)
        lex={s:[p for p in v if correct[p]*2>=total[p]] for s,v in lex.items()}
        for line in Path('test.json').read_text('utf8').splitlines():
            item=json.loads(line)
            t=tuple(s.casefold() for s in item['tokens'])
            gold=set(spans(item['tags_'+label]))
            pred=set(phrases(t,lex))
            rows.append([item['idx'],label,len(pred&gold),len(pred-gold),len(gold-pred)])
            if label=='knowledge':
                s=' '.join(t)
                ref={(len(' '.join(t[:i]))+int(i>0),len(' '.join(t[:j]))) for i,j in gold}
                hits={m.span() for pat in patterns.values() for m in pat.finditer(s)}
                rows.append([item['idx'],'local56',len(hits&ref),len(hits-ref),len(ref-hits)])
    df=pd.DataFrame(rows,columns='id label TP FP FN'.split())
    df.groupby(['id','label']).sum().to_csv('extra_counts.csv')
def extra():
    if Path('train.json').exists() and Path('test.json').exists():
        run_extra()
    tab=pd.read_csv('extra_counts.csv')
    for k in ['knowledge','skill','local56','both']:
        view=tab[tab.label!='local56'] if k=='both' else tab[tab.label==k]
        t,p,n=view[['TP','FP','FN']].sum()
        print(k,t,p,n,round(t/(t+p),4),round(t/(t+n),4),round(2*t/(2*t+p+n),4))
if __name__=='__main__': extra()
