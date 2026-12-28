from collections import Counter
from pathlib import Path
import json
import pandas as pd

CATEGORIES = {'melhor_foto':'Prêmio National Geographic', 'melhor_casal':'Prêmio Casal que Sua Unido', 'melhor_legenda':'Prêmio Machado de Assis Fitness', 'mais_engracada':'Prêmio Vergonha Alheia'}
IMAGE_EXTENSIONS = {'.jpg','.jpeg','.png','.webp'}

def normalize_id(value):
    if isinstance(value,bool) or not isinstance(value,(str,int)) or not str(value).strip().isascii() or not str(value).strip().isdigit():
        raise ValueError(f'Identificador de foto inválido: {value!r}')
    return str(int(value)).zfill(4)

def fetch_votes(url,key):
    from supabase import create_client
    client = create_client(url,key)
    rows=[]; offset=0
    while True:
        batch=client.table('votos').select('eleitor,'+','.join(CATEGORIES)).order('eleitor').range(offset,offset+499).execute().data
        if not batch: break
        rows.extend(batch); offset+=len(batch)
    return rows

def count_votes(rows):
    counts={k:Counter() for k in CATEGORIES}; voters=set()
    for row in rows:
        voter=str(row.get('eleitor') or '').strip().casefold()
        if not voter or voter in voters: raise ValueError('Eleitor ausente ou duplicado na tabela de votos.')
        voters.add(voter)
        for k in CATEGORIES:
            vals=row.get(k)
            if isinstance(vals,str): vals=json.loads(vals)
            if not isinstance(vals,list): raise ValueError(f'Formato de votos inesperado em {k}.')
            ids={normalize_id(v) for v in vals}
            if not 1 <= len(ids) <= 5 or len(vals)>5: raise ValueError(f'Cédula inválida em {k}: esperado 1 a 5 votos.')
            counts[k].update(ids)
    return counts,len(voters)

def photo_results(rows, folder, index_path=None):
    counts,n=count_votes(rows); folder=Path(folder)
    index_path=Path(index_path) if index_path else folder.parent/'index.csv'
    index=pd.read_csv(index_path,dtype=str,keep_default_na=False,encoding='utf-8-sig')
    required={'index','filename','name','caption','url'}
    if not required.issubset(index.columns): raise ValueError('Colunas ausentes no index.csv: '+', '.join(sorted(required-set(index.columns))))
    index['photo_id']=index['index'].map(normalize_id)
    if index.photo_id.duplicated().any(): raise ValueError('IDs duplicados no index.csv.')
    index=index.set_index('photo_id')
    results={}
    for k,title in CATEGORIES.items():
        directory=folder/k
        if not directory.is_dir(): raise ValueError(f'Pasta de finalistas não encontrada: {directory}')
        candidates={}
        for path in sorted(directory.iterdir()):
            if not path.is_file() or path.suffix.lower() not in IMAGE_EXTENSIONS: continue
            ident=normalize_id(path.stem.split('_')[0])
            if ident in candidates: raise ValueError(f'ID duplicado na pasta {k}: {ident}')
            if ident not in index.index: raise ValueError(f'Foto {ident} de {k} ausente no index.csv.')
            candidates[ident]=path
        if not candidates: raise ValueError(f'Nenhuma foto finalista em {directory}')
        unknown=set(counts[k])-set(candidates)
        if unknown: raise ValueError(f'Votos em fotos fora da pasta {k}: {sorted(unknown)}. Confira se a pasta é a versão publicada.')
        records=[]
        for ident,path in candidates.items():
            row=index.loc[ident]; v=counts[k][ident]
            records.append(dict(photo_id=ident,name=row['name'],caption=row.caption,image=str(path),value=v,unit='votos',percent=100*v/n if n else 0))
        df=pd.DataFrame(records).sort_values(['value','photo_id'],ascending=[False,True]).reset_index(drop=True)
        df['rank']=df.value.rank(method='min',ascending=False).astype(int)
        df['winner']=(df['rank']==1)&(df.value>0); df['awarded']=df.winner
        results[title]=df
    return results,n
