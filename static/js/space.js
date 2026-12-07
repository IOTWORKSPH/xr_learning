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
let availability='checking',supportDetail='Checking this device...',startingAR=false;
const notice=document.querySelector('#sp-support-notice');
function notify(title,text,reason=''){notice.dataset.reason=reason;
  document.querySelector('#sp-notice-title').textContent=title;document.querySelector('#sp-notice-message').textContent=text;
  if(typeof notice.showModal==='function'){if(!notice.open)notice.showModal();}else window.alert(title+'\n'+text);
}
document.querySelector('#sp-notice-close').addEventListener('click',()=>notice.close());
function setAvailability(state,text){availability=state;supportDetail=text;const banner=document.querySelector('#sp-ar-availability');banner.dataset.state=state;banner.textContent=text;document.querySelector('#sp-device-status').textContent=state==='ready'?'Place separate objects into your real surroundings.':state==='unsupported'?'Your 3D workspace remains available. See device compatibility below.':'Preparing device compatibility checks.';refresh();if(notice.open&&notice.dataset.reason==='checking'&&state!=='checking'){notify(state==='ready'?'Individual AR is ready':'Individual AR is not supported here',text,state);}}
function unsupportedMessage(){return 'This phone or browser does not support individual-item AR in this website. Use Chrome on a WebXR-capable Android phone with AR services installed. iPhone and iPad Quick Look cannot place multiple independent items in one session.';}
function launchFailure(error){document.querySelector('#sp-ar-shell').hidden=true;hitSource?.cancel();hitSource=null;hitPose=null;arSession=null;placed.splice(0).forEach(entity=>entity.remove());refreshPlaced();startingAR=false;refresh();
  if(error?.name==='NotAllowedError'){notify('Camera or AR permission is required','Allow camera and AR access in your browser settings, then try individual AR again.');return;}
  setAvailability('unsupported','Individual-item AR could not start. Required surface scanning or on-screen AR controls may be unavailable.');notify('Individual AR could not start',supportDetail+' '+unsupportedMessage());
}
function message(text){status.textContent=text;}
function invalidate(){document.querySelector('#sp-native-card').hidden=true;launch.hidden=true;readyUntil=0;native.removeAttribute('src');const quick=document.querySelector('#sp-quick-ar');if(quick)quick.textContent='Place individual items in AR';}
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
  document.querySelectorAll('[data-nudge]').forEach(button=>button.disabled=!item||busy);
  document.querySelectorAll('[data-object-key]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.objectKey===selected.value)));
}
function refresh(){
  const previous=selected.value;selected.replaceChildren();
  for(const item of items){const option=document.createElement('option');option.value=item.key;option.textContent=`${items.indexOf(item)+1}. ${item.source.title}`;selected.append(option);}
  if(items.some(item=>item.key===previous))selected.value=previous;
  document.querySelector('#sp-empty').hidden=items.length>0;
  document.querySelector('#sp-count').textContent=`${items.length} / 6 objects`;
  const quick=document.querySelector('#sp-quick-ar');quick.disabled=busy||startingAR;quick.textContent=availability==='checking'?'Check individual AR':'Place individual items in AR';
  prepare.disabled=!items.length||busy;scan.disabled=busy||startingAR;
  document.querySelector('#sp-clear').disabled=!items.length||busy;
  drawObjectChips();choose();
}
function transform(item){
  const [x,y,z,size,yaw,tilt]=item.values;
  item.element.setAttribute('offset',`${x}m ${y}m ${z}m`);
  item.element.setAttribute('scale',`${size/100} ${size/100} ${size/100}`);
  item.element.setAttribute('orientation',`0deg ${tilt}deg ${yaw}deg`);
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
    await preview.updateComplete;await Promise.all(items.map(item=>item.element.updateComplete));
    const blob=await preview.exportScene({binary:true,onlyVisible:true,maxTextureSize:2048});
    if(blob.size>20*1024*1024)throw Error('This arrangement is over 20 MB. Use fewer or smaller objects.');
    const body=new FormData();body.append('model',blob,'arrangement.glb');body.append('sources',JSON.stringify(items.map(item=>({kind:item.source.kind,id:item.source.id}))));
    const token=document.querySelector('[name=csrfmiddlewaretoken]').value;
    const response=await fetch(root.dataset.prepareUrl,{method:'POST',credentials:'same-origin',headers:{'X-CSRFToken':token},body});
    if(!response.ok||response.redirected)throw Error('The arrangement could not be prepared. Check that its objects are still accessible and try again.');
    const result=await response.json();if(new URL(result.url).origin!==location.origin)throw Error('Invalid AR source.');
    const loaded=new Promise((resolve,reject)=>{const done=()=>{cleanup();resolve();};const fail=()=>{cleanup();reject(Error('The prepared model could not load. Try again.'));};const timer=setTimeout(fail,45000);const cleanup=()=>{clearTimeout(timer);native.removeEventListener('load',done);native.removeEventListener('error',fail);};native.addEventListener('load',done,{once:true});native.addEventListener('error',fail,{once:true});});
    native.src=result.url;await loaded;readyUntil=Date.now()+(result.max_age-60)*1000;launch.hidden=false;document.querySelector('#sp-native-card').hidden=false;document.querySelector('#sp-native-card').scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'});
    message(native.canActivateAR?'Ready for real-world AR. Tap Place in my space in the preview below. On iPhone, choose the AR tab in Apple Quick Look.':'Arrangement ready for 3D. This device does not currently offer native AR; try Safari on iPhone or Chrome on a supported Android phone.');
  }catch(error){message(error.message);}finally{busy=false;refresh();}
});
document.querySelector('#sp-quick-ar').addEventListener('click',()=>scan.click());
launch.addEventListener('click',()=>{if(Date.now()>readyUntil){invalidate();message('This temporary AR link expired. Prepare the arrangement again.');return;}if(!native.canActivateAR){message('Native AR is not available in this browser. Your 3D arrangement is still available above.');return;}native.activateAR().catch(()=>message('AR could not open. Try Safari on iPhone or Chrome on a supported Android device.'));});

async function setupAR(){
  const device=document.querySelector('#sp-device-status');
  if(!navigator.xr||!await navigator.xr.isSessionSupported('immersive-ar').catch(()=>false)){
    setAvailability('unsupported',unsupportedMessage());return;
  }
  device.textContent='Preparing on-page AR…';
  const script=document.createElement('script');script.src=root.dataset.aframe;
  script.onerror=()=>setAvailability('unsupported','Individual-item AR could not load. Check your connection and reload this page.');
  script.onload=()=>{
    if(!window.AFRAME){setAvailability('unsupported','The individual AR engine could not initialize in this browser.');return;}
    document.querySelector('#sp-ar-shell').append(document.querySelector('#sp-ar-template').content.cloneNode(true));
    scene=document.querySelector('#sp-ar-scene');
    const initialize=()=>{
      window.AFRAME.registerComponent('space-hit-placement',{
        tick(){
          if(!arSession||!hitSource)return;
          const frame=scene.renderer.xr.getFrame();const reference=scene.renderer.xr.getReferenceSpace();if(!frame||!reference)return;
          const result=frame.getHitTestResults(hitSource)[0];hitPose=result?.getPose(reference)||null;
          const reticle=document.querySelector('#sp-reticle');reticle.object3D.visible=!!hitPose;
          document.querySelector('#sp-ar-place').disabled=!hitPose;document.querySelector('#sp-ar-move').disabled=!hitPose||!placed.length;
          if(hitPose){reticle.object3D.matrixAutoUpdate=false;reticle.object3D.matrix.fromArray(hitPose.transform.matrix);document.querySelector('#sp-ar-guidance').textContent='Surface found. Choose an object and tap Place object.';}
          else document.querySelector('#sp-ar-guidance').textContent='Move slowly over a textured floor or table until the ring appears.';
        }
      });scene.setAttribute('space-hit-placement','');
      scene.renderer.xr.addEventListener('sessionstart',async()=>{
        arSession=scene.renderer.xr.getSession();const current=arSession;
        current.addEventListener('end',()=>{hitSource?.cancel();hitSource=null;hitPose=null;arSession=null;placed.splice(0).forEach(entity=>entity.remove());refreshPlaced();document.querySelector('#sp-ar-shell').hidden=true;document.querySelector('#sp-ar-place').disabled=true;message('AR session ended. Your uploads and page arrangement are unchanged.');},{once:true});
        if(!current.domOverlayState){current.end().catch(()=>{});arSession=null;launchFailure({name:'NotSupportedError'});return;}
        try{const viewer=await current.requestReferenceSpace('viewer');const source=await current.requestHitTestSource({space:viewer});if(arSession!==current){source.cancel();return;}hitSource=source;}
        catch(error){current.end().catch(()=>{});launchFailure(error);return;}
      });arReady=true;setAvailability('ready','Individual-item AR is available. Scan a surface, then add, move, rotate, and resize separate objects.');
    };
    if(scene.hasLoaded)initialize();else scene.addEventListener('loaded',initialize,{once:true});
  };document.head.append(script);
}
scan.addEventListener('click',()=>{
  if(startingAR||busy)return;
  if(availability==='checking'){notify('Checking individual AR support','The AR engine is still loading. Wait a moment and try again.','checking');return;}
  if(!arReady||availability!=='ready'){notify('Individual AR is not supported here',supportDetail);return;}
  if(!library.length){notify('Choose a 3D object first','Upload a private model or select an accessible experience model before starting individual AR.');return;}
  const choice=document.querySelector('#sp-ar-choice');choice.replaceChildren();
  for(const source of library){const option=document.createElement('option');option.value=source.kind+':'+source.id;option.textContent=source.title;choice.append(option);}
  const source=items.find(item=>item.key===selected.value)?.source||library[0];choice.value=source.kind+':'+source.id;
  document.querySelector('#sp-ar-shell').hidden=false;scene.resize();scene.renderer.setSize(innerWidth,innerHeight);startingAR=true;refresh();
  try{Promise.resolve(scene.enterAR()).catch(launchFailure).finally(()=>{startingAR=false;refresh();});}catch(error){launchFailure(error);}
});
document.querySelector('#sp-ar-exit').addEventListener('click',()=>scene?.exitVR());
document.querySelector('#sp-ar-place').addEventListener('click',()=>{
  if(!hitPose||!arSession)return;if(placed.length>=6){document.querySelector('#sp-ar-guidance').textContent='Six objects placed. Undo the last object to make room.';return;}
  const source=library.find(source=>source.kind+':'+source.id===document.querySelector('#sp-ar-choice').value);if(!source)return;
  const entity=document.createElement('a-entity');entity.setAttribute('gltf-model',source.url);
  const position=hitPose.transform.position;entity.setAttribute('position',{x:position.x,y:position.y,z:position.z});
  const setting=items.find(item=>item.source.id===source.id&&item.source.kind===source.kind);
  if(setting){const scale=setting.values[3]/100;entity.setAttribute('scale',{x:scale,y:scale,z:scale});entity.setAttribute('rotation',`${setting.values[5]} ${setting.values[4]} 0`);}
  entity.addEventListener('model-error',()=>{entity.remove();const i=placed.indexOf(entity);if(i>=0)placed.splice(i,1);refreshPlaced();document.querySelector('#sp-ar-guidance').textContent='This model could not load. Choose another accessible object.';});
  entity.id='sp-placed-'+(++counter);entity.dataset.title=source.title;scene.append(entity);placed.push(entity);refreshPlaced(entity.id);document.querySelector('#sp-ar-guidance').textContent=`${placed.length} object(s) placed. Move to another surface position to add more.`;
});
document.querySelector('#sp-ar-undo').addEventListener('click',()=>{placed.pop()?.remove();refreshPlaced();});
window.addEventListener('pagehide',()=>{arSession?.end().catch(()=>{});});



// Object editing is separate from camera orbiting, so resizing stays visible.
let editMode='look';
const pointers=new Map();let gesture=null;
const clamp=(value,min,max)=>Math.max(min,Math.min(max,value));
const angle=value=>((value+180)%360+360)%360-180;
function currentItem(){return items.find(item=>item.key===selected.value);}
function drawObjectChips(){
  const holder=document.querySelector('#sp-object-chips');holder.replaceChildren();
  for(const item of items){const button=document.createElement('button');button.type='button';button.dataset.objectKey=item.key;button.setAttribute('aria-pressed',String(item.key===selected.value));button.textContent=(items.indexOf(item)+1)+'. '+item.source.title;button.addEventListener('click',()=>{selected.value=item.key;choose();message('Selected '+item.source.title+'. Choose Move, Rotate, or Resize.');});holder.append(button);}
}
function setMode(mode){
  editMode=mode;preview.toggleAttribute('camera-controls',mode==='look');preview.setAttribute('touch-action',mode==='look'?'pan-y':'none');preview.style.touchAction=mode==='look'?'pan-y':'none';
  document.querySelectorAll('[data-edit-mode]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.editMode===mode)));
  const descriptions={look:'Drag to orbit the camera. Pinch or scroll to zoom the view.',move:'Drag on the viewer to move the selected item across the ground plane. Use two fingers to resize and turn it.',rotate:'Drag left/right to turn the selected item; drag up/down to tilt it.',resize:'Drag upward to make the selected item bigger; downward to make it smaller.'};
  document.querySelector('#sp-edit-hint').textContent=descriptions[mode];
}
function updateItem(item){item.values=item.values.map(value=>Math.round(value*1000)/1000);invalidate();transform(item);choose();}
document.querySelectorAll('[data-edit-mode]').forEach(button=>button.addEventListener('click',()=>setMode(button.dataset.editMode)));
document.querySelector('#sp-fit').addEventListener('click',()=>preview.updateFraming());
fields.forEach(field=>field.addEventListener('change',()=>{if(!fields.every(field=>field.reportValidity()))return;const item=currentItem();if(item){item.values=fields.map(field=>Number(field.value));updateItem(item);}}));
document.querySelectorAll('[data-nudge]').forEach(button=>button.addEventListener('click',()=>{
  const item=currentItem();if(!item||busy)return;const action=button.dataset.nudge;
  if(action==='left')item.values[0]=clamp(item.values[0]-.05,-5,5);
  if(action==='right')item.values[0]=clamp(item.values[0]+.05,-5,5);
  if(action==='front')item.values[2]=clamp(item.values[2]+.05,-5,5);
  if(action==='back')item.values[2]=clamp(item.values[2]-.05,-5,5);
  if(action==='turn-left')item.values[4]=angle(item.values[4]-15);
  if(action==='turn-right')item.values[4]=angle(item.values[4]+15);
  if(action==='smaller')item.values[3]=clamp(item.values[3]/1.2,1,500);
  if(action==='bigger')item.values[3]=clamp(item.values[3]*1.2,1,500);
  if(action==='flat')item.values[5]=-90;
  if(action==='reset')item.values=[0,0,0,100,0,0];
  updateItem(item);message('Adjusted '+item.source.title+'. Prepare the updated arrangement for real-space AR.');
}));
function snapshotGesture(){const item=currentItem();if(!item)return;const points=[...pointers.values()];gesture={key:item.key,start:[...item.values],point:points[0],distance:points[1]?Math.hypot(points[1].x-points[0].x,points[1].y-points[0].y):0,angle:points[1]?Math.atan2(points[1].y-points[0].y,points[1].x-points[0].x):0};}
preview.addEventListener('pointerdown',event=>{if(editMode==='look'||busy||!currentItem())return;event.preventDefault();event.stopImmediatePropagation();pointers.set(event.pointerId,{x:event.clientX,y:event.clientY});preview.setPointerCapture(event.pointerId);snapshotGesture();},true);
preview.addEventListener('pointermove',event=>{
  if(!pointers.has(event.pointerId)||!gesture)return;event.preventDefault();event.stopImmediatePropagation();pointers.set(event.pointerId,{x:event.clientX,y:event.clientY});const item=items.find(item=>item.key===gesture.key);if(!item)return;
  const points=[...pointers.values()];item.values=[...gesture.start];
  if(points.length>=2&&gesture.distance>0){const distance=Math.hypot(points[1].x-points[0].x,points[1].y-points[0].y);const rotation=Math.atan2(points[1].y-points[0].y,points[1].x-points[0].x);item.values[3]=clamp(gesture.start[3]*distance/gesture.distance,1,500);item.values[4]=angle(gesture.start[4]+(rotation-gesture.angle)*180/Math.PI);}
  else{const dx=points[0].x-gesture.point.x,dy=points[0].y-gesture.point.y;
    if(editMode==='move'){const orbit=preview.getCameraOrbit();const unit=2*orbit.radius*Math.tan(preview.getFieldOfView()*Math.PI/360)/preview.getBoundingClientRect().height;item.values[0]=clamp(gesture.start[0]+(Math.cos(orbit.theta)*dx+Math.sin(orbit.theta)*dy)*unit,-5,5);item.values[2]=clamp(gesture.start[2]+(-Math.sin(orbit.theta)*dx+Math.cos(orbit.theta)*dy)*unit,-5,5);}
    if(editMode==='rotate'){item.values[4]=angle(gesture.start[4]+dx*.5);item.values[5]=clamp(gesture.start[5]+dy*.5,-180,180);}
    if(editMode==='resize')item.values[3]=clamp(gesture.start[3]*Math.exp(-dy*.012),1,500);
  }updateItem(item);
},true);
for(const name of ['pointerup','pointercancel','lostpointercapture'])preview.addEventListener(name,event=>{if(!pointers.has(event.pointerId))return;pointers.delete(event.pointerId);gesture=null;if(pointers.size)snapshotGesture();});

function refreshPlaced(preferred){
  const chooser=document.querySelector('#sp-ar-selected');const previous=preferred||chooser.value;chooser.replaceChildren();
  placed.forEach((entity,index)=>{const option=document.createElement('option');option.value=entity.id;option.textContent=(index+1)+'. '+entity.dataset.title;chooser.append(option);});
  if(placed.some(entity=>entity.id===previous))chooser.value=previous;
  document.querySelectorAll('[data-ar-edit]').forEach(button=>button.disabled=!placed.length);
  document.querySelector('#sp-ar-move').disabled=!placed.length||!hitPose;
}
document.querySelector('#sp-ar-move').addEventListener('click',()=>{if(!hitPose)return;const entity=placed.find(item=>item.id===document.querySelector('#sp-ar-selected').value);if(entity){const p=hitPose.transform.position;entity.setAttribute('position',{x:p.x,y:p.y,z:p.z});}});
document.querySelectorAll('[data-ar-edit]').forEach(button=>button.addEventListener('click',()=>{
  const entity=placed.find(item=>item.id===document.querySelector('#sp-ar-selected').value);if(!entity)return;const action=button.dataset.arEdit;
  if(action==='remove'){entity.remove();placed.splice(placed.indexOf(entity),1);refreshPlaced();return;}
  if(action==='left'||action==='right'){const rotation=entity.getAttribute('rotation');rotation.y+=action==='left'?-15:15;entity.setAttribute('rotation',rotation);}
  if(action==='smaller'||action==='bigger'){const scale=entity.getAttribute('scale');const factor=action==='smaller'?1/1.2:1.2;const size=clamp(scale.x*factor,.01,5);entity.setAttribute('scale',{x:size,y:size,z:size});}
}));

libraryList();refresh();customElements.whenDefined('model-viewer').then(()=>setupAR()).catch(()=>setAvailability('unsupported','Individual-item AR could not initialize. Your 3D object library is still available.'));

// A visible SDK AR button follows the same native launch flow as lesson models.
const nativeFeedback=document.querySelector('#sp-native-feedback');
document.querySelector('#sp-native-slot').addEventListener('click',event=>{
  if(Date.now()>readyUntil){event.preventDefault();event.stopImmediatePropagation();invalidate();message('Prepare your arrangement again to renew its private AR link.');}
},true);
native.addEventListener('ar-status',event=>{
  if(event.detail.status==='failed'){nativeFeedback.textContent='AR could not open. Try Safari on iPhone or Chrome on an AR-supported Android device.';}
  if(event.detail.status==='not-presenting'){nativeFeedback.textContent='Choose AR in your device viewer to see the live room. Object mode shows only a 3D preview.';}
});
document.querySelector('#sp-return-edit').addEventListener('click',()=>{invalidate();preview.scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'});message('Continue arranging your individual items, then prepare a fresh real-space view.');});
