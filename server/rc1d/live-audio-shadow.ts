/** RC1-D-31: optional nonblocking 3s shadow audio collector. */
import { RC1DV2Bridge } from './bridge-v2.js';
export class LiveAudioShadow {
 private buffers=new Map<string,Buffer>();
 private submitted=new Set<string>();
 constructor(private readonly bridge:RC1DV2Bridge){}
 accept(sessionId:string,pcm:Buffer):void {
   if(!sessionId || this.submitted.has(sessionId) || !Buffer.isBuffer(pcm) ||
      pcm.length===0 || pcm.length%2!==0 || pcm.length>32768)return;
   const old=this.buffers.get(sessionId)??Buffer.alloc(0);
   const required=96000-old.length;
   const next=Buffer.concat([old,pcm.subarray(0,required)]);
   if(next.length<96000){this.buffers.set(sessionId,next);return;}
   this.buffers.delete(sessionId);this.submitted.add(sessionId);
   try{this.bridge.onAudio(sessionId,next);}catch{/* audio path must continue */}
 }
 end(sessionId:string):void {
   this.buffers.delete(sessionId);this.submitted.delete(sessionId);
   try{this.bridge.endSession(sessionId);}catch{}
 }
}
