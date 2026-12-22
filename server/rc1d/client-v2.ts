import { connect } from 'node:net';
export interface SpeakerResult {version:2;type:'speaker_result';session_id:string;item_id:string;speaker_id:string;confidence:number;status:'unknown'|'recognized'}
export function identify(path:string,session_id:string,item_id:string,pcm:Buffer,timeoutMs=180):Promise<SpeakerResult> {
 const fallback:SpeakerResult={version:2,type:'speaker_result',session_id,item_id,speaker_id:'unknown',confidence:0,status:'unknown'};
 const safe=/^[A-Za-z0-9_.:-]{1,128}$/;
 if(!path.startsWith('/')||!safe.test(session_id)||!safe.test(item_id)||pcm.length<64000||pcm.length>128000||pcm.length%2)return Promise.resolve(fallback);
 return new Promise(resolve=>{
  let finished=false;let timer:NodeJS.Timeout|undefined;let received=Buffer.alloc(0);
  const sock=connect({path});
  const finish=()=>{if(finished)return;finished=true;if(timer)clearTimeout(timer);sock.destroy();resolve(fallback);};
  timer=setTimeout(finish,Math.max(1,Math.min(timeoutMs,1000)));
  sock.on('connect',()=>{const body=Buffer.from(JSON.stringify({version:2,type:'identify',session_id,item_id,encoding:'pcm_s16le',sample_rate:16000,channels:1,pcm_base64:pcm.toString('base64')}));const head=Buffer.alloc(4);head.writeUInt32BE(body.length);sock.write(Buffer.concat([head,body]));});
  sock.on('error',finish);sock.on('end',finish);
  sock.on('data',(chunk:Buffer)=>{received=Buffer.concat([received,chunk]);if(received.length>4096)return finish();if(received.length<4)return;const n=received.readUInt32BE(0);if(n<2||n>2048||received.length>n+4)return finish();if(received.length<n+4)return;try{const r=JSON.parse(received.subarray(4).toString());if(r.version!==2||r.type!=='speaker_result'||r.session_id!==session_id||r.item_id!==item_id)return finish();}catch{return finish();}finish();});
 });
}
