/** RC1-D-29: metadata-only mirror PCM observation, opt-in staging only. */
export class MirrorPcmProbe {
 private frames = 0;
 private bytes = 0;
 private odd = 0;
 private first = 0;
 private last = 0;
 private min = Number.MAX_SAFE_INTEGER;
 private max = 0;
 observe(pcm: Buffer): void {
   const now = Date.now();
   if (!this.first) this.first = now;
   this.last = now;
   this.frames++;
   this.bytes += pcm.length;
   if (pcm.length % 2) this.odd++;
   this.min = Math.min(this.min, pcm.length);
   this.max = Math.max(this.max, pcm.length);
 }
 summary() {
   const elapsed = this.last - this.first;
   return { frames: this.frames, bytes: this.bytes,
     minFrameBytes: this.frames ? this.min : 0, maxFrameBytes: this.max,
     oddByteFrames: this.odd, elapsedMs: elapsed,
     estimatedSamplesPerSecond: elapsed > 0 ? Math.round(this.bytes / 2 / (elapsed / 1000)) : null,
     note: 'Observed transport rate only; cannot independently certify source sample rate or channels.' };
 }
}
