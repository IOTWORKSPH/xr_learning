(function () {
  const data=document.querySelector('#hotspot-data');
  if(!data)return;
  const points=JSON.parse(data.textContent);
  const panel=document.querySelector('#hotspot-reader');
  const title=document.querySelector('#hotspot-reader-label');
  const text=document.querySelector('#hotspot-reader-text');
  const link=document.querySelector('#hotspot-reader-link');
  let previous;
  function open(id, trigger) {
    const index=points.findIndex(point=>point.id===id);
    if(index<0||!panel)return;
    const point=points[index];previous=trigger;
    title.textContent=point.label;
    text.textContent=point.explanation;
    document.querySelector('#hotspot-reader-number').textContent=`LEARNING POINT ${index+1} / ${points.length}`;
    link.hidden=true;link.removeAttribute('href');
    try {
      const url=new URL(point.resource_url);
      if(url.protocol==='https:'&&!url.username&&!url.password){link.href=url.href;link.textContent=point.resource_label || 'Open learning resource';link.hidden=false;}
    } catch (_) { /* No optional resource. */ }
    document.querySelectorAll('[data-hotspot-id]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.hotspotId===id)));
    panel.hidden=false;panel.focus({preventScroll:true});
    if(!document.body.classList.contains('em-scan-body'))panel.scrollIntoView({block:'nearest',behavior:'smooth'});
  }
  function close(restoreFocus=true) {
    if(!panel)return;
    panel.hidden=true;
    document.querySelectorAll('[data-hotspot-id]').forEach(button=>button.setAttribute('aria-pressed','false'));
    if(restoreFocus)previous?.focus({preventScroll:true});
  }
  document.querySelector('#hotspot-reader-close')?.addEventListener('click',()=>close());
  document.addEventListener('keydown',event=>{if(event.key==='Escape'&&!panel?.hidden)close();});
  document.querySelectorAll('[data-hotspot-id]').forEach(button=>button.addEventListener('click',event=>{event.stopPropagation();open(button.dataset.hotspotId,button);}));
  const model=document.querySelector('#learning-model');
  if(model&&panel){
    const home=panel.parentNode;
    const following=panel.nextSibling;
    model.addEventListener('ar-status',event=>{
      if(event.detail.status==='session-started'){
        model.appendChild(panel);panel.classList.add('hp-webxr-card');
      }else if(event.detail.status==='not-presenting'&&panel.parentNode===model){
        home.insertBefore(panel,following?.parentNode===home?following:null);panel.classList.remove('hp-webxr-card');close(false);
      }
    });
  }
  if(model)customElements.whenDefined('model-viewer').then(()=>points.forEach((point,index)=>{
    const button=document.createElement('button');
    button.type='button';button.className='hp-dot';button.slot=`hotspot-${point.id}`;
    button.dataset.position=point.position.join(' ');button.dataset.normal=point.normal.join(' ');
    button.dataset.hotspotId=point.id;button.setAttribute('aria-label',`${index+1}. ${point.label}`);button.setAttribute('aria-pressed','false');
    button.setAttribute('data-visibility-attribute','visible');button.textContent=String(index+1);
    button.addEventListener('click',event=>{event.stopPropagation();open(point.id,button);});model.appendChild(button);
  }));
  window.XRLearningHotspots={points,open,close};
})();
