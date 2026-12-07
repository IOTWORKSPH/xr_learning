const root=document.querySelector('#space-workspace');
const library=JSON.parse(document.querySelector('#space-library').textContent);
const preview=document.querySelector('#space-preview');
const native=document.querySelector('#space-native');
const status=document.querySelector('#sp-status');
const selected=document.querySelector('#sp-selected');
const scan=document.querySelector('#sp-scan');
const prepare=document.querySelector('#sp-prepare');
const launch=document.querySelector('#sp-native-launch');
const fields=['x','y','z','scale','yaw','tilt'].map(name=>document.querySelector('#sp-'+name));
let items=[],counter=0,busy=false,readyUntil=0,arReady=false,scene,hitSource,hitPose,arSession;
const placed=[];
function message(text){status.textContent=text;}
function invalidate(){launch.hidden=true;readyUntil=0;native.removeAttribute('src');}
function libraryList(){
  const text=document.querySelector('#sp-search').value.toLowerCase();
  const category=document.querySelector('#sp-filter').value;
  const holder=document.querySelector('#sp-library-items');holder.replaceChildren();
  const matches=library.filter(item=>(category==='all'||item.category===category)&&item.title.toLowerCase().includes(text));
  for(const source of matches){
    const button=document.createElement('button');button.type='button';button.className='sp-object';
    const icon=document.createElement('span');icon.className='sp-object-icon';icon.textContent='◇';icon.setAttribute('aria-hidden','true');
    const copy=document.createElement('span');const name=document.createElement('strong');name.textContent=source.title;
    const label=document.createElement('small');label.textContent=source.category==='uploads'?'Private upload':source.category==='published'?'Published experience':'Your private experience';
    copy.append(name,label);const plus=document.createElement('b');plus.textContent='+';plus.setAttribute('aria-hidden','true');button.append(icon,copy,plus);
    button.addEventListener('click',()=>add(source));holder.append(button);
  }
  if(!matches.length){const empty=document.createElement('p');empty.className='sp-note';empty.textContent='No objects here yet. Upload a private model or try another filter.';holder.append(empty);}
}
function choose(){
  const item=items.find(item=>item.key===selected.value);
  fields.forEach(field=>field.disabled=!item||busy);
  document.querySelector('#sp-remove').disabled=!item||busy;
  document.querySelector('#sp-apply').disabled=!item||busy;
  if(item)fields.forEach((field,i)=>field.value=String(item.values[i]));
}
function refresh(){
  const previous=selected.value;selected.replaceChildren();
  for(const item of items){const option=document.createElement('option');option.value=item.key;option.textContent=`${items.indexOf(item)+1}. ${item.source.title}`;selected.append(option);}
  if(items.some(item=>item.key===previous))selected.value=previous;
  document.querySelector('#sp-empty').hidden=items.length>0;
  document.querySelector('#sp-count').textContent=`${items.length} / 6 objects`;
  prepare.disabled=!items.length||busy;scan.disabled=!arReady||!items.length||busy;
  document.querySelector('#sp-clear').disabled=!items.length||busy;
  choose();
}
function transform(item){
  const [x,y,z,size,yaw,tilt]=item.values;
  item.element.setAttribute('offset',`${x}m ${y}m ${z}m`);
  item.element.setAttribute('scale',`${size/100} ${size/100} ${size/100}`);
  item.element.setAttribute('orientation',`0deg ${tilt}deg ${yaw}deg`);
  preview.updateFraming();
}
function add(source){
  if(busy)return;if(items.length>=6){message('Keep your arrangement to six objects. Remove an object to make room.');return;}
  invalidate();const element=document.createElement('extra-model');element.src=source.url;
  const item={key:String(++counter),source,element,values:[items.length*.35,0,0,100,0,0]};items.push(item);
  element.addEventListener('error',()=>message(`Could not load ${source.title}. The model may no longer be available.`));
  preview.append(element);transform(item);refresh();selected.value=item.key;choose();message(`Added ${source.title}. Adjust its position or find a surface to place it.`);
}
document.querySelector('#sp-search').addEventListener('input',libraryList);
document.querySelector('#sp-filter').addEventListener('change',libraryList);
selected.addEventListener('change',choose);
document.querySelector('#sp-apply').addEventListener('click',()=>{
  if(!fields.every(field=>field.reportValidity()))return;
  const item=items.find(item=>item.key===selected.value);if(!item)return;
  item.values=fields.map(field=>Number(field.value));invalidate();transform(item);message('Arrangement updated. Prepare again before opening native AR.');
});
document.querySelector('#sp-remove').addEventListener('click',()=>{if(busy)return;const item=items.find(item=>item.key===selected.value);if(!item)return;item.element.remove();items=items.filter(other=>other!==item);invalidate();refresh();preview.updateFraming();message('Object removed from this arrangement. Your library is unchanged.');});
document.querySelector('#sp-clear').addEventListener('click',()=>{if(busy)return;items.forEach(item=>item.element.remove());items=[];invalidate();refresh();message('Your space is clear. Choose another object to begin.');});
preview.addEventListener('error',()=>message('A model could not load. Check access or remove it and try again.'));
preview.addEventListener('load',()=>preview.updateFraming());
prepare.addEventListener('click',async()=>{
  if(busy||!items.length)return;busy=true;refresh();launch.hidden=true;message('Preparing your private AR arrangement…');
  try{
    await customElements.whenDefined('model-viewer');
    if(!preview.loaded)throw Error('Wait for all objects to finish loading, then try again.');
    const blob=await preview.exportScene({binary:true,onlyVisible:true,maxTextureSize:2048});
    if(blob.size>20*1024*1024)throw Error('This arrangement is over 20 MB. Use fewer or smaller objects.');
    const body=new FormData();body.append('model',blob,'arrangement.glb');body.append('sources',JSON.stringify(items.map(item=>({kind:item.source.kind,id:item.source.id}))));
    const token=document.querySelector('[name=csrfmiddlewaretoken]').value;
    const response=await fetch(root.dataset.prepareUrl,{method:'POST',credentials:'same-origin',headers:{'X-CSRFToken':token},body});
    if(!response.ok||response.redirected)throw Error('The arrangement could not be prepared. Check that its objects are still accessible and try again.');
    const result=await response.json();if(new URL(result.url).origin!==location.origin)throw Error('Invalid AR source.');
    const loaded=new Promise((resolve,reject)=>{const done=()=>{cleanup();resolve();};const fail=()=>{cleanup();reject(Error('The prepared model could not load. Try again.'));};const timer=setTimeout(fail,45000);const cleanup=()=>{clearTimeout(timer);native.removeEventListener('load',done);native.removeEventListener('error',fail);};native.addEventListener('load',done,{once:true});native.addEventListener('error',fail,{once:true});});
    native.src=result.url;await loaded;readyUntil=Date.now()+(result.max_age-60)*1000;launch.hidden=false;
    message(native.canActivateAR?'Ready. Select Place arrangement in my space, then move slowly to find a surface.':'Arrangement ready for 3D. This device does not currently offer native AR; try Safari on iPhone or Chrome on a supported Android phone.');
  }catch(error){message(error.message);}finally{busy=false;refresh();}
});
launch.addEventListener('click',()=>{if(Date.now()>readyUntil){invalidate();message('This temporary AR link expired. Prepare the arrangement again.');return;}if(!native.canActivateAR){message('Native AR is not available in this browser. Your 3D arrangement is still available above.');return;}native.activateAR().catch(()=>message('AR could not open. Try Safari on iPhone or Chrome on a supported Android device.'));});

async function setupAR(){
  const device=document.querySelector('#sp-device-status');
  if(!navigator.xr||!await navigator.xr.isSessionSupported('immersive-ar').catch(()=>false)){
    device.textContent='Use Prepare arrangement for AR for Apple Quick Look or Android Scene Viewer. This browser does not support on-page surface placement.';return;
  }
  device.textContent='Preparing on-page AR…';
  const script=document.createElement('script');script.src=root.dataset.aframe;
  script.onerror=()=>device.textContent='On-page AR could not load. You can still prepare an arrangement for native AR.';
  script.onload=()=>{
    scene=document.querySelector('#sp-ar-scene');
    const initialize=()=>{
      window.AFRAME.registerComponent('space-hit-placement',{
        tick(){
          if(!arSession||!hitSource)return;
          const frame=scene.renderer.xr.getFrame();const reference=scene.renderer.xr.getReferenceSpace();if(!frame||!reference)return;
          const result=frame.getHitTestResults(hitSource)[0];hitPose=result?.getPose(reference)||null;
          const reticle=document.querySelector('#sp-reticle');reticle.object3D.visible=!!hitPose;
          document.querySelector('#sp-ar-place').disabled=!hitPose;
          if(hitPose){reticle.object3D.matrixAutoUpdate=false;reticle.object3D.matrix.fromArray(hitPose.transform.matrix);document.querySelector('#sp-ar-guidance').textContent='Surface found. Choose an object and tap Place object.';}
          else document.querySelector('#sp-ar-guidance').textContent='Move slowly over a textured floor or table until the ring appears.';
        }
      });scene.setAttribute('space-hit-placement','');
      scene.renderer.xr.addEventListener('sessionstart',async()=>{
        arSession=scene.renderer.xr.getSession();const current=arSession;
        try{const viewer=await current.requestReferenceSpace('viewer');const source=await current.requestHitTestSource({space:viewer});if(arSession!==current){source.cancel();return;}hitSource=source;}
        catch(_){document.querySelector('#sp-ar-guidance').textContent='Surface scanning is unavailable. Exit AR and use the prepared arrangement option.';}
        current.addEventListener('end',()=>{hitSource?.cancel();hitSource=null;hitPose=null;arSession=null;placed.splice(0).forEach(entity=>entity.remove());document.querySelector('#sp-ar-shell').hidden=true;document.querySelector('#sp-ar-place').disabled=true;message('AR session ended. Your uploads and page arrangement are unchanged.');},{once:true});
      });arReady=true;device.textContent='On-page AR is available. Scan a floor or table, then choose and place individual objects.';refresh();
    };
    if(scene.hasLoaded)initialize();else scene.addEventListener('loaded',initialize,{once:true});
  };document.head.append(script);
}
scan.addEventListener('click',()=>{
  if(!arReady||!items.length)return;
  const choice=document.querySelector('#sp-ar-choice');choice.replaceChildren();
  for(const source of library){const option=document.createElement('option');option.value=source.kind+':'+source.id;option.textContent=source.title;choice.append(option);}
  choice.value=items.find(item=>item.key===selected.value)?.source.kind+':'+items.find(item=>item.key===selected.value)?.source.id;
  document.querySelector('#sp-ar-shell').hidden=false;scene.resize();
  scene.enterAR().catch(()=>{document.querySelector('#sp-ar-shell').hidden=true;message('AR could not start. Check camera permission or use the prepared-arrangement option.');});
});
document.querySelector('#sp-ar-exit').addEventListener('click',()=>scene?.exitVR());
document.querySelector('#sp-ar-place').addEventListener('click',()=>{
  if(!hitPose||!arSession)return;if(placed.length>=6){document.querySelector('#sp-ar-guidance').textContent='Six objects placed. Undo the last object to make room.';return;}
  const source=library.find(source=>source.kind+':'+source.id===document.querySelector('#sp-ar-choice').value);if(!source)return;
  const entity=document.createElement('a-entity');entity.setAttribute('gltf-model',source.url);
  const position=hitPose.transform.position;entity.setAttribute('position',`${position.x} ${position.y} ${position.z}`);
  const setting=items.find(item=>item.source.id===source.id&&item.source.kind===source.kind);
  if(setting){const scale=setting.values[3]/100;entity.setAttribute('scale',`${scale} ${scale} ${scale}`);entity.setAttribute('rotation',`${setting.values[5]} ${setting.values[4]} 0`);}
  entity.addEventListener('model-error',()=>{entity.remove();const i=placed.indexOf(entity);if(i>=0)placed.splice(i,1);document.querySelector('#sp-ar-guidance').textContent='This model could not load. Choose another accessible object.';});
  scene.append(entity);placed.push(entity);document.querySelector('#sp-ar-guidance').textContent=`${placed.length} object(s) placed. Move to another surface position to add more.`;
});
document.querySelector('#sp-ar-undo').addEventListener('click',()=>{placed.pop()?.remove();});
window.addEventListener('pagehide',()=>{arSession?.end().catch(()=>{});});
libraryList();refresh();customElements.whenDefined('model-viewer').then(()=>setupAR()).catch(()=>{document.querySelector('#sp-device-status').textContent='AR is unavailable. You can still use the object library.';});
