/** RC1-D-08: optional IPC v2 bridge; advisory, no profile/HA authorization. */
import { identify, type SpeakerResult } from './client-v2.js';
import { randomUUID } from 'node:crypto';
export class RC1DV2Bridge {
 private closed=new Set<string>();
 private pending=new Set<string>();
 constructor(private readonly socketPath:string,private readonly observe:(r:SpeakerResult)=>void){}
 onAudio(sessionId:string,pcm:Buffer):void {
  if(this.closed.has(sessionId)||this.pending.has(sessionId)||pcm.length<64000||pcm.length>128000||pcm.length%2)return;
  this.pending.add(sessionId);
  const itemId=randomUUID();
  void identify(this.socketPath,sessionId,itemId,pcm).then(r=>{
   if(!this.closed.has(sessionId))try{this.observe(r);}catch{}
  }).catch(()=>{}).finally(()=>this.pending.delete(sessionId));
 }
 endSession(sessionId:string):void {this.closed.add(sessionId);this.pending.delete(sessionId);}
}
