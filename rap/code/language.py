from base import *
from collections import Counter
import scipy.sparse as sp
import re,unicodedata,gc
sys.path.insert(0,str(F/'code'))
from historical_text_preparation import clean_lyrics,text_hash,WORD
FUNCTION=set("le la les un une des de du à au aux et ou mais donc car ni si que qui quand où comme pour par sur sous sans avec dans entre vers en je tu il elle on nous vous ils elles ce ces cet cette mon ma mes ton ta tes son sa ses notre nos votre vos leur leurs me te se lui moi toi ne pas plus tout tous à ça qu y".split())
MEAS=['bge','mots','caracteres','mattr','fonction','repetition','longueur']
def stable(z):
    norms=np.linalg.norm(z,axis=1)
    assert np.isfinite(norms).all() and (norms>0).all()
    return z/norms[:,None]
def rows():
    return src('solo_index').sort_values(['annee','ref','row_index']).reset_index(drop=True)
def grams(words,kind):
    if kind=='mots':return Counter(itertools.chain(words,(a+' '+b for a,b in zip(words,words[1:]))))
    s=' '.join(words)
    return Counter(s[i:i+n] for n in range(3,6) for i in range(len(s)-n+1))
def mattr(words):
    w=min(50,len(words))
    h=Counter(words[:w]);z=len(h)
    for i in range(w,len(words)):
        a=words[i-w];h[a]-=1
        if not h[a]:del h[a]
        h[words[i]]+=1;z+=len(h)
    return z/w/(len(words)-w+1)
def texts(k):
    corpus=pd.read_parquet(CORPUS,columns=['track_id','lyrics_raw']).set_index('track_id')
    words=[];styles=[]
    for r in k.itertuples():
        txt=clean_lyrics(corpus.at[r.track_id,'lyrics_raw'])['lyrics_embedding']
        assert text_hash(txt)==r.prepared_text_sha256
        w=WORD.findall(txt.lower().replace('’',"'"))
        lines=[l for l in txt.splitlines() if WORD.search(l)]
        assert w and lines
        words.append(w)
        b=list(zip(w,w[1:]))
        styles.append((r.track_id,len(w),len(lines),mattr(w),sum(x in FUNCTION for x in w)/len(w),1-len(set(b))/len(b) if b else np.nan,len(w)/len(lines)))
    sty=pd.DataFrame(styles,columns=['track_id','mots','lignes','mattr','fonction','repetition','longueur'])
    return words,sty
def bow(kind,words,group):
    # Le lexique temporaire n'est jamais sérialisé. Les identifiants sont attribués en ordre chronologique.
    cache=V/(kind+'.npz')
    if cache.exists():return sp.load_npz(cache)
    import array
    d={};ix=array.array('i');vals=array.array('i');ptr=[0]
    for indices in group:
        h=Counter()
        for row in indices:h.update(grams(words[row],kind))
        for term,n in h.items():
            ix.append(d.setdefault(term,len(d)));vals.append(n)
        ptr.append(len(ix))
    z=sp.csr_matrix((np.frombuffer(vals,dtype=np.int32),np.frombuffer(ix,dtype=np.int32),np.asarray(ptr)),shape=(len(group),len(d)))
    z.sort_indices()
    sp.save_npz(cache,z,compressed=False)
    log('vocabulaire_temporaire',type=kind,taille=z.shape[1],nnz=z.nnz)
    return z
def tfidf_counts(z,fit,types):
    df=np.bincount(z.indices[:z.indptr[fit]],minlength=z.shape[1])
    idf=np.where(df>=2,np.log((fit+1)/(df+1))+1,0.)
    types.append(int((df>=2).sum()))
    return idf
def space(z,ix,idf):
    m=z[ix].astype(float)
    m.data=(1+np.log(m.data))*idf[m.indices]
    m.eliminate_zeros()
    norm=np.sqrt(m.multiply(m).sum(axis=1).A1)
    m=sp.diags(1./np.where(norm==0,1,norm))@m
    v=(m@m.T).toarray()
    v[norm==0,:]=np.nan;v[:,norm==0]=np.nan
    return np.clip(v,0,1)
def make():
    run('mesures')
    k=rows();group=k.groupby(['annee','ref'],sort=True)
    ids=[np.asarray(q) for q in group.indices.values()]
    p=group.agg(n=('ref','size'),mots=('word_count','sum'),part_fr=('part_fr_proxy','mean'),qualite_date=('date_stricte','mean')).reset_index()
    assert len(p)==3648 and all(k.at[ix[0],'ref']==r.ref and k.at[ix[0],'annee']==r.annee for r,ix in zip(p.itertuples(),ids))
    b=load(Y/'data/bge_complete.json');guard(MAT,b['sha_vectors']);guard(Y/'data/solo_index.parquet',b['sha_index'])
    vec=stable(np.load(MAT,allow_pickle=False)[k.row_index].astype('float64'))
    z=stable(np.vstack([vec[ix].mean(axis=0) for ix in ids]))
    np.save(V/'profile.npy',z,allow_pickle=False)
    vocab=[];by={int(t):h.index.to_numpy() for t,h in p.groupby('annee')}
    gramsdir=V/'gram';gramsdir.mkdir(exist_ok=True)
    for t,ix in by.items():
        np.save(gramsdir/f'bge_{t}.npy',np.clip(z[ix]@z[ix].T,-1,1))
    save(V/'bge_ready.json',dict(utc=now()))
    par(p,'artistes_annees')
    words,styles=texts(k)
    par(styles,'descripteurs_solo')
    counts=styles.assign(ref=k.ref,annee=k.annee).groupby(['annee','ref']).agg(mattr=('mattr','mean'),fonction=('fonction','mean'),repetition=('repetition','mean'),longueur=('longueur','mean'),lignes=('lignes','sum')).reset_index()
    assert counts[['annee','ref']].equals(p[['annee','ref']])
    par(counts,'style_annuel')
    for col in MEAS[3:]:
        for t,ix in by.items():
            y=counts[col].values[ix]
            np.save(gramsdir/f'{col}_{t}.npy',-np.abs(y[:,None]-y[None,:]))
    log('solo_style',n=len(k),profils=len(p))
    for kind in ['mots','caracteres']:
        z=bow(kind,words,ids)
        for t,ix in by.items():
            fit=int(ix[-1]+1);sizes=[]
            idf=tfidf_counts(z,fit,sizes)
            for u in [t,t+1,t+2,t+3]:
                if u not in by:continue
                filename=gramsdir/f'{kind}_{t}_{u}.npy'
                if not filename.exists():
                    m=space(z,by[u],idf)
                    np.save(filename,m)
                else:m=np.load(filename)
                vocab.append(dict(mesure=kind,apprentissage_fin=t,annee=u,documents=fit,termes=sizes[0],profils=len(m),vides=np.isnan(np.diag(m)).sum()))
            if t%5==0:log('idf',mesure=kind,fin=t,termes=sizes[0])
        del z;gc.collect()
        tab(vocab,'espaces_tfidf')
    save(V/'language.ok',dict(utc=now()))
if __name__=='__main__':make()
