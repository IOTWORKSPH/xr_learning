(() => {
  const dialog=document.querySelector('#quick-share');
  if(!dialog||!dialog.showModal)return;
  const status=dialog.querySelector('#qs-status');
  const content=dialog.querySelector('#qs-content');
  const loading=dialog.querySelector('#qs-loading');
  const codePanel=dialog.querySelector('#qs-code-panel');
  const code=dialog.querySelector('#qs-code-field');
  const link=dialog.querySelector('#qs-link-field');
  const native=dialog.querySelector('#qs-native');
  let data=null,opener=null,controller=null;
  function close(){controller?.abort();dialog.close();opener?.focus();}
  dialog.querySelector('.qs-close').addEventListener('click',close);
  dialog.addEventListener('cancel',()=>controller?.abort());
  dialog.addEventListener('click',event=>{if(event.target===dialog){const box=dialog.getBoundingClientRect();if(event.clientX<box.left||event.clientX>box.right||event.clientY<box.top||event.clientY>box.bottom)close();}});
  document.querySelectorAll('[data-quick-share]').forEach(trigger=>trigger.addEventListener('click',async event=>{
    event.preventDefault();opener=trigger;controller?.abort();controller=new AbortController();const request=controller;
    data=null;content.hidden=true;loading.hidden=false;loading.textContent='Getting your sharing options ready…';status.textContent='';dialog.querySelector('#qs-copy-link').classList.remove('qs-copied');codePanel.hidden=true;dialog.querySelector('#qs-manual').hidden=false;dialog.querySelector('#qs-show-embed').setAttribute('aria-expanded','false');dialog.querySelector('#qs-lesson').textContent='';
    dialog.showModal();
    try{
      const url=new URL(trigger.href);url.searchParams.set('format','json');
      const response=await fetch(url,{credentials:'same-origin',cache:'no-store',signal:request.signal});
      if(response.redirected||!response.ok)throw Error('This lesson is not ready to share. Reopen the lesson and check that it is published.');
      const result=await response.json();
      if(request!==controller||!dialog.open)return;
      if(typeof result.title!=='string'||typeof result.embed!=='string'||new URL(result.url).origin!==location.origin)throw Error('Sharing options could not load.');
      data=result;dialog.querySelector('#qs-lesson').textContent=data.title;link.value=data.url;code.value=data.embed;loading.hidden=true;content.hidden=false;native.hidden=typeof navigator.share!=='function';
    }catch(error){if(error.name!=='AbortError'){loading.textContent=error.message;status.textContent='Close this panel and try again from Materials & AR if the issue continues.';}}
  }));
  async function copy(field){
    if(!data)return;
    try{await navigator.clipboard.writeText(field.value);dialog.querySelector('#qs-copy-link').classList.toggle('qs-copied',field===link);status.textContent=field===code?'Embed code copied. Paste into your LMS HTML editor.':'Link copied. Ready to share.';}
    catch(_){if(field===link)dialog.querySelector('#qs-manual').hidden=false;field.focus();field.select();field.setSelectionRange(0,field.value.length);status.textContent='Text selected. Use your device’s Copy command.';}
  }
  dialog.querySelector('#qs-copy-link').addEventListener('click',()=>copy(link));
  dialog.querySelector('#qs-copy-link-inline').addEventListener('click',()=>copy(link));
  dialog.querySelector('#qs-copy-code').addEventListener('click',()=>copy(code));
  dialog.querySelector('#qs-show-embed').addEventListener('click',event=>{codePanel.hidden=!codePanel.hidden;event.currentTarget.setAttribute('aria-expanded',String(!codePanel.hidden));if(!codePanel.hidden)code.focus();});
  native.addEventListener('click',async()=>{if(!data)return;try{await navigator.share({title:data.title,url:data.url});status.textContent='Sharing finished.';}catch(error){if(error.name!=='AbortError')status.textContent='App sharing is unavailable. Use Copy link instead.';}});
})();
