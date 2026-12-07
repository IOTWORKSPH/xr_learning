document.querySelectorAll('[data-copy]').forEach(button=>button.addEventListener('click',async()=>{
  const field=document.getElementById(button.dataset.copy);
  const status=document.getElementById('sharing-status');
  const label=button.textContent;
  try{
    await navigator.clipboard.writeText(field.value);
    status.textContent='Copied. Ready to paste into your learning platform.';
    button.textContent='Copied ✓';
    setTimeout(()=>button.textContent=label,2200);
  }catch(_){
    field.focus();field.select();field.setSelectionRange(0,field.value.length);
    status.textContent='Text selected. Use your device’s Copy command, then paste into your learning platform.';
  }
}));
