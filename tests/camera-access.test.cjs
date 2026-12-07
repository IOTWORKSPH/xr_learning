const {test} = require('node:test');
const assert = require('node:assert/strict');
require('../static/js/camera-access.js');
const camera = globalThis.XRLearningCamera;

test('default request prefers rear camera without requiring one', async () => {
  let requested;
  const stream = {};
  assert.equal(await camera.open({getUserMedia: async constraints => { requested=constraints; return stream; }}), stream);
  assert.deepEqual(requested,{audio:false,video:{facingMode:{ideal:'environment'}}});
});
test('unavailable selection retries the default webcam once', async () => {
  for (const name of ['NotFoundError','OverconstrainedError']) {
    const calls=[];
    const media={getUserMedia:async constraints=>{calls.push(constraints);if(calls.length===1)throw {name};return 'stream';}};
    assert.equal(await camera.open(media,'selected-webcam'),'stream');
    assert.deepEqual(calls,[{audio:false,video:{deviceId:{exact:'selected-webcam'}}},{audio:false,video:true}]);
  }
});
test('denied or busy cameras are reported without another prompt', async () => {
  for (const name of ['NotAllowedError','NotReadableError','SecurityError']) {
    let calls=0;
    await assert.rejects(camera.open({getUserMedia:async()=>{calls++;throw Object.assign(new Error('camera unavailable'),{name});}}),{name});
    assert.equal(calls,1);
  }
});
test('missing API has an explicit unsupported-browser error', async () => {
  await assert.rejects(camera.open(undefined),{name:'CameraUnsupportedError'});
});
test('permission, device, hardware and tracker failures have distinct guidance', () => {
  assert.match(camera.explain({name:'NotAllowedError'}).help,/Windows Camera privacy/);
  assert.match(camera.explain({name:'NotReadableError'}).help,/Close apps/);
  assert.match(camera.explain({name:'NotFoundError'}).title,/No available camera/);
  assert.match(camera.explain(new Error('Failed to fetch'),'tracking').title,/camera opened/);
});
test('cleanup stops all tracks and tolerates no acquired stream', () => {
  let stopped=0;
  camera.release({getTracks:()=>[{stop:()=>stopped++},{stop:()=>stopped++}]});
  camera.release(null);
  assert.equal(stopped,2);
});
