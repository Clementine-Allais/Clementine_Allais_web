from base import *
import igraph as ig
from collections import Counter,defaultdict
import networkx as nx
def graph(edges,nodes=None):
    if nodes is None:nodes=sorted(set(edges.i)|set(edges.j))
    index={v:i for i,v in enumerate(nodes)}
    g=ig.Graph(n=len(nodes),edges=list(zip(edges.i.map(index),edges.j.map(index))),directed=False)
    g.vs['name']=nodes;g.es['weight']=edges.w.to_list()
    assert g.is_simple() and edges.w.gt(0).all() and edges.i.lt(edges.j).all()
    return g
def build_occ():
    o=yearly();cr=pd.read_parquet(U/'tables/song_credit_audit_37307.parquet').set_index('track_id')
    a=cr.loc[o.track_id.unique()]
    roles={r.Index:{**dict.fromkeys(r.primary_refs,'primary'),**dict.fromkeys(r.featured_refs,'featured')} for r in a.itertuples()}
    for r in o.itertuples():
        p=roles[r.track_id]
        assert len(p)==r.k and p[r.i]==r.role_i and p[r.j]==r.role_j and r.k>1
    o['G1']=1.;o['G2']=1./(o.k-1)
    o['G3']=(o.role_i!=o.role_j).astype(float)
    o['G4_duo']=o.k.eq(2).astype(float)
    o['G4_lt10']=o.k.lt(10).astype(float)
    o['G4_bin']=1.
    o['G4_mass']=2./(o.k*(o.k-1))
    o['incertain']=o.credit_status.ne('disclosed') | o.step7_review_status.eq('needs_review')
    w=o.groupby('track_id').agg(t=('t','min'),k=('k','first'),liens=('i','size'),g2=('G2','sum'),masse=('G4_mass','sum'),pi=('G3','sum')).reset_index()
    w['k_admis']=w.track_id.map(a.source_performer_count-a.excluded_refs.str.len())
    w['attendus']=w.k*(w.k-1)//2
    w['manquants']=w.attendus-w.liens
    w['incident_g2']=(w.k_admis-1)/(w.k-1)
    assert w.liens.eq(w.k_admis*(w.k_admis-1)//2).all() and np.allclose(w.masse,w.liens/w.attendus)
    assert np.allclose(w.g2*2/w.k_admis,w.incident_g2)
    assert not o.duplicated(['track_id','i','j']).any()
    tab(w,'controle_titres','networks');par(o,'liens_titres','networks')
    return o
def edges(o,key):
    s=o[o[key].gt(0)]
    a=s.groupby(['i','j'],sort=True).agg(w=(key,'sum'),titres=('track_id','nunique'),premiere=('t','min'),derniere=('t','max'),reserves=('incertain','sum')).reset_index()
    if key=='G4_bin':a['w']=1.
    return a
def renumber(mem):
    groups=defaultdict(list)
    for i,c in enumerate(mem):groups[c].append(i)
    order=sorted(groups,key=lambda c:(-len(groups[c]),groups[c][0]))
    remap={x:i+1 for i,x in enumerate(order)}
    return np.array([remap[c] for c in mem],dtype=np.int32)
def disconnected(g,lab):
    p=np.arange(g.vcount())
    def root(i):
        while p[i]!=i:p[i]=p[p[i]];i=p[i]
        return i
    for i,j in g.get_edgelist():
        if lab[i]==lab[j]:p[root(i)]=root(j)
    z=defaultdict(set)
    for i,c in enumerate(lab):z[c].add(root(i))
    return sorted(int(c) for c in z if len(z[c])>1)
def similar(x,y):
    if len(x)<2:return (np.nan,np.nan)
    a=renumber(x)-1;b=renumber(y)-1
    if np.array_equal(a,b):return (1.,1.)
    return tuple(float(ig.compare_communities(a.tolist(),b.tolist(),method=m)) for m in ['adjusted_rand','nmi'])
def partition(g,seed,res=1.,leiden=False):
    ig.set_random_number_generator(random.Random(int(seed)))
    c=g.community_leiden(objective_function='modularity',weights='weight',resolution=res,n_iterations=5) if leiden else g.community_multilevel(weights='weight',resolution=res)
    return renumber(c.membership)
def ensemble(g,tag,n=10,res=1.,leiden=False,offset=0):
    members=[];rows=[]
    for r in range(n):
        seed=SEED+offset+r
        lab=partition(g,seed,res,leiden)
        q=g.modularity((lab-1).tolist(),weights='weight',resolution=res,directed=False)
        sizes=np.bincount(lab)[1:]
        bad=disconnected(g,lab)
        rows.append(dict(partition=tag,algorithme='Leiden' if leiden else 'Louvain',resolution=res,seed=seed,modularite=q,communautes=len(sizes),non_connexes=len(bad),ids_non_connexes='|'.join(map(str,bad)),tailles='|'.join(map(str,sizes))))
        members.append(lab)
    qmax=max(d['modularite'] for d in rows)
    b=next(i for i,d in enumerate(rows) if d['modularite']>=qmax-1e-12)
    for i,row in enumerate(rows):
        row.update(choisie=i==b)
        row['ari_choisie'],row['nmi_choisie']=similar(members[b],members[i])
    return members[b],rows,np.asarray(members)
def stability(labs):
    # Agrégation exacte des contingences pour tous les couples de graines.
    def entropy(q):
        p=q[q>0]/q.sum();return -(p*np.log(p)).sum()
    n=labs.shape[1];N=n*(n-1)/2
    out=[]
    for r,s in itertools.combinations(range(len(labs)),2):
        a,b=labs[r],labs[s]
        ab=np.bincount(a*(int(b.max())+1)+b)
        ha,hb,hab=[entropy(v) for v in [np.bincount(a),np.bincount(b),ab]]
        x,y,z=[(v*(v-1)).sum()/2 for v in [np.bincount(a),np.bincount(b),ab]]
        adj=x*y/N
        out.append(dict(seed1=SEED+r,seed2=SEED+s,ari=(z-adj)/(.5*(x+y)-adj) if .5*(x+y)>adj else 1,nmi=2*(ha+hb-hab)/(ha+hb) if ha+hb else 1))
    return pd.DataFrame(out)
def coclass(labs,nodes):
    n=len(nodes);h=np.zeros((n,n),dtype='uint8')
    for row in labs:
        for c in np.unique(row):
            ix=np.flatnonzero(row==c)
            h[np.ix_(ix,ix)]+=1
    i,j=np.where(np.triu(h,1)>0)
    par(pd.DataFrame(dict(i_index=i.astype(np.int16),j_index=j.astype(np.int16),sur_100=h[i,j])),'coappartenance_non_nulle','communities')
    tab(pd.DataFrame(dict(index=np.arange(n),ref=nodes)),'index_noeuds','communities')
def gini(v):
    v=np.sort(np.array(v,float));n=len(v)
    return float((2*np.arange(1,n+1)-n-1)@v/(n*v.sum())) if v.sum() else np.nan
def stats(g,lab):
    d=np.array(g.degree());st=np.array(g.strength(weights='weight'));comp=g.connected_components()
    sub=comp.giant();w=1./np.asarray(sub.es['weight']);paths=np.asarray(sub.distances(weights=w.tolist()))
    pathmean=paths.sum()/(len(paths)*(len(paths)-1))
    row=dict(noeuds=g.vcount(),noeuds_actifs=int((d>0).sum()),aretes=g.ecount(),isoles=int((d==0).sum()),composantes=len(comp),grande_composante=sub.vcount(),densite=g.density(),degre_moy=d.mean(),degre_median=np.median(d),force_moy=st.mean(),force_mediane=np.median(st),clustering=g.transitivity_avglocal_undirected(mode='zero'),transitivite=g.transitivity_undirected(mode='zero'),assortativite=g.assortativity_degree(directed=False),diametre_gc=sub.diameter(directed=False),chemin_moy_gc=sub.average_path_length(directed=False),diametre_inv_poids_gc=paths.max(),chemin_moy_inv_poids_gc=pathmean,gini_degre=gini(d),gini_force=gini(st),part_top1pct=np.sort(st)[-math.ceil(len(st)*.01):].sum()/st.sum(),communautes_actives=len(set(lab[d>0])),poids=sum(g.es['weight']))
    return row
def metrics(g,lab,names):
    d=np.array(g.degree());s=np.array(g.strength(weights='weight'));inv=(1./np.asarray(g.es['weight'])).tolist()
    a=pd.DataFrame(dict(ref=g.vs['name'],comm=lab,degre=d,force=s,composante=renumber(g.connected_components().membership),betweenness=g.betweenness(directed=False,weights=inv),harmonique=g.harmonic_centrality(weights=inv,normalized=True),pagerank=g.pagerank(directed=False,weights='weight'),clustering=g.transitivity_local_undirected(mode='zero'),coeur=g.coreness()))
    a['nom']=a.ref.map(names);a['partenaires']=a.degre
    part=[Counter() for x in d];din=np.zeros(len(d),int)
    for (i,j),w in zip(g.get_edgelist(),g.es['weight']):
        part[i][lab[j]]+=w;part[j][lab[i]]+=w
        if lab[i]==lab[j]:din[i]+=1;din[j]+=1
    a['degre_interne']=din;a['degre_externe']=d-din
    a['force_interne']=[p[c] for p,c in zip(part,lab)];a['force_externe']=(a.force-a.force_interne).clip(lower=0)
    a['participation']=[max(0.,1-sum((v/t)**2 for v in p.values())) if t>0 else np.nan for p,t in zip(part,s)]
    for col in ['degre','force','betweenness','harmonique','pagerank','clustering','coeur','participation']:
        a['rang_'+col]=a[col].rank(method='min',ascending=False).astype('Int64')
    a['pont']=np.sqrt(a.rang_betweenness*a.rang_participation)
    a['rang_pont']=a.pont.rank(method='min').astype('Int64')
    return a
def export(key,met,a):
    h=nx.Graph(graph=key)
    for r in met.itertuples():
        h.add_node(r.ref,label=r.nom,community=f'C{r.comm:02}' if r.degre else 'indisponible',degree=r.degre,strength=float(r.force),betweenness=r.betweenness,pagerank=r.pagerank,active=bool(r.degre))
        if r.degre:h.nodes[r.ref]['participation']=float(r.participation)
    for r in a.itertuples():h.add_edge(r.i,r.j,weight=r.w,n_songs=r.titres,first_year=r.premiere,last_year=r.derniere,flagged=r.reserves)
    nx.write_graphml(h,X/'networks'/f'{key}.graphml',prettyprint=False)
    nx.write_gexf(h,X/'networks'/f'{key}.gexf',prettyprint=False)
def communities(met,a,o):
    names=references();s=src('solo_index')
    t=pd.concat([o[['track_id','t',k]].rename(columns={k:'ref'}) for k in ['i','j']]).drop_duplicates()
    t=t.merge(met[['ref','comm']],on='ref')
    solo=s.merge(met[['ref','comm']],on='ref')
    idx=met.set_index('ref').comm
    a=a.assign(ci=a.i.map(idx),cj=a.j.map(idx));out=[]
    for c,f in met.groupby('comm'):
        inter=a[(a.ci==c)&(a.cj==c)];ext=a[(a.ci==c)^(a.cj==c)]
        b=t[t.comm==c];v=solo[solo.comm==c]
        den=2*inter.w.sum()+ext.w.sum()
        out.append(dict(id=f'C{c:02}',comm=c,noeuds=len(f),liens_internes=len(inter),liens_externes=len(ext),poids_interne=inter.w.sum(),poids_externe=ext.w.sum(),force_incidente=den,part_interne=2*inter.w.sum()/den,densite=2*len(inter)/(len(f)*(len(f)-1)) if len(f)>1 else np.nan,centraux=' | '.join(f.nsmallest(3,'rang_force').nom),intermediaires=' | '.join(f[f.degre_externe.gt(0)].nsmallest(3,'pont').nom),debut=b.t.min(),fin=b.t.max(),titres=b.track_id.nunique(),solos=len(v),artistes_solo=v.ref.nunique(),part_avec_solo=v.ref.nunique()/len(f),profils=len(v.drop_duplicates(['ref','annee']))))
    tab(out,'fiches','communities')
    a['c1']=np.minimum(a.ci,a.cj);a['c2']=np.maximum(a.ci,a.cj)
    tab(a.groupby(['c1','c2']).agg(aretes=('w','size'),poids=('w','sum')).reset_index(),'matrice_liens','communities')
def global_graphs():
    run('graphes')
    o=build_occ()
    nodes=sorted(set(o.i)|set(o.j));names=references()
    stats_rows=[];runs=[];variants=[];allmeta=[];allmem=[];stability_rows=[]
    for x,key in enumerate(['G2','G1','G3','G4_duo','G4_lt10','G4_bin','G4_mass']):
        a=edges(o,key);g=graph(a,nodes);lab,trial,labs=ensemble(g,key,100 if x==0 else 10,offset=1000*x)
        if x==0:
            baseline=lab
            assert np.array_equal(partition(g,SEED),labs[0])
            st=stability(labs);tab(st,'stabilite_4950','communities')
            assert np.allclose(similar(labs[0],labs[1]),st.loc[0,['ari','nmi']])
            coclass(labs,nodes)
            log('louvain100',Q=max(r['modularite'] for r in trial),communautes=lab.max(),ari=st.ari.mean())
        runs.extend(trial)
        for k,r in enumerate(trial):allmem.append(pd.DataFrame(dict(partition=key,seed=r['seed'],index=np.arange(len(nodes),dtype=np.int16),comm=labs[k])))
        ck=V/(key+'_met.parquet')
        if not ck.exists():metrics(g,lab,names).to_parquet(ck,index=False)
        meta=pd.read_parquet(ck)
        assert np.array_equal(meta.comm,lab)
        keep=meta.degre.gt(0).to_numpy();ari,nmi=similar(baseline[keep],lab[keep])
        stat=stats(g,lab)
        chosen=next(r for r in trial if r['choisie'])
        stats_rows.append(dict(graphe=key,**stat,seed=chosen['seed'],modularite=chosen['modularite'],communautes=chosen['communautes'],non_connexes=chosen['non_connexes'],ari_G2=ari,nmi_G2=nmi))
        stability_rows.append(dict(partition=key,n_comparables=keep.sum(),ari_G2=ari,nmi_G2=nmi))
        par(a,key+'_aretes','networks')
        allmeta.append(meta.assign(graphe=key))
        if x==0:
            tab(meta,'artistes_G2','networks');communities(meta,a,o)
            for u,res in enumerate([.5,.75,1.25,1.5,2.,1.]):
                leiden=u==5;tag='Leiden' if leiden else 'G2_r'+str(res)
                alt,trial2,members=ensemble(g,tag,10,res,leiden,11000+100*u)
                runs.extend(trial2)
                for k,r in enumerate(trial2):allmem.append(pd.DataFrame(dict(partition=tag,seed=r['seed'],index=np.arange(len(nodes),dtype=np.int16),comm=members[k])))
                ar,nm=similar(baseline,alt)
                stability_rows.append(dict(partition=tag,n_comparables=len(nodes),ari_G2=ar,nmi_G2=nm))
        export(key,meta,a)
        log('reseau',graphe=key,actifs=keep.sum(),aretes=len(a),comm=stat['communautes_actives'])
        tab(stats_rows,'comparaison_graphes')
    par(pd.concat(allmeta),'centralites','networks')
    par(pd.concat(allmem),'partitions_globales','communities')
    tab(runs,'initialisations','communities');tab(stability_rows,'comparaisons_partitions','communities')
    sel=pd.DataFrame(runs)
    tab(sel.groupby('partition').agg(n=('seed','size'),Q_min=('modularite','min'),Q_max=('modularite','max'),Q_moy=('modularite','mean'),ARI_moy=('ari_choisie','mean'),NMI_moy=('nmi_choisie','mean'),non_connexes_max=('non_connexes','max')).join(sel[sel.choisie].set_index('partition')[['seed','communautes','resolution','non_connexes']]).reset_index().merge(pd.DataFrame(stability_rows)),'stabilite')
    save(V/'global.ok',dict(utc=now()))
if __name__=='__main__':global_graphs()
