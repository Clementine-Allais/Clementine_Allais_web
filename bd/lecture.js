'use strict';
(async()=>{
 const $=id=>document.getElementById(id);
 const newNode=(name,text,cls)=>{let n=document.createElement(name);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n};
 const str=v=>Array.isArray(v)?v.join(''):String(v||'');
 const id=new URL(location.href).searchParams.get('id');
 const row=JSON.parse($('index').textContent).find(r=>r[0]===id);
 const root=$('lecture');
 if(!row){root.textContent="Carnet introuvable. Utilisez la liste des carnets pour choisir un numéro.";return}
 const [key,title,description,section,files,file,number]=row;
 document.title=title+' · Projet BD';
 $('numero').textContent=('Carnet '+number)+' · '+section;
 $('titre').textContent=title;
 $('objet').textContent=description;
 
 const a=newNode('a','Télécharger le notebook','btn');a.href=file;a.download=file.split('/').pop();
 const b=newNode('button','Afficher tout le code','btn light');
 const c=newNode('a','Ouvrir sur GitHub');c.href='https://github.com/Clementine-Allais/Clementine_Allais_web/blob/main/bd/'+file;
 $('outils').append(a,b,c);
 let expanded=false;
 b.onclick=()=>{expanded=!expanded;root.querySelectorAll('details').forEach(d=>d.open=expanded);b.textContent=expanded?'Replier tout le code':'Afficher tout le code'};
 function formule(source){
  return source.replace(/\$\$[^$]+\$\$/g,'Prix en euros de 2025 = prix nominal × IPC de 2025 / IPC de l’année de vente')
    .replace(/\$([^$]+)\$/g,(_,s)=>s.replaceAll('\\text{Prix}','prix').replaceAll('\\text{Surface}','surface')
    .replaceAll('\\ln','ln').replaceAll('\\bar{E}','Ē').replaceAll('\\alpha','α').replaceAll('\\beta','β').replaceAll('\\chi','χ')
    .replaceAll('^2','²').replaceAll('{,}',',').replaceAll('\\,',' ').replaceAll('\\%','%'));
 }
 function prose(src,container){src=formule(src);
  for(const line of src.split('\n')){
   if(!line.trim()||line.trim()==='---'||line.startsWith('# '))continue;
   const node=newNode(line.startsWith('## ')?'h2':line.startsWith('### ')?'h3':'p');
   const parts=line.replace(/^#{2,5}\s*/,'').split(/(\*\*[^*]+\*\*|\x60[^\x60]+\x60)/g);
   for(const part of parts){
    if(part.startsWith('**'))node.append(newNode('strong',part.slice(2,-2)));
    else if(part.startsWith('\x60'))node.append(newNode('code',part.slice(1,-1)));
    else node.append(document.createTextNode(part));
   }
   container.append(node);
  }
 }
 function savedTable(html){
  const grid=new DOMParser().parseFromString(html,'text/html').querySelector('table');
  if(!grid)return null;
  const wrap=newNode('div',null,'scroll'),t=newNode('table');
  for(const tr of grid.rows){
   const line=newNode('tr');
   for(const cell of tr.cells)line.append(newNode(cell.tagName==='TH'?'th':'td',cell.textContent));
   t.append(line);
  }
  wrap.append(t);return wrap;
 }
 try{
  const result=await fetch(file);
  if(!result.ok)throw Error('Indisponible');
  const data=await result.json();
  const part=document.createDocumentFragment();
  const info=newNode('div',null,'note');
  info.append(newNode('strong','Fichiers requis pour réexécuter ce carnet. '),files+'. ');
  const guide=newNode('a','Données et carnets adaptés');guide.href='./#base';
  const edition=newNode('a','Télécharger ce carnet adapté');edition.href='diffusion/'+file;edition.download=file.split('/').pop();
  info.append('Les sorties ci-dessous proviennent des carnets de recherche. Pour utiliser les données publiques, choisissez la version adaptée. ',guide,' · ',edition);
  part.append(info);
  let num=0;
  data.cells.forEach(cell=>{
   const source=str(cell.source);
   if(cell.cell_type==='markdown'){prose(source,part);return}
   const details=newNode('details');details.id='cellule-'+(++num);details.open=!(cell.outputs||[]).length;
   details.append(newNode('summary','Code Python · cellule '+num),newNode('pre',source));
   part.append(details);
   for(const output of cell.outputs||[]){
    const data=output.data||{};
    if(data['image/png']){
     const image=newNode('img');image.src='data:image/png;base64,'+str(data['image/png']);image.alt='Graphique enregistré dans la cellule '+num;part.append(image);continue;
    }
    if(data['text/html']){const table=savedTable(str(data['text/html']));if(table){part.append(table);continue}}
    const value=str(output.text||data['text/plain']||output.traceback);
    if(value.trim())part.append(newNode('pre',value,'sortie'));
   }
  });
  root.replaceChildren(part);
  if(location.hash)$(location.hash.slice(1))?.scrollIntoView();
 }catch{root.textContent='La lecture en ligne est indisponible. Le fichier reste accessible par les liens de téléchargement et de consultation sur GitHub.';b.hidden=true}
})();
