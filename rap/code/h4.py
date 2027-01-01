from stats import *
from scipy.spatial import cKDTree
def align(d,sample,suf=''):
    f=d.loc[sample].copy().reset_index(drop=True)
    f['B']=f['classe'+suf].eq('B').astype(int)
    return f
def models(f,scenario,suf='',full=True,y='cos',retain=False):
    results=[];weights=None
    for m in (range(6) if full else [2,5]):
        cov={'B':f.B.to_numpy()}
        if m>=2:cov.update(controls(f,suf=suf))
        if m==5:
            dist=distbin(f,suf)
            for k in ['2','4','5+','SEP']:cov['d_'+k]=(dist==k).to_numpy()
            v=f['communs'+suf];cov['un_voisin']=v.eq(1);cov['deux_a_quatre']=v.between(2,4);cov['cinq_plus']=v.ge(5);cov['jaccard']=f['jaccard'+suf]
        fe={0:'intercept',3:'a',4:'ay'}.get(m,'year')
        r=fit(f,cov,['B'],fe,y,suf=suf,retain=retain and m==2,scenario=scenario,modele='M'+str(m),n_B=int(f.B.sum()),n_C=int(len(f)-f.B.sum()))
        if retain and m==2:r,weights=r
        results.extend(r)
    return results,weights
def match(f):
    paired=[];bal=[];flow=[]
    for t,b in f.groupby('t'):
        names=list(controls(b,'past'));X=np.column_stack(list(controls(b,'past').values()))
        tr=np.flatnonzero(b.B.values);cc=np.flatnonzero(b.B.values==0)
        if not len(tr) or not len(cc):
            flow.append([t,len(tr),len(cc),0]);continue
        sd=X[cc].std(axis=0);sd[sd<1e-12]=1;Z=X/sd
        tree=cKDTree(Z[cc])
        # Choix déterministe à égalité de distance.
        count=0;selected=[];donors=[]
        for r in tr:
            ix=np.array(tree.query_ball_point(Z[r],r=1.),dtype=int)
            if not len(ix):continue
            dist=np.linalg.norm(Z[r]-Z[cc[ix]],axis=1)
            near=np.lexsort((cc[ix],dist))[:3]
            chosen=cc[ix[near]];k=len(chosen)
            count+=1;selected.append(r);donors.append(X[chosen].mean(axis=0))
            ident=b.index[r]
            paired.append((ident,ident,1.,0.))
            paired.extend((ident,b.index[c],1/k,float(dd)) for c,dd in zip(chosen,dist[near]))
        flow.append([t,len(tr),len(cc),count])
        for a,name in enumerate(names):
            bal.append(dict(t=t,variable=name,avant=(X[tr,a].mean()-X[cc,a].mean())/sd[a],apres=(X[selected,a].mean()-np.mean(donors,axis=0)[a])/sd[a] if selected else np.nan,nB=len(tr),n_retenus=count))
    pair=pd.DataFrame(paired,columns=['ensemble','ligne','poids','distance_appariement'])
    o=f.loc[pair.ligne].reset_index(drop=True)
    o=pd.concat([o,pair],axis=1)
    assert np.allclose(o.groupby(['ensemble','B']).poids.sum(),1)
    val,_=weighted_change(o,o.cos,o.B,o.poids)
    tab(pd.DataFrame(flow,columns=['t','n_B','n_C','apparies']),'H4_support')
    tab(bal,'H4_equilibre')
    par(o[['t','i','j','B','ensemble','ligne','poids','distance_appariement','cos']],'H4_voisins')
    sd=np.sqrt(np.average((o.cos-np.average(o.cos,weights=o.poids))**2,weights=o.poids))
    return dict(scenario='principal',modele='M6',terme='B',cible=True,**census(o),**val,n_B=o.B.sum(),n_C=o[o.B==0].ligne.nunique(),sd_y=sd,standardise=val['beta']/sd,statut='REALISEE',paire_annee_uniques=o.ligne.nunique())
def permutations(f,weights):
    # Rang aléatoire commun à toute la trajectoire, restriction aux strates admissibles de t.
    rng=np.random.default_rng(SEED+142)
    p=pq('artistes_annees')
    ids={a:i for i,a in enumerate(sorted(p.ref.unique()))}
    base=rng.random(len(ids));keys=rng.random((1000,len(ids)))
    null=np.zeros(1000);mix=[]
    for t,b in f.groupby('t'):
        a=pd.concat([b[[h,k,'degre_'+h,'activite_'+h]].set_axis(['ref','r','degre','act'],axis=1) for h,k in [('i','u'),('j','v')]]).drop_duplicates('r')
        a['degree_block']=np.digitize(a.degre,[3,10,30])
        a['prod_block']=np.digitize(a.act,[1,5,20,60])
        mat=np.load(V/'gram'/f'bge_{t}.npy')
        perm=np.tile(np.arange(len(mat)),(1000,1))
        mobile=0
        for _,q in a.groupby(['degree_block','prod_block']):
            if len(q)<2:continue
            mobile+=len(q);r=q.r.to_numpy();idx=q.ref.map(ids).to_numpy()
            perm[:,r[np.argsort(base[idx])]]=r[np.argsort(keys[:,idx],axis=1)]
        mix.append(dict(t=t,n=len(a),mobiles=mobile))
        x=b.u.to_numpy();y=b.v.to_numpy();w=weights[b.index]
        for j in range(0,1000,25):
            z=perm[j:j+25];null[j:j+25]+=mat[z[:,x],z[:,y]]@w
    actual=weights@f.cos.to_numpy()
    tab(pd.DataFrame(dict(permutation=np.arange(1000),beta=null)),'H4_permutations')
    tab(mix,'H4_mobilite_permutations')
    return dict(observe=actual,moyenne_nulle=null.mean(),p_bilaterale=(1+np.sum(abs(null)>=abs(actual)))/1001,q025=np.quantile(null,.025),q975=np.quantile(null,.975),p_hausse=(1+np.sum(null>=actual))/1001,permutations=1000)
def distance(d):
    d=d.copy()
    d['classe_voisins']=np.select([d.communs.isna(),d.communs.eq(0),d.communs.eq(1),d.communs.le(4),d.communs.le(9)],['ND','0','1','2-4','5-9'],default='10+')
    tab(descript(d,'dist_cat'),'distance_descriptif')
    tab(descript(d,'classe_voisins'),'voisins_descriptif')
    tab(descript(d,'classe'),'groupes_descriptif')
    out=[]
    for label,mask in [('classes',d.classe.isin(list('ABCD'))),('connexes',d.classe.isin(list('ABCD')) & d.dist_cat.ne('SEP'))]:
        f=d.loc[mask & ~d.signal_en_t].reset_index(drop=True)
        for tag,col,levs in [('distance','dist_cat',['1','2','4','5+','SEP']),('voisins','classe_voisins',['1','2-4','5-9','10+']),('jaccard','jaccard',[])]:
            v={tag+'_'+k:f[col]==k for k in levs if k in set(f[col])} if levs else {'jaccard':f.jaccard}
            out.extend(fit(f,{**v,**controls(f)},list(v),scenario=label,modele=tag))
    for k in ['2','3','4','5+','SEP']:
        f=align(d,d.h4&d.dist_cat.eq(k))
        if f.B.nunique()==2:
            out.extend(fit(f,dict(B=f.B,**controls(f)),['B'],scenario='distance_'+k,modele='B_C'))
        else:out.append(dict(scenario='distance_'+k,modele='B_C',terme='B',cible=True,statut='NON_ESTIMABLE',motif='Aucune variation de communauté',n=len(f)))
    dist=pd.DataFrame(out);dist['p_holm']=np.nan
    for _,q in dist[dist.cible].groupby(['modele','scenario']):
        if q.modele.iloc[0]!='B_C':dist.loc[q.index,'p_holm']=holm(q.p)
    m=dist.cible&dist.modele.eq('B_C')&dist.p.notna()
    dist.loc[m,'p_holm']=holm(dist.loc[m,'p'])
    tab(dist,'distance_modeles')
def main():
    run('H4')
    d=pq('paires_annees')
    f=align(d,d.h4)
    results,weights=models(f,'principal',retain=True)
    assert np.isclose(weights@f.cos,next(r['beta'] for r in results if r['modele']=='M2' and r['cible']))
    perm=permutations(f,weights);save(X/'tables/H4_permutation.json',perm)
    log('permutations',**perm)
    results.append(match(f))
    for scenario,mask,s in [('passe_seul',d.classe.isin(['B','C']),''),('connexes',d.h4&d.dist_cat.ne('SEP'),''),('mobile5',d.h4_5,'_5'),('m2',d.h4&d.n_i.ge(2)&d.n_j.ge(2),''),('m3',d.h4&d.n_i.ge(3)&d.n_j.ge(3),''),('m5',d.h4&d.n_i.ge(5)&d.n_j.ge(5),''),('dates_strictes',d.h4&d.date_ok_i.eq(1)&d.date_ok_j.eq(1),''),('fin_2023',d.h4&d.t.le(2023),'')]:
        sub=align(d,mask,s)
        z,_=models(sub,scenario,s,False)
        results.extend(z)
    est=pd.DataFrame(results);est['p_holm']=np.nan
    m=est.cible&est.scenario.eq('principal')
    est.loc[m,'p_holm']=holm(est.loc[m,'p'])
    tab(est,'H4_modeles');tab(est[est.cible],'H4_contrastes')
    distance(d)
    log('fin_H4',lignes=len(est),M2=perm['observe'])
if __name__=='__main__':main()
