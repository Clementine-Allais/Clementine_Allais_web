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
 if(b.hasAttribute('data-cite'))copy(byId('ref').innerText+' https://clementine-allais.github.io/Clementine_Allais_web/rap/');
 if(b.hasAttribute('data-print'))window.print();
});
 const buttons=document.querySelectorAll('[data-chart]');
 buttons.forEach(b=>b.onclick=()=>buttons.forEach(c=>{
   c.setAttribute('aria-pressed',String(c===b));byId(c.dataset.chart).hidden=c!==b;
 }));

if(byId('projet')){
 const links=Array.from(menu.querySelectorAll('a[href^="#"]'));
 function active(){
  const target=links.filter(l=>byId(l.hash.slice(1)).getBoundingClientRect().top<=145).pop()||links[0];
  links.forEach(l=>{if(l===target)l.setAttribute('aria-current','location');else l.removeAttribute('aria-current')});
 }
 window.addEventListener('scroll',active,{passive:true});active();
}

const bars=document.querySelectorAll('[data-year]');
const fr=n=>Number(n).toLocaleString('fr-FR');
function chooseYear(b){
 bars.forEach(c=>c.setAttribute('aria-pressed',String(c===b)));
 const {year,n,g}=b.dataset;
 const share=(100*g/n).toLocaleString('fr-FR',{minimumFractionDigits:1,maximumFractionDigits:1});
 byId('year').textContent=year+' · '+fr(n)+' nouvelles paires, dont '+fr(g)+' avec un grand collectif ('+share+' %).';
}
bars.forEach((b,i)=>{
 b.onclick=()=>chooseYear(b);
 b.onkeydown=e=>{
  if(!['ArrowLeft','ArrowRight'].includes(e.key))return;
  e.preventDefault();
  const next=bars[i+(e.key==='ArrowRight'?1:-1)];
  if(next){next.focus();chooseYear(next)}
 };
});
const sel=byId('groupe');
if(sel){
 sel.onchange=()=>{for(const opt of sel.options)byId('g'+opt.value).hidden=opt.value!==sel.value};
 sel.onchange()
}
