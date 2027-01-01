from base import *
from scipy import sparse as sp,linalg
from scipy.stats import norm
def sums(a,x):
    return np.column_stack([np.bincount(a,weights=v,minlength=int(a.max())+1) for v in x.T])
class Dyads:
    def __init__(self,f):
        keys=list(sorted(set(f.i)|set(f.j)))
        ix={s:i for i,s in enumerate(keys)}
        a=f.i.map(ix).to_numpy();b=f.j.map(ix).to_numpy()
        if (a==b).any():raise ValueError('boucle')
        u=self.size=len(keys)
        self.ij,self.pair=np.unique(np.minimum(a,b)*u+np.maximum(a,b),return_inverse=True)
        self.a=self.ij//u;self.b=self.ij%u
    def var(self,s):
        x=np.asarray(s,float)
        if x.ndim==1:x=x[:,None]
        p=sums(self.pair,x)
        v=np.zeros((self.size,x.shape[1]))
        np.add.at(v,self.a,p);np.add.at(v,self.b,p)
        return (v*v).sum(axis=0)-(p*p).sum(axis=0)
def infer(beta,v):
    se=float(np.sqrt(v)) if np.isfinite(v) and v>0 else np.nan
    return dict(beta=beta,variance=v,se=se,bas=beta-1.959963984540054*se,haut=beta+1.959963984540054*se,p=2*norm.sf(abs(beta/se)) if se>0 else np.nan)
def holm(p):
    x=np.array(p,float);good=np.flatnonzero(np.isfinite(x));idx=good[np.argsort(x[good])]
    out=np.full(len(x),np.nan)
    out[idx]=np.minimum(1,np.maximum.accumulate(x[idx]*np.arange(len(x),len(x)-len(idx),-1)))
    return out
def controls(f,mode='all',suf=''):
    c={}
    for col in ['activite','anciennete','degre']+([] if mode=='past' else ['n','mots']):
        a,b=[f[col+'_'+h+(suf if col=='degre' else '')].to_numpy(dtype=float) for h in 'ij']
        if col!='anciennete':a,b=np.log1p(a),np.log1p(b)
        c[col+'_moy']=(a+b)/2;c[col+'_ecart']=np.abs(a-b)
    return c
def census(f,suf='',dy=None):
    if dy is None:dy=Dyads(f)
    nc=0
    if 'comm_i'+suf in f:
        labels=pd.concat([f['comm_'+h+suf]+f.t*100000 for h in 'ij']).dropna()
        nc=labels.nunique()
    return dict(n=len(f),paires=len(dy.ij),artistes=dy.size,annees=f.t.nunique(),debut=f.t.min(),fin=f.t.max(),communautes_annees=nc)
def project(f,A,year,artist):
    if artist=='ay':
        out=A.copy();rank=0
        for t,ix in f.groupby('t',sort=False).indices.items():
            B,r=project(f.iloc[ix],A[ix],False,'a')
            out[ix]=B;rank+=r
        return out,rank
    if artist=='a':
        names={k:i for i,k in enumerate(sorted(set(f.i)|set(f.j)))}
        rows=np.arange(len(f))
        I=np.r_[rows,rows];J=np.r_[f.i.map(names),f.j.map(names)]
        if year:
            ti=pd.factorize(f.t)[0];I=np.r_[I,rows];J=np.r_[J,ti+len(names)]
        D=sp.csr_matrix((np.ones(len(I)),(I,J)))
        B,_,rank,_=linalg.lstsq((D.T@D).toarray(),D.T@A,cond=1e-11,lapack_driver='gelsy')
        res=A-D@B
        assert np.max(np.abs(D.T@res))<1e-5
        return res,rank
    if year:
        codes,levels=pd.factorize(f.t)
        mean=sums(codes,A)/np.bincount(codes)[:,None]
        return A-mean[codes],len(levels)
    return A-A.mean(axis=0),1
def fit(f,cov,targets,fe='year',y='cos',suf='',retain=False,**labels):
    yy=f[y].to_numpy(float)
    cols=list(cov);B=np.column_stack([np.asarray(x,float) for x in cov.values()])
    assert np.isfinite(B).all() and np.isfinite(yy).all()
    A,rank=project(f,np.column_stack([yy,B]),fe in ['year','a'],fe)
    z=A[:,0];D=A[:,1:]
    ix=[];deleted=[]
    for j,k in enumerate(cols):
        if np.linalg.norm(D[:,j])<1e-8:deleted.append(k)
        else:ix.append(j)
    X0=D[:,ix];G=X0.T@X0
    _,R,pivot=linalg.qr(G,pivoting=True)
    threshold=max(abs(np.diag(R)),default=1)*1e-11
    r=int((abs(np.diag(R))>threshold).sum())
    if r<len(ix):
        deleted.extend(cols[ix[j]] for j in pivot[r:]);ix=[ix[j] for j in sorted(pivot[:r])]
    X0=D[:,ix];G=X0.T@X0
    names=[cols[i] for i in ix];gi=np.linalg.inv(G)
    beta=gi@(X0.T@z)
    eps=z-X0@beta;loadings=X0@gi
    d=Dyads(f);vv=d.var(loadings*eps[:,None])
    v=census(f,suf,d)
    sd=yy.std(ddof=1)
    det=dict(**labels,**v,effets_fixes=fe,rang_effets=rank,rang_X=len(ix),termes_retires='|'.join(deleted),condition=float(np.linalg.cond(G)**.5) if len(ix) else np.nan,sd_y=sd,moy_y=yy.mean())
    out=[]
    for col in cols:
        j=names.index(col) if col in names else None
        result=infer(beta[j],vv[j]) if j is not None else infer(np.nan,np.nan)
        out.append(dict(**det,terme=col,cible=col in targets,**result,standardise=result['beta']/sd if sd else np.nan,statut='NON_ESTIMABLE' if j is None else ('REALISEE' if result['variance']>0 else 'REALISEE_AVEC_LIMITES')))
    if retain:return out,loadings[:,names.index(targets[0])]
    return out
def weighted_change(f,y,treated,w):
    y=np.asarray(y,dtype=float);tr=np.asarray(treated,dtype=bool);w=np.asarray(w,float)
    if not tr.any() or tr.all():raise ValueError('support')
    mt=np.average(y[tr],weights=w[tr]);mc=np.average(y[~tr],weights=w[~tr])
    score=w*np.where(tr,(y-mt)/w[tr].sum(),-(y-mc)/w[~tr].sum())
    var=Dyads(f).var(score)[0]
    return dict(moy_T=mt,moy_C=mc,**infer(mt-mc,var)),score
def distbin(f,suf=''):
    return f['dist_cat'+suf]
def descript(f,by,y='cos'):
    out=[]
    for cat,h in f.groupby(by,sort=False):
        a=h[y].values;d=Dyads(h)
        v=d.var((a-a.mean())/len(h))[0]
        out.append(dict(groupe=cat,**census(h,dy=d),**{k:x for k,x in summary(a).items() if k!='n'},**infer(a.mean(),v)))
    return pd.DataFrame(out)
