const editorModel = document.querySelector('#hotspot-editor-model');
const editorForm = document.querySelector('#hotspot-form');
const points = JSON.parse(document.querySelector('#hotspot-data').textContent);
const placementStatus = document.querySelector('#placement-status');
let placing = false;
let down;
const pointers=new Set();
let multiTouch=false;
let dirty = false;
let submitting = false;
const field = name => editorForm.elements.namedItem(name);
const validVector=value=>Array.isArray(value)&&value.length===3&&value.every(Number.isFinite);
function hasPoint() {
  try{return validVector(JSON.parse(field('position').value))&&validVector(JSON.parse(field('normal').value));}catch(_){return false;}
}
function marker(id, label, position, normal, selected=false) {
  if(!validVector(position)||!validVector(normal))return null;
  let button=editorModel.querySelector(`[slot="hotspot-${id}"]`);
  if (!button) { button=document.createElement('button');button.type='button';button.slot=`hotspot-${id}`;button.className='hp-dot';editorModel.appendChild(button); }
  button.textContent=label;
  button.dataset.position=position.join(' ');
  button.dataset.normal=normal.join(' ');
  button.classList.toggle('hp-selected',selected);
  editorModel.updateHotspot?.({name:button.slot,position:button.dataset.position,normal:button.dataset.normal});
  return button;
}
function showDraft() {
  if (!hasPoint()) return;
  try { marker('draft','+',JSON.parse(field('position').value),JSON.parse(field('normal').value),true); } catch (_) { /* Backend displays malformed field errors. */ }
}
function editPoint(point) {
  placing=false;
  editorModel.classList.remove('hp-placing');
  ['label','explanation','resource_url','resource_label'].forEach(name=>{field(name).value=point[name] || '';});
  field('hotspot_id').value=point.id;
  field('position').value=JSON.stringify(point.position);
  field('normal').value=JSON.stringify(point.normal);
  document.querySelector('#hotspot-form-title').textContent=`Edit ${point.label}`;
  placementStatus.textContent='Editing an existing point. Change its story, or choose Reposition.';
  showDraft();
  document.querySelector('#save-hotspot').disabled=false;
  field('label').focus({preventScroll:true});
}
function clearForm() {
  editorForm.reset();
  ['hotspot_id','position','normal','label','explanation','resource_url','resource_label'].forEach(name=>{field(name).value='';});
  editorModel.querySelector('[slot="hotspot-draft"]')?.remove();
  document.querySelector('#hotspot-form-title').textContent='Tell the story of this part.';
  document.querySelector('#save-hotspot').disabled=true;
  dirty=false;
}
function beginPlacement(clear=false) {
  if (clear) { if (dirty && !confirm('Discard the unsaved changes to this point?')) return;clearForm(); }
  placing=true;
  placementStatus.textContent='Tap directly on the part you want to explain. Drag to rotate if needed.';
  editorModel.classList.add('hp-placing');
  editorModel.scrollIntoView({block:'center',behavior:'smooth'});
}
customElements.whenDefined('model-viewer').then(()=>{
  points.forEach((point,index)=>marker(point.id,String(index+1),point.position,point.normal).addEventListener('click',event=>{event.stopPropagation();if(dirty&&!confirm('Discard the unsaved changes to this point?'))return;editPoint(point);dirty=false;}));
  showDraft();
});
document.querySelectorAll('[data-edit-hotspot]').forEach(button=>button.addEventListener('click',()=>{
  if(dirty&&!confirm('Discard the unsaved changes to this point?'))return;
  editPoint(points.find(point=>point.id===button.dataset.editHotspot));dirty=false;
}));
editorModel.addEventListener('pointerdown',event=>{if(pointers.size===0)multiTouch=false;pointers.add(event.pointerId);if(pointers.size>1)multiTouch=true;down={x:event.clientX,y:event.clientY,time:performance.now()};});
editorModel.addEventListener('pointercancel',event=>{pointers.delete(event.pointerId);down=null;});
editorModel.addEventListener('pointerup',event=>{
  pointers.delete(event.pointerId);
  if(!placing||!down||multiTouch||event.button>0||Math.hypot(event.clientX-down.x,event.clientY-down.y)>8||performance.now()-down.time>800||event.composedPath().some(node=>node.tagName==='BUTTON'))return;
  if(!editorModel.loaded){placementStatus.textContent='Wait for the model to load, then tap the part you want to explain.';return;}
  const hit=editorModel.positionAndNormalFromPoint(event.clientX,event.clientY);
  if(!hit){placementStatus.textContent='Tap the object itself, rather than the background.';return;}
  field('position').value=JSON.stringify([hit.position.x,hit.position.y,hit.position.z]);
  field('normal').value=JSON.stringify([hit.normal.x,hit.normal.y,hit.normal.z]);
  placing=false;dirty=true;editorModel.classList.remove('hp-placing');showDraft();
  document.querySelector('#save-hotspot').disabled=false;
  placementStatus.textContent='Point placed. Name this part and add an explanation, then save.';
  field('label').focus({preventScroll:true});
});
editorModel.addEventListener('error',()=>{placementStatus.textContent='The model could not load. Return to materials and check the model file.';});
document.querySelector('#place-hotspot').addEventListener('click',()=>beginPlacement(true));
document.querySelector('#reposition-hotspot').addEventListener('click',()=>beginPlacement());
document.querySelector('#cancel-hotspot').addEventListener('click',()=>{if(dirty&&!confirm('Discard the unsaved changes to this point?'))return;clearForm();placing=false;editorModel.classList.remove('hp-placing');placementStatus.textContent='Choose Place a new point when you are ready.';});
editorForm.addEventListener('input',()=>{dirty=true;});
editorForm.addEventListener('submit',event=>{if(!hasPoint()){event.preventDefault();beginPlacement();return;}submitting=true;});
window.addEventListener('beforeunload',event=>{if(dirty&&!submitting){event.preventDefault();event.returnValue='';}});
document.querySelector('#save-hotspot').disabled=!hasPoint();
