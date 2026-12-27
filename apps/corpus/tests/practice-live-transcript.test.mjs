import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import { readFileSync } from 'node:fs';
import ts from 'typescript';
const exports = {};
const code = ts.transpileModule(readFileSync(new URL('../src/app/pages-v2/record/practice-live-transcript.ts', import.meta.url), 'utf8'), { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText;
vm.runInNewContext(code, { exports, URL, setTimeout, clearTimeout });
const { PracticeLiveTranscript } = exports;
function setup() {
 const sockets=[];
 const live=new PracticeLiveTranscript(() => {}, url => {
  const socket={url,readyState:1,bufferedAmount:0,sent:[],closed:false,send(value){this.sent.push(value);},close(){this.closed=true;}};
  sockets.push(socket);return socket;
 });
 live.start('https://komz.example.org',48000,'br');
 const socket=sockets[0];
 const event=data => socket.onmessage?.({data:JSON.stringify(data)});
 return {live,socket,event,sockets};
}

test('same-origin handshake queues PCM until ready, then sends little-endian mono PCM16', () => {
 const {live,socket,event}=setup();
 try {
  assert.equal(socket.url,'wss://komz.example.org/api/live/stream');
  socket.onopen();
  assert.equal(JSON.parse(socket.sent[0]).sample_rate,48000);
  live.send(new Float32Array([-1,0,1]));
  assert.equal(socket.sent.length,1);
  event({type:'ready'});
  const pcm=new DataView(socket.sent[1]);
  assert.equal(pcm.getInt16(0,true),-32768);
  assert.equal(pcm.getInt16(2,true),0);
  assert.equal(pcm.getInt16(4,true),32767);
 } finally {live.reset();}
});

test('partial words update during capture; finalized text is retained without duplicates', () => {
 const {live,event}=setup();
 try {
  event({type:'ready'});
  event({type:'partial',text:'dem'}); assert.equal(live.text,'dem');
  event({type:'partial',text:'demat'}); assert.equal(live.text,'demat');
  event({type:'final',text:'demat'});
  event({type:'partial',text:'deoc’h'}); assert.equal(live.text,'demat deoc’h');
  event({type:'partial',text:''}); assert.equal(live.text,'demat');
  event({type:'final',text:'deoc’h'}); assert.equal(live.text,'demat deoc’h');
  live.finish();event({type:'done'});
  assert.equal(live.text,'demat deoc’h');
 } finally {live.reset();}
});

test('stop while connecting flushes queued capture before stop and ignores old events after reset', () => {
 const {live,socket,event}=setup();
 try {
  live.send(new Float32Array([0.2]));live.finish();event({type:'ready'});
  assert.equal(typeof socket.sent[0],'object');
  assert.equal(JSON.parse(socket.sent[1]).type,'stop');
  const oldMessage=socket.onmessage;
  live.reset();
  oldMessage({data:JSON.stringify({type:'partial',text:'obsolete'})});
  assert.equal(live.text,'');assert.equal(socket.closed,true);
 } finally {live.reset();}
});

test('busy server and backpressure fail gracefully without touching the recorder', () => {
 const {live,socket,event}=setup();
 try {
  event({type:'error',message:'busy'});
  assert.equal(live.failed,true);assert.equal(socket.closed,true);
  assert.doesNotThrow(() => live.send(new Float32Array([1])));
  live.start('http://localhost:4200',44100,'cy');
  live.reset();assert.equal(live.failed,false);
 } finally {live.reset();}
 const next=setup();
 try {
  next.event({type:'ready'});next.socket.bufferedAmount=300000;
  next.live.send(new Float32Array([1]));
  assert.equal(next.live.failed,true);assert.equal(next.socket.closed,true);
 } finally {next.live.reset();}
});
