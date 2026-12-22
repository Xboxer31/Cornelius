/** RC1-D-44 streaming shadow tap. Opt-in, no effect on original audio. */
import {connect, type Socket} from 'node:net';
export type SpeakerResultV3 = {
 version:3; type:'speaker_result'; session_id:string; segment_id:number;
 similarity_to_greg:number; similarity_to_previous:number|null;
 profile_candidate_id:null; verified:false; decision:'unknown';
};
export class ContinuousShadow {
 private socket:Socket|null=null;
 private session:string|null=null;
 private inbound=Buffer.alloc(0);
 constructor(private path:string, private onResult:(result:SpeakerResultV3)=>void = ()=>{}){}
 private receive(chunk:Buffer):void {
  this.inbound=Buffer.concat([this.inbound,chunk]);
  if(this.inbound.length>32768){this.close();return;}
  while(this.inbound.length>=4){
   const size=this.inbound.readUInt32BE(0);
   if(size<2||size>2048){this.close();return;}
   if(this.inbound.length<size+4)break;
   const body=this.inbound.subarray(4,size+4);
   this.inbound=this.inbound.subarray(size+4);
   try{
    const r:unknown=JSON.parse(body.toString('utf8'));
    if(!r||typeof r!=='object')continue;
    const v=r as Record<string,unknown>;
    const score=(n:unknown)=>typeof n==='number'&&Number.isFinite(n)&&n>=-1&&n<=1;
    if(v.version===3&&v.type==='speaker_result'&&v.session_id===this.session&&
       Number.isSafeInteger(v.segment_id)&&Number(v.segment_id)>0&&
       score(v.similarity_to_greg)&&(v.similarity_to_previous===null||score(v.similarity_to_previous))&&
       v.profile_candidate_id===null&&v.verified===false&&v.decision==='unknown'){
      this.onResult(v as SpeakerResultV3);
    }
   }catch{/* discard malformed diagnostic */}
  }
 }
 start(id:string):void {
  if(this.socket||!id||id.length>128)return;
  this.session=id;
  const s=connect({path:this.path});this.socket=s;
  s.on('data',(data:Buffer)=>this.receive(data));
  s.on('error',()=>this.close());s.on('close',()=>{this.socket=null;this.session=null;});
 }
 frame(id:string,pcm:Buffer):void {
  if(id!==this.session||!this.socket||this.socket.destroyed||!this.socket.writable||pcm.length!==1024)return;
  if(this.socket.writableLength>16384)return; // drop instead of blocking Cornelius
  const body=Buffer.from(JSON.stringify({version:3,type:'frame',session_id:id,encoding:'pcm_s16le',sample_rate:16000,pcm_base64:pcm.toString('base64')}));
  const head=Buffer.alloc(4);head.writeUInt32BE(body.length);
  try{this.socket.write(Buffer.concat([head,body]));}catch{this.close();}
 }
 close():void {this.socket?.destroy();this.socket=null;this.session=null;this.inbound=Buffer.alloc(0);}
}
