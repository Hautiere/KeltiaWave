import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import { readFileSync } from 'node:fs';
import ts from 'typescript';
const exports = {};
const code = ts.transpileModule(readFileSync(new URL('../src/app/pages-v2/record/practice-transcript.ts', import.meta.url), 'utf8'), { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText;
vm.runInNewContext(code, { exports, Promise });
const { PracticeTranscript } = exports;
const deferred = () => { let resolve, reject; const promise = new Promise((a,b) => {resolve=a; reject=b;}); return {promise,resolve,reject}; };

test('preview and assessment share one recognition request and preserve empty results', async () => {
 let calls = 0;
 const result = deferred();
 const state = new PracticeTranscript(() => {calls++; return result.promise;}, () => {});
 const blob = new Blob(['voice']);
 const first = state.recognize(blob, 'br');
 const second = state.recognize(blob, 'br');
 assert.equal(first, second);
 assert.equal(state.loading, true);
 result.resolve('  Demat deoc’h  ');
 assert.equal(await first, 'Demat deoc’h');
 assert.equal(state.loading, false);
 assert.equal(state.text, 'Demat deoc’h');
 await state.recognize(blob, 'br');
 assert.equal(calls, 1);
 state.reset();
 const empty = new PracticeTranscript(async () => '', () => {});
 assert.equal(await empty.recognize(blob, 'br'), '');
 assert.equal(empty.failed, false);
});

test('new recording or reset discards late results from an older recording', async () => {
 const old = deferred(); const fresh = deferred();
 let calls=0;
 const state = new PracticeTranscript(() => (++calls === 1 ? old.promise : fresh.promise), () => {});
 const first = state.recognize(new Blob(['old']), 'br');
 await Promise.resolve();
 state.reset();
 const second = state.recognize(new Blob(['new']), 'br');
 old.resolve('old text');
 assert.equal(await first, null);
 assert.equal(state.text, '');
 assert.equal(state.loading, true);
 fresh.resolve('new text');
 assert.equal(await second, 'new text');
 assert.equal(state.text, 'new text');
 state.reset();
 assert.equal(state.text, '');
});

test('network errors allow retry without discarding the recording', async () => {
 let calls=0;
 const state = new PracticeTranscript(async () => { if (++calls===1) throw Error('offline'); return 'Kenavo'; }, () => {});
 const blob = new Blob(['voice']);
 assert.equal(await state.recognize(blob, 'br'), null);
 assert.equal(state.failed, true);
 assert.equal(state.loading, false);
 assert.equal(await state.recognize(blob, 'br'), 'Kenavo');
 assert.equal(state.failed, false);
 assert.equal(calls, 2);
});

test('Welsh language is forwarded and changing language invalidates cached text', async () => {
 const languages=[];
 const state = new PracticeTranscript(async (_,language) => {languages.push(language); return language;}, () => {});
 const blob = new Blob(['voice']);
 await state.recognize(blob, 'br');
 assert.equal(await state.recognize(blob, 'cy'), 'cy');
 assert.deepEqual(languages, ['br','cy']);
});
