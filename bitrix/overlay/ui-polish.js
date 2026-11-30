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
   fab.querySelectorAll('a').forEach(function(a){a.remove();});
   var toggle=document.createElement('button');toggle.type='button';toggle.className='pelcom-contact__toggle';toggle.textContent='Связаться';
   toggle.dataset.dialog='project';toggle.setAttribute('aria-haspopup','dialog');
   var quote=document.querySelector('[data-quote-dialog]');if(quote&&quote.id)toggle.setAttribute('aria-controls',quote.id);
   fab.appendChild(toggle);fab.classList.add('pelcom-contact');
   var syncPartnerContact=null;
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
     }else{
      fab.style.removeProperty('position');fab.style.removeProperty('right');fab.style.removeProperty('bottom');
     }
     if(syncPartnerContact)syncPartnerContact();
    }
    function scheduleContact(){if(!pending){pending=true;requestAnimationFrame(positionContact);}}
    window.addEventListener('scroll',scheduleContact,{passive:true});
    window.addEventListener('resize',scheduleContact);
    if(window.ResizeObserver){var legalObserver=new ResizeObserver(scheduleContact);legalObserver.observe(legal);}
    if(document.fonts)document.fonts.ready.then(scheduleContact);
    scheduleContact();
   }
   // Suppress the floating action only where it would cover the inline form.
   var partnerForm=document.querySelector('form[data-ok="partnerOk"]');
   if(partnerForm){
    syncPartnerContact=function(){
     var rect=partnerForm.getBoundingClientRect(),floating=fab.getBoundingClientRect();
     var overlaps=rect.width>0&&rect.height>0&&rect.left<floating.right&&rect.right>floating.left&&rect.top<floating.bottom&&rect.bottom>floating.top;
     if(overlaps){fab.style.setProperty('visibility','hidden','important');fab.setAttribute('aria-hidden','true');}
     else{fab.style.removeProperty('visibility');fab.removeAttribute('aria-hidden');}
     fab.inert=overlaps;
    };
    if(window.IntersectionObserver)new IntersectionObserver(syncPartnerContact).observe(partnerForm);
    if(window.ResizeObserver)new ResizeObserver(syncPartnerContact).observe(partnerForm);
    if(!legal)window.addEventListener('scroll',syncPartnerContact,{passive:true});
    window.addEventListener('resize',syncPartnerContact);
    syncPartnerContact();
   }

  });
  document.addEventListener('keydown',function(e){if(e.key==='Escape'&&header&&header.classList.contains('open')){header.classList.remove('open');if(burger){burger.setAttribute('aria-expanded','false');burger.focus();}}});
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
