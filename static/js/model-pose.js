/* Bake the pose into a protected GLB so native viewers receive the same model. */
(() => {
  const model=document.querySelector('#learning-model');
  const panel=document.querySelector('.pose-panel');
  if(!model||!panel)return;
  const status=panel.querySelector('#pose-feedback');
  const inputs=['tilt','turn','roll'].map(name=>panel.querySelector(`[name="${name}"]`));
  const presets=[...panel.querySelectorAll('[data-pose]')];
  const base=model.dataset.arSourceUrl;
  const arButton=model.querySelector('[slot="ar-button"]');
  let busy=false;
  let applied=[0,0,0];
  let quaternion=[0,0,0,1];
  function rotate(v,q){const [x,y,z,w]=q;const [a,b,c]=v;const tx=2*(y*c-z*b),ty=2*(z*a-x*c),tz=2*(x*b-y*a);return [a+w*tx+y*tz-z*ty,b+w*ty+z*tx-x*tz,c+w*tz+x*ty-y*tx];}
  function markers(){
    const points=window.XRLearningHotspots?.points||[];
    points.forEach(point=>model.updateHotspot({name:`hotspot-${point.id}`,position:rotate(point.position,quaternion).join(' '),normal:rotate(point.normal,quaternion).join(' ')}));
  }
  model.addEventListener('load',markers);
  function controls(disabled){panel.querySelectorAll('button,input').forEach(el=>el.disabled=disabled);if(arButton)arButton.disabled=disabled;panel.setAttribute('aria-busy',String(disabled));model.dataset.poseBusy=String(disabled);}
  async function apply(pose,label){
    if(busy)return;
    if(model.dataset.arRefreshing==='true'){status.textContent='The AR link is refreshing. Try your pose again in a moment.';return;}
    if(!pose.every(value=>Number.isInteger(value)&&Math.abs(value)<=180)){status.textContent='Choose whole angles between -180° and 180°.';panel.dataset.error='true';return;}
    busy=true;controls(true);panel.dataset.error='false';status.textContent='Preparing your perspective…';
    const previous={src:model.src,quaternion:[...quaternion]};
    let loading;
    try{
      const url=new URL(base,location.href);['tilt','turn','roll'].forEach((name,i)=>url.searchParams.set(name,String(pose[i])));
      const response=await fetch(url,{credentials:'same-origin',cache:'no-store'});
      if(!response.ok||response.redirected)throw new Error('Please reopen the lesson and try again.');
      const source=await response.json();
      if(!source.url||new URL(source.url,location.href).origin!==location.origin||!Array.isArray(source.quaternion)||source.quaternion.length!==4)throw new Error('The model could not be prepared.');
      quaternion=source.quaternion;
      loading=new Promise((resolve,reject)=>{
        const done=()=>{cleanup();resolve();};const fail=()=>{cleanup();reject(new Error('The model could not load. Try again.'));};
        const timer=setTimeout(fail,30000);
        const cleanup=()=>{clearTimeout(timer);model.removeEventListener('load',done);model.removeEventListener('error',fail);};
        model.addEventListener('load',done,{once:true});model.addEventListener('error',fail,{once:true});
      });
      model.src=source.url;
      await loading;
      applied=[...pose];inputs.forEach((input,i)=>input.value=String(pose[i]));
      model.dataset.arSourceUrl=url.pathname+url.search;
      model.dispatchEvent(new CustomEvent('ar-source-renewed',{detail:{maxAge:source.max_age}}));
      model.updateFraming();markers();
      presets.forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.pose===pose.join(','))));
      status.textContent=`${label} · Ready. Tap Place in my space to use this pose.`;
    }catch(error){quaternion=previous.quaternion;model.src=previous.src;inputs.forEach((input,i)=>input.value=String(applied[i]));panel.dataset.error='true';status.textContent=`Pose not changed. ${error.message}`;}
    finally{busy=false;controls(false);}
  }
  presets.forEach(button=>button.addEventListener('click',()=>apply(button.dataset.pose.split(',').map(Number),button.lastChild.textContent.trim())));
  panel.querySelector('#pose-apply').addEventListener('click',()=>{if(inputs.every(input=>input.reportValidity()))apply(inputs.map(input=>Number(input.value)), 'Custom pose');});
  panel.querySelector('#pose-reset').addEventListener('click',()=>apply([0,0,0],'Original pose'));
  inputs.forEach(input=>input.addEventListener('input',()=>{status.textContent='Angles edited. Select Apply angles to update the model and AR pose.';}));
})();
