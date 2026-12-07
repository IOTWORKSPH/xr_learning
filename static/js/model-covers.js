// Render the actual protected GLB into a lightweight card image, two at a time.
const covers=[...document.querySelectorAll('[data-model-cover]')];
if(covers.length){
  let moduleReady=null,active=0;const queue=[];
  function drain(){while(active<2&&queue.length){active++;render(queue.shift()).finally(()=>{active--;drain();});}}
  async function render(cover){
    let model;
    try{
      moduleReady??=import(cover.dataset.viewerModule);
      await moduleReady;await customElements.whenDefined('model-viewer');customElements.get('model-viewer').modelCacheSize=2;
      model=document.createElement('model-viewer');
      model.setAttribute('loading','eager');model.setAttribute('reveal','auto');model.setAttribute('interaction-prompt','none');model.setAttribute('shadow-intensity','1');model.setAttribute('exposure','1');model.setAttribute('camera-orbit','30deg 70deg auto');model.setAttribute('field-of-view','30deg');model.setAttribute('aria-hidden','true');model.tabIndex=-1;model.className='ws-cover-renderer';
      const loaded=new Promise((resolve,reject)=>{const done=()=>{cleanup();resolve();};const fail=()=>{cleanup();reject(Error('Cover unavailable'));};const timer=setTimeout(fail,25000);const cleanup=()=>{clearTimeout(timer);model.removeEventListener('load',done);model.removeEventListener('error',fail);};model.addEventListener('load',done,{once:true});model.addEventListener('error',fail,{once:true});});
      cover.append(model);model.src=cover.dataset.modelCover;await loaded;
      await model.updateComplete;
      await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
      const image=new Image();image.alt=`3D preview of ${cover.dataset.title}`;image.className='ws-cover-model';
      image.src=model.toDataURL('image/webp',.85);await image.decode();
      cover.replaceChildren(image);cover.dataset.coverReady='true';
    }catch(_){/* Keep the reference photo or cube if WebGL/model loading fails. */}
    finally{model?.remove();}
  }
  if('IntersectionObserver' in window){const observer=new IntersectionObserver(entries=>{for(const entry of entries)if(entry.isIntersecting){observer.unobserve(entry.target);queue.push(entry.target);}drain();},{rootMargin:'150px'});covers.forEach(cover=>observer.observe(cover));}
  else{queue.push(...covers);drain();}
}
