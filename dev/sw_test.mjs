// 서비스 워커 캐시 검사.  실행: node dev/sw_test.mjs  (저장소 루트에서)
import assert from 'node:assert'; import fs from 'node:fs'; import vm from 'node:vm';
const on = {}, put = [], deleted = []; let net;
const cache = { addAll: async () => {}, put: async r => put.push(r.url) };
const caches = { open: async () => cache, keys: async () => ['erh-v1', 'other-app'], delete: async k => deleted.push(k),
  match: async r => r === './index.html' ? 'INDEX' : undefined };
vm.runInNewContext(fs.readFileSync('sw.js', 'utf8'), { URL, Response, caches, fetch: () => net(), location: { origin: 'https://a.test' },
  self: { addEventListener: (t, f) => on[t] = f, skipWaiting() {}, clients: { claim() {} } } });
const get = async (url, mode = 'cors') => { let p; on.fetch({ request: { url, mode }, respondWith: x => p = x }); const r = await p; await new Promise(setImmediate); return r; };

net = async () => new Response('x', { status: 503 }); await get('https://a.test/sw-err');
assert.equal(put.length, 0, '오류 응답을 저장함');
net = async () => new Response('x'); await get('https://a.test/ok');
assert.deepEqual(put, ['https://a.test/ok'], '정상 응답을 저장하지 않음');
net = async () => { throw new Error('offline'); };
assert.equal(await get('https://a.test/', 'navigate'), 'INDEX');
assert.equal((await get('https://a.test/hotline.enc.json')).type, 'error', 'JSON 요청에 HTML을 돌려줌');
let w; on.activate({ waitUntil: x => w = x }); await w;
assert.deepEqual(deleted, ['erh-v1'], '다른 앱 캐시를 지움');
console.log('서비스 워커 통과');
