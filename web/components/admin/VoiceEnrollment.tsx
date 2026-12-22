import { useState } from 'react';
import type { Profile } from '../../../shared/types';
import { api } from '../../api';
import { Button } from '../ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card';

export function VoiceEnrollment({ profiles }: { profiles: Profile[] }) {
  const [profileId, setProfileId] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [replace, setReplace] = useState(false);

  async function record(testOnly = false) {
    if (!profileId || busy) return;
    setBusy(true);
    setMessage('Enregistrement en cours...');

    let stream: MediaStream | null = null;
    let context: AudioContext | null = null;

    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      context = new AudioContext();
      const source = context.createMediaStreamSource(stream);
      const processor = context.createScriptProcessor(4096, 1, 1);
      const chunks: Float32Array[] = [];

      processor.onaudioprocess = (event) => {
        chunks.push(new Float32Array(event.inputBuffer.getChannelData(0)));
      };

      source.connect(processor);
      processor.connect(context.destination);

      await new Promise((resolve) => setTimeout(resolve, 6000));

      processor.disconnect();
      source.disconnect();

      const length = chunks.reduce((sum, chunk) => sum + chunk.length, 0);
      const samples = new Float32Array(length);
      let offset = 0;
      for (const chunk of chunks) {
        samples.set(chunk, offset);
        offset += chunk.length;
      }

      const ratio = context.sampleRate / 16000;
      const output = new Int16Array(Math.floor(samples.length / ratio));

      for (let i = 0; i < output.length; i++) {
        const value = samples[Math.floor(i * ratio)] ?? 0;
        output[i] = Math.round(Math.max(-1, Math.min(1, value)) * 32767);
      }

      const bytes = new Uint8Array(output.buffer);
      let binary = '';
      for (let i = 0; i < bytes.length; i += 8192) {
        binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
      }

      if (testOnly) {
        const result = await api.identifyVoiceShadow(
          profileId,
          btoa(binary),
        );

        const identified = profiles.find(
          (profile) => profile.id === result.bestProfileId
        );

        setMessage(
          'Décision : ' + result.decision +
          ' | Profil : ' + (identified?.name ?? 'Inconnu') +
          ' | Score : ' + (result.bestScore?.toFixed(4) ?? 'N/A') +
          ' | Marge : ' + (result.margin?.toFixed(4) ?? 'N/A') +
          ' | Comparaison : ' + result.comparisonMs.toFixed(3) + ' ms'
        );
      } else {
        const result = await api.enrollVoice(
          profileId,
          btoa(binary),
          replace ? 'replace' : 'enroll',
        );

        setMessage(
          'Voix enregistrée : ' + result.samples + ' échantillon(s).'
        );
      }
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Enrôlement impossible.');
    } finally {
      stream?.getTracks().forEach((track) => track.stop());
      if (context) await context.close();
      setBusy(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Reconnaissance vocale</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <label htmlFor="voice-profile">Utilisateur</label>
        <select
          id="voice-profile"
          value={profileId}
          onChange={(event) => setProfileId(event.target.value)}
          className="w-full rounded border p-2"
        >
          <option value="">Sélectionner un profil</option>
          {profiles.map((profile) => (
            <option key={profile.id} value={profile.id}>{profile.name}</option>
          ))}
        </select>
        <label className="flex gap-2">
          <input
            type="checkbox"
            checked={replace}
            onChange={(event) => setReplace(event.target.checked)}
          />
          Remplacer les empreintes existantes
        </label>
        <Button type="button" disabled={!profileId || busy} onClick={() => void record()}>
          {busy ? 'Enregistrement...' : 'Enregistrer ma voix (6 secondes)'}
        </Button>
        <Button
          type="button"
          variant="outline"
          disabled={!profileId || busy}
          onClick={() => void record(true)}
        >
          Tester ma voix (6 secondes)
        </Button>
        <p role="status" aria-live="polite">{message}</p>
      </CardContent>
    </Card>
  );
}
