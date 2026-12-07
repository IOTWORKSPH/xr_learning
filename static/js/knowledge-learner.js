const knowledgeForm=document.querySelector('#knowledge-form');
if(knowledgeForm){
  const steps=[...knowledgeForm.querySelectorAll('[data-question-step]')];
  const previous=document.querySelector('#question-back');
  const next=document.querySelector('#question-next');
  const submit=document.querySelector('#question-submit');
  const progress=document.querySelector('#question-progress');
  let current=Math.max(0,steps.findIndex(step=>step.dataset.fieldError==='true'));
  function show(index,focus=false){current=index;steps.forEach((step,i)=>step.hidden=i!==index);previous.hidden=index===0;next.hidden=index===steps.length-1;submit.hidden=index!==steps.length-1;document.querySelector('#question-step-label').textContent=`Question ${index+1} of ${steps.length}`;progress.hidden=false;progress.firstElementChild.style.width=`${(index+1)/steps.length*100}%`;if(focus){const legend=steps[index].querySelector('legend');legend.tabIndex=-1;legend.focus({preventScroll:true});}}
  function answered(){const checked=steps[current].querySelector('input:checked');if(checked)return true;steps[current].querySelector('input')?.reportValidity();return false;}
  previous.addEventListener('click',()=>show(current-1,true));
  next.addEventListener('click',()=>{if(answered())show(current+1,true);});
  knowledgeForm.addEventListener('submit',event=>{const missing=steps.findIndex(step=>!step.querySelector('input:checked'));if(missing>=0){event.preventDefault();show(missing,true);answered();}});
  show(current);
}
