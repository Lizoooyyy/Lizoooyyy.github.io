"""Подготовка обезличенной таблицы признаков из исходного CSV."""
from pathlib import Path
import pandas as pd
import re,html
roles = {
'DA':r'аналитик[ -]+данных|data analyst',
'BA':r'бизнес[ -]*аналитик|business analyst',
'SA':r'системный аналитик|systems? analyst',
'PA':r'продуктовый аналитик|product analyst',
'BI':r'bi[ -]*аналитик|bi analyst|аналитик[ -]*bi',
'DE':r'data engineer|инженер данных',
'DS':r'data scientist|специалист по данным|дата[ -]саентист'}
names = """sql python excel pandas numpy scipy sklearn pytorch tensorflow 
spark pyspark hadoop airflow kafka docker linux git kubernetes etl dwh
postgresql mysql clickhouse oracle greenplum tableau datalens powerbi 
dax powerquery bpmn uml jira confluence rest soap json xml api 
matplotlib seaborn ml nlp llm abtest statistics 1с vba r 
superset grafana googleanalytics метрика dbt rstudio qlik""".split()
aliases = {s:s for s in names}
aliases.update(python='python|питон',excel='excel|эксель',postgresql='postgres(?:ql)?',
    powerbi=r'power\s*bi',powerquery=r'power\s*query',datalens=r'data\s*lens',
    sklearn=r'scikit[ -]learn|sklearn',qlik=r'qlik(?:view| sense)?',
    statistics=r'статистик[аиуеой]*|statistics',ml=r'ml|machine learning|машинн\w+ обучени\w+',
    abtest=r'[aа][/ -][bбв](?:[ -]тест\w*)?',googleanalytics='google analytics',
    rest='rest(?:ful)?',kubernetes='kubernetes|k8s',spark='(?:apache )?spark')
aliases['1с']='1[cс]'
patterns = {s:re.compile(r'(?<!\w)(?:'+p+r')(?!\w)',re.I) for s,p in aliases.items()}

def extract(text):
    text = re.sub(r'<[^>]*>', '', html.unescape(text)).casefold()
    return sorted(s for s,pattern in patterns.items()
                  if pattern.search(text))

def prepare(path):
    raw=pd.read_csv(path,encoding='utf-8-sig').drop_duplicates('id')
    rows=[]
    seen=set()
    for _,v in raw.sort_values(['published_at','id']).fillna('').iterrows():
        day=v.published_at[:10]
        if not '2026-05-18'<=day<='2026-06-07': continue
        match=[r for r,p in roles.items() if re.search(r'(?<!\w)(?:'+p+r')(?!\w)',v['sub-category'],re.I)]
        if len(match)!=1: continue
        text=v.skills_required+' '+v.job_duties
        key=' '.join(re.sub('<[^>]*>', '', text).casefold().split())
        if not key or key in seen: continue
        seen.add(key)
        week=1+int(day>='2026-05-25')+int(day>='2026-06-01')
        rows.append([v.id,day,week,match[0],' '.join(extract(text))])
    return pd.DataFrame(rows,columns=['id','date','week','role','skills']).sort_values('id')

if __name__=='__main__':
    df=prepare('hh.csv')
    print(pd.crosstab(df.role,df.week),len(df))
    df.to_csv('vacancies.csv',index=False)
