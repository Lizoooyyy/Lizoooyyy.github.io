"""Дополнительная сверка выгрузки со снимком GitHub. Нужен доступ к сети."""
from urllib.request import urlopen
from hashlib import sha1
from pathlib import Path
from io import BytesIO
from prepare import prepare
import pandas as pd

if __name__=='__main__':
    url='https://raw.githubusercontent.com/t-slava-pro/hh-job-market-analysis/main/data/hh_vacancies_v2.csv'
    with urlopen(url,timeout=90) as r:
        raw=r.read()
    sha=sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    if sha!='5de18b2249d249b58a62f212a63def170ada8b55':
        raise ValueError('Версия исходных данных изменилась. Сохраненный набор не перезаписан.')
    df=prepare(BytesIO(raw)).reset_index(drop=True)
    ref=pd.read_csv(Path(__file__).with_name('vacancies.csv')).fillna('')
    pd.testing.assert_frame_equal(df,ref)
    print('Все 1205 записей совпадают.')
