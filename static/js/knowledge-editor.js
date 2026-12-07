const questionForm=document.querySelector('#question-form');
const questionData=JSON.parse(document.querySelector('#question-editor-data').textContent);
let questionDirty=false;
let questionSubmitting=false;
function resetQuestion(){questionForm.reset();['question_id','prompt','option_a','option_b','option_c','option_d','explanation','hint'].forEach(name=>questionForm.elements.namedItem(name).value='');questionForm.querySelectorAll('[name="correct_choice"]').forEach(input=>input.checked=false);document.querySelector('#question-form-title').textContent='Create a question.';document.querySelector('#more-choices').open=false;questionDirty=false;}
document.querySelectorAll('[data-edit-question]').forEach(button=>button.addEventListener('click',()=>{
  if(questionDirty&&!confirm('Discard the unsaved changes to this question?'))return;
  const question=questionData.find(item=>item.id===button.dataset.editQuestion);
  resetQuestion();
  ['prompt','explanation','hint'].forEach(name=>questionForm.elements.namedItem(name).value=question[name]);
  questionForm.elements.namedItem('question_id').value=question.id;
  question.choices.forEach((choice,index)=>questionForm.elements.namedItem('option_'+'abcd'[index]).value=choice);
  questionForm.querySelector(`[name="correct_choice"][value="${question.correct_choice}"]`).checked=true;
  document.querySelector('#more-choices').open=question.choices.length>2;
  if(question.hint||question.explanation)document.querySelector('.qc-feedback-fields').open=true;
  document.querySelector('#question-form-title').textContent='Refine this question.';
  document.querySelector('#question-compose').scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
  questionForm.elements.namedItem('prompt').focus({preventScroll:true});
}));
function newQuestion(){if(questionDirty&&!confirm('Discard the unsaved changes to this question?'))return;resetQuestion();document.querySelector('#question-compose').scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});questionForm.elements.namedItem('prompt').focus({preventScroll:true});}
document.querySelector('#new-question').addEventListener('click',newQuestion);
document.querySelector('#clear-question').addEventListener('click',newQuestion);
questionForm.addEventListener('input',()=>questionDirty=true);
questionForm.addEventListener('submit',()=>questionSubmitting=true);
window.addEventListener('beforeunload',event=>{if(questionDirty&&!questionSubmitting){event.preventDefault();event.returnValue='';}});
