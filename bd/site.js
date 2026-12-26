'use strict';
const byId=id=>document.getElementById(id);
const menu=byId('nav');
function toggleMenu(visible){
 menu.classList.toggle('open',visible);
 byId('toggle').setAttribute('aria-expanded',String(visible));
}
byId('toggle').onclick=()=>toggleMenu(!menu.classList.contains('open'));
document.addEventListener('keydown',event=>{
 if(event.key==='Escape' && menu.classList.contains('open')){
  toggleMenu(false);byId('toggle').focus();
 }
});
document.addEventListener('click',event=>{if(!event.target.closest('#toggle'))toggleMenu(false)});
let timer;
async function copy(value){
 try{await navigator.clipboard.writeText(value);}
 catch{window.prompt('Copiez ce texte',value);return;}
 byId('message').textContent='Copié dans le presse-papiers';
 clearTimeout(timer);timer=setTimeout(()=>byId('message').textContent='',2400);
}
document.addEventListener('click',event=>{
 const b=event.target.closest('button');
 if(!b)return;
 if(b.dataset.link){
 const ref=b.dataset.link;
 const base=new URL(location.href);base.hash='';base.search='';
 copy(new URL(ref.includes('.html')?ref:'#'+ref,base).href);
 }
 if(b.dataset.text)copy(b.dataset.text);
 if(b.hasAttribute('data-cite'))copy(byId('ref').innerText+' https://clementine-allais.github.io/Clementine_Allais_web/bd/');
 if(b.hasAttribute('data-print'))window.print();
});
if(byId('projet')){
 const dialog=byId('image');
 byId('ouvrir').onclick=()=>dialog.showModal();
 byId('fermer').onclick=()=>dialog.close();
 dialog.onclick=e=>{if(e.target===dialog)dialog.close()};
 const buttons=document.querySelectorAll('[data-chart]');
 buttons.forEach(b=>b.onclick=()=>buttons.forEach(c=>{
   c.setAttribute('aria-pressed',String(c===b));byId(c.dataset.chart).hidden=c!==b;
 }));
 const normal=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim();
 const items=Array.from(document.querySelectorAll('.nb'));
 const filter=byId('filtre');
 function filtrer(){
  let count=0;
  const tokens=normal(filter.value).split(/\s+/);
  items.forEach(item=>{item.hidden=!tokens.every(term=>normal(item.textContent).includes(term));if(!item.hidden)count++;});
  byId('nombre').textContent=count? count+' carnet'+(count===1?'':'s'):'Aucun carnet. Essayez un autre mot-clé.';
 }
 filter.oninput=filtrer;
 function showTarget(){if(location.hash.startsWith('#notebook-')){
  filter.value='';filtrer();document.getElementById(location.hash.slice(1))?.scrollIntoView();
 }}
 window.addEventListener('hashchange',showTarget);showTarget();
 const links=Array.from(menu.querySelectorAll('a[href^="#"]'));
 function active(){
  const target=links.filter(l=>byId(l.hash.slice(1)).getBoundingClientRect().top<=145).pop()||links[0];
  links.forEach(l=>{if(l===target)l.setAttribute('aria-current','location');else l.removeAttribute('aria-current')});
 }
 window.addEventListener('scroll',active,{passive:true});active();
}
