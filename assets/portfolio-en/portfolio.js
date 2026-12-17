(()=>{const top=document.querySelector('.top'),rm=matchMedia('(prefers-reduced-motion: reduce)').matches;
const onS=()=>top.classList.toggle('on',scrollY>20);onS();addEventListener('scroll',onS,{passive:true});
const els=document.querySelectorAll('.rv');
document.querySelectorAll('.grid4,.steps,.svcl').forEach(g=>[...g.children].forEach((c,i)=>c.style.setProperty('--rd',i*90+'ms')));
if(rm||!('IntersectionObserver'in window)){els.forEach(e=>e.classList.add('vis'));return}
const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('vis');io.unobserve(e.target)}}),{rootMargin:'0px 0px -12% 0px'});
els.forEach(e=>io.observe(e));
const ph=[...document.querySelectorAll('.phone')];let tk=false;
const par=()=>{tk=false;const h=innerHeight;ph.forEach(p=>{const r=p.parentElement.getBoundingClientRect();if(r.bottom<0||r.top>h)return;const t=((r.top+r.height/2)-h/2)/h;p.style.translate='0 '+(t*-36).toFixed(1)+'px'})};
addEventListener('scroll',()=>{if(!tk){tk=true;requestAnimationFrame(par)}},{passive:true});par();
})();
