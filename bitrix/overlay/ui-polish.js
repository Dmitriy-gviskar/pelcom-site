(function(){
 'use strict';
 function init(){
  var header=document.querySelector('header'),burger=header&&header.querySelector('.burger');
  var logo=header&&header.querySelector('.logo,.h-logo');
  if(logo){var mark=document.createElement('img');mark.src='/favicon.svg';mark.alt='';mark.className='lm';mark.width=28;mark.height=28;var previous=logo.querySelector('svg,img');if(previous)previous.replaceWith(mark);else logo.prepend(mark);}
  if(burger){
   burger.setAttribute('aria-expanded','false');
   var nav=header.querySelector('nav');if(nav){nav.id='pelcom-main-navigation';burger.setAttribute('aria-controls',nav.id);nav.setAttribute('aria-label','Основная навигация');}
   burger.addEventListener('click',function(){burger.setAttribute('aria-expanded',header.classList.contains('open')?'true':'false');});
   if(nav)nav.addEventListener('click',function(e){if(e.target.closest('a')){header.classList.remove('open');burger.setAttribute('aria-expanded','false');}});
  }
  document.querySelectorAll('.fab').forEach(function(fab,index){
   if(fab.classList.contains('pelcom-contact'))return;
   if(!fab.querySelector('a[href^="tel:"]')&&header){var phone=header.querySelector('a[href^="tel:"]');if(phone){var call=phone.cloneNode(true);call.className='ph';call.textContent='';fab.appendChild(call);}}
   var links=document.createElement('div');links.className='pelcom-contact__links';links.id='pelcom-contact-links-'+index;links.hidden=true;
   fab.querySelectorAll('a').forEach(function(a){if(a.classList.contains('tg')||/^(?:t\.me|telegram\.me|(?:www\.)?youtube\.com|youtu\.be)$/.test(a.hostname)){a.remove();return;}var label=a.classList.contains('wa')?'WhatsApp':a.href.indexOf('tel:')===0?'Позвонить':a.getAttribute('aria-label');var text=document.createElement('span');text.textContent=label||'Связаться';a.appendChild(text);links.appendChild(a);});
   var toggle=document.createElement('button');toggle.type='button';toggle.className='pelcom-contact__toggle';toggle.textContent='Связаться';toggle.setAttribute('aria-expanded','false');toggle.setAttribute('aria-controls',links.id);
   function close(){links.hidden=true;toggle.setAttribute('aria-expanded','false');}
   toggle.addEventListener('click',function(){var open=links.hidden;links.hidden=!open;toggle.setAttribute('aria-expanded',String(open));});
   fab.appendChild(links);fab.appendChild(toggle);fab.classList.add('pelcom-contact');
   // Dock into a dedicated footer row; never cover policy or address text.
   var legal=document.querySelector('footer .footer-bottom,footer .png-footer-bottom,footer .ft-bottom');
   if(!legal){var policy=document.querySelector('footer a[href="/privacy/"],footer a[href="privacy.html"]');legal=policy&&policy.parentElement;}
   if(legal){
    var slot=document.createElement('div');slot.className='pelcom-contact-footer-slot';
    slot.style.cssText='display:flex;justify-content:flex-end;flex:0 0 100%;width:100%;padding-top:16px;min-height:64px;';
    legal.style.flexWrap='wrap';legal.appendChild(slot);
    var pending=false;
    function positionContact(){
     pending=false;
     var row=legal.getBoundingClientRect();
     var docked=row.top<innerHeight&&row.bottom>0;
     if(docked){
      if(fab.parentElement!==slot)slot.appendChild(fab);
      fab.style.setProperty('position','relative','important');
      fab.style.setProperty('right','auto','important');
      fab.style.setProperty('bottom','auto','important');
      links.style.cssText='position:absolute;right:0;bottom:calc(100% + 12px);';
     }else{
      fab.style.removeProperty('position');fab.style.removeProperty('right');fab.style.removeProperty('bottom');
      links.style.cssText='';
     }
    }
    function scheduleContact(){if(!pending){pending=true;requestAnimationFrame(positionContact);}}
    window.addEventListener('scroll',scheduleContact,{passive:true});
    window.addEventListener('resize',scheduleContact);
    if(window.ResizeObserver){var legalObserver=new ResizeObserver(scheduleContact);legalObserver.observe(legal);}
    if(document.fonts)document.fonts.ready.then(scheduleContact);
    scheduleContact();
   }

   document.addEventListener('click',function(e){if(!fab.contains(e.target))close();});
   document.addEventListener('keydown',function(e){if(e.key==='Escape'&&!links.hidden){close();toggle.focus();}});
  });
  document.addEventListener('keydown',function(e){if(e.key==='Escape'&&header&&header.classList.contains('open')){header.classList.remove('open');if(burger){burger.setAttribute('aria-expanded','false');burger.focus();}}});
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
