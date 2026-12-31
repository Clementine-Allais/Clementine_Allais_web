'use strict';
(()=>{
 const all=[...document.querySelectorAll('.vue')], select=document.getElementById('choix');
 const number=()=>all.findIndex(v=>'#'+v.id===location.hash);
 function show(i,update){
  i=(i+all.length)%all.length;
  all.forEach((v,n)=>v.hidden=i!==n);
  select.value=String(i);
  document.getElementById('position').textContent=(i+1)+' / '+all.length;
  if(update)history.replaceState(null,'','#'+all[i].id);
 }
 select.onchange=()=>show(Number(select.value),true);
 document.getElementById('avant').onclick=()=>show(Number(select.value)-1,true);
 document.getElementById('apres').onclick=()=>show(Number(select.value)+1,true);
 show(Math.max(0,number()),false);
 window.addEventListener('hashchange',()=>{if(number()>=0)show(number(),false)});
})();
