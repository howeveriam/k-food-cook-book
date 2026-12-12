(function(){
'use strict';
const R=JSON.parse(document.getElementById('recipe-data').textContent), steps=R.text.en.steps, $=id=>document.getElementById(id);
const U=R.ui||{},tr=s=>U[s]??s,SEP=U._sep??' ';
const read=(key,fallback)=>{try{return JSON.parse(localStorage.getItem(key))??fallback}catch{return fallback}}, save=(key,value)=>{try{localStorage.setItem(key,JSON.stringify(value))}catch{}};
const checkedKey='kf-checked-'+R.id, favKey='kf-fav-'+R.id;
let checked=read(checkedKey,{});if(!checked||typeof checked!=='object')checked={};
let servings=R.base_servings,expanded=false,favorite=read(favKey,true),stepIndex=0,wake=null,audio=null;
const rows=Array.from($('ings').children);
// Enhance only after JS starts; keep the original hidden SSR content intact.
const ingredientDrawer=document.createElement('li'),ingredientInner=document.createElement('div'),extraList=document.createElement('ul');
ingredientDrawer.className='drawer ingredients-drawer';ingredientDrawer.inert=true;
ingredientInner.className='drawer-inner';extraList.className='ingredients-list';
rows.slice(5).forEach((row,index)=>{row.hidden=false;row.style.setProperty('--row-index',index);extraList.append(row)});
ingredientInner.append(extraList);ingredientDrawer.append(ingredientInner);$('ings').append(ingredientDrawer);
const aboutText=document.createElement('div');aboutText.className='about-text';
$('about-preview').before(aboutText);aboutText.append($('about-preview'),$('about-full'));
let aboutAnimation=null,aboutExpanded=false;
const drawerReducedMotion=window.matchMedia('(prefers-reduced-motion: reduce)');
function settleAbout(){
  if(aboutAnimation){aboutAnimation.cancel();aboutAnimation=null}
  $('about-full').hidden=!aboutExpanded;$('about-preview').hidden=aboutExpanded;
}
drawerReducedMotion.addEventListener('change',()=>{if(drawerReducedMotion.matches)settleAbout()});
function quantity(q){if(q==null)return '';const quarters=Math.round(q*4),whole=Math.floor(quarters/4),fraction=['','¼','½','¾'][quarters%4];return quarters===0?tr('a pinch'):(whole?String(whole):'')+fraction}
function stepAmt(q,u){return '('+quantity(q*servings/R.base_servings)+(u?SEP+u:'')+')'}
function stepText(s){return s.parts?s.parts.map(p=>typeof p==='string'?p:stepAmt(p.q,p.u)).join(''):s.text}
function renderStepAmounts(){document.querySelectorAll('.sq').forEach(e=>{e.textContent=stepAmt(parseFloat(e.dataset.q),e.dataset.u)});if($('cook').open)$('cook-text').textContent=stepText(steps[stepIndex])}
function renderIngredients(){rows.forEach((row,i)=>{const ing=R.ingredients[i];row.querySelector('.qty').textContent=quantity(ing.quantity==null?null:ing.quantity*servings/R.base_servings)+(ing.unit?SEP+ing.unit:'');row.classList.toggle('done',!!checked[i]);row.setAttribute('aria-checked',String(!!checked[i]))});$('serve-num').textContent=servings;$('serve-minus').disabled=servings===1;$('serve-plus').disabled=servings===12;renderStepAmounts()}
function toggleRow(row){const i=row.dataset.i;checked[i]=!checked[i];save(checkedKey,checked);renderIngredients()}
$('ings').addEventListener('click',e=>{const row=e.target.closest('.ing');if(row)toggleRow(row)});
$('ings').addEventListener('keydown',e=>{if((e.key===' '||e.key==='Enter')&&e.target.matches('.ing')){e.preventDefault();toggleRow(e.target)}});
$('serve-minus').onclick=()=>{servings=Math.max(1,servings-1);renderIngredients()};$('serve-plus').onclick=()=>{servings=Math.min(12,servings+1);renderIngredients()};
$('show-all').onclick=()=>{expanded=!expanded;ingredientDrawer.classList.toggle('open',expanded);ingredientDrawer.inert=!expanded;$('show-all').setAttribute('aria-expanded',expanded);$('show-all-label').textContent=expanded?tr('Show less'):tr('Show all ingredients');renderIngredients()};
$('about-toggle').onclick=()=>{
  const start=aboutText.getBoundingClientRect().height;
  if(aboutAnimation){aboutAnimation.cancel();aboutAnimation=null}
  aboutExpanded=!aboutExpanded;
  // Measure the destination with its normal text, then keep the full text
  // mounted during collapse so its fade can finish with the height motion.
  $('about-full').hidden=!aboutExpanded;$('about-preview').hidden=aboutExpanded;
  const end=aboutText.getBoundingClientRect().height;
  if(aboutExpanded){
    aboutText.classList.remove('open');
    void aboutText.offsetHeight;
  }
  aboutText.classList.toggle('open',aboutExpanded);
  $('about-toggle').textContent=aboutExpanded?tr('Close'):tr('More');$('about-toggle').setAttribute('aria-expanded',aboutExpanded);
  if(drawerReducedMotion.matches){settleAbout();return}
  if(!aboutExpanded){$('about-full').hidden=false;$('about-preview').hidden=true}
  aboutAnimation=aboutText.animate([{height:start+'px'},{height:end+'px'}],{duration:500,easing:'cubic-bezier(0.22,1,0.36,1)'});
  aboutAnimation.onfinish=settleAbout;
};
function paintFavorite(){$('fav').classList.toggle('saved',favorite);$('fav').setAttribute('aria-pressed',favorite);$('fav').setAttribute('aria-label',favorite?tr('Remove from favorites'):tr('Save recipe'))}
$('fav').onclick=()=>{favorite=!favorite;save(favKey,favorite);paintFavorite()};paintFavorite();renderIngredients();
$('back').onclick=()=>history.back();$('menu').onclick=()=>{const open=$('options').hidden;$('options').hidden=!open;$('menu').setAttribute('aria-expanded',open)};$('print').onclick=()=>window.print();
let interval=null,remaining=0,total=0,deadline=0,running=false;
function enableAudio(){try{audio=audio||new(window.AudioContext||window.webkitAudioContext)();audio.resume().catch(()=>{})}catch{}}
function beep(){if(!audio)return;const t=audio.currentTime;[0,.35,.7].forEach(offset=>{const o=audio.createOscillator(),g=audio.createGain();o.frequency.value=880;o.connect(g);g.connect(audio.destination);g.gain.setValueAtTime(.001,t+offset);g.gain.exponentialRampToValueAtTime(.25,t+offset+.02);g.gain.exponentialRampToValueAtTime(.001,t+offset+.3);o.start(t+offset);o.stop(t+offset+.32)})}
function stopTimer(){clearInterval(interval);interval=null;running=false}
function drawTimer(){const s=Math.max(0,Math.ceil(remaining));$('timer-display').textContent=(s?Math.floor(s/60):'00')+':'+String(s%60).padStart(2,'0');const label=running?tr('Pause'):remaining<total&&remaining>0?tr('Resume'):tr('Start timer');$('timer-toggle-label').textContent=label;const toggle=$('timer-toggle');toggle.setAttribute('aria-label',label);toggle.querySelector('.timer-play-icon').toggleAttribute('hidden',running);toggle.querySelector('.timer-pause-icon').toggleAttribute('hidden',!running)}
function tick(){remaining=Math.max(0,(deadline-Date.now())/1000);if(!remaining){stopTimer();$('timer-status').textContent=tr('Timer finished');beep()}drawTimer()}
function resetTimer(){stopTimer();remaining=total;$('timer-status').textContent='';drawTimer()}
$('timer-toggle').onclick=()=>{enableAudio();if(running){remaining=Math.max(0,(deadline-Date.now())/1000);stopTimer()}else{if(remaining<=0)remaining=total;$('timer-status').textContent='';deadline=Date.now()+remaining*1000;running=true;interval=setInterval(tick,200)}drawTimer()};$('timer-reset').onclick=resetTimer;
$('cook-video').addEventListener('canplay',e=>e.target.classList.add('ready'));
function showStep(i){stepIndex=i;const step=steps[i];$('cook-progress').textContent=(U._stepOf||'Step {n} of {t}').replace('{n}',i+1).replace('{t}',steps.length);const vurl=R._videos&&R._videos[i],ci=$('cook-img'),cv=$('cook-video');if(vurl){ci.hidden=true;ci.removeAttribute('src');cv.hidden=false;cv.classList.remove('ready');cv.src=vurl;cv.play().catch(()=>{})}else{cv.hidden=true;cv.pause();cv.removeAttribute('src');cv.classList.remove('ready');ci.hidden=false;ci.src=R._images.steps[i]}const cb=$('cook-badge');if(step.badge){cb.hidden=false;cb.innerHTML='<svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="8" cy="8" r="6.5" stroke="white" stroke-width="1.5"/><path d="M8 5V8L10 9.5" stroke="white" stroke-width="1.5" stroke-linecap="round"/></svg>'+'<span>'+step.badge+'</span>'}else{cb.hidden=true}$('cook-text').textContent=stepText(step);$('cook-prev').hidden=i===0;$('cook-next').textContent=i===steps.length-1?tr('Done'):tr('Next');$('timer-box').hidden=!step.timer_minutes;total=(step.timer_minutes||0)*60;resetTimer();$('cook').scrollTop=0}
async function keepAwake(){if(!$('cook').open||document.visibilityState!=='visible'||!navigator.wakeLock||wake)return;try{const lock=await navigator.wakeLock.request('screen');if(!$('cook').open){await lock.release();return}wake=lock;lock.addEventListener('release',()=>{if(wake===lock)wake=null})}catch{}}
function cleanup(){stopTimer();if(wake){wake.release().catch(()=>{});wake=null}document.body.style.overflow=''}
function closeCook(){$('cook').close();cleanup()}
$('start-cooking').onclick=()=>{enableAudio();showStep(0);$('cook').showModal();document.body.style.overflow='hidden';keepAwake()};$('cook-exit').onclick=closeCook;$('cook').addEventListener('close',cleanup);$('cook-prev').onclick=()=>showStep(Math.max(0,stepIndex-1));$('cook-next').onclick=()=>{if(stepIndex===steps.length-1)closeCook();else showStep(stepIndex+1)};
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible'){keepAwake();if(running)tick()}});
})();
