import { spawn } from 'node:child_process';
import { join } from 'node:path';

export interface VoiceShadowResult {
  expectedProfileId: string;
  bestProfileId: string | null;
  bestScore: number | null;
  secondScore: number | null;
  margin: number | null;
  decision: 'candidate' | 'unknown' | 'ambiguous';
  comparisonMs: number;
}

export interface VoiceEnrollmentResult {
  enabled: boolean;
  samples: number;
}

export async function voiceEnrollment(
  registryRoot: string,
  profileId: string,
  operation: 'status' | 'enroll' | 'replace' | 'remove' | 'identify-shadow',
  pcm?: string,
): Promise<VoiceEnrollmentResult> {
  const python = process.env.CORNELIUS_VOICE_PYTHON ??
    '/home/greg/rc1d-speaker/.venv312/bin/python';

  const script = join(process.cwd(), 'voice', 'enrollment_cli.py');

  const payload = JSON.stringify({
    registryRoot,
    profileId,
    operation,
    pcm,
  });

  return new Promise((resolve, reject) => {
    const child = spawn(python, [script], {
      cwd: process.cwd(),
      stdio: ['pipe', 'pipe', 'pipe'],
      env: { ...process.env, PYTHONPATH: join(process.cwd(), 'voice') },
    });

    let stdout = '';
    let stderr = '';
    let settled = false;

    const finish = (error?: Error, result?: VoiceEnrollmentResult) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      if (error) reject(error);
      else if (result) resolve(result);
      else reject(new Error('Voice enrollment returned no result'));
    };

    const timer = setTimeout(() => {
      child.kill('SIGKILL');
      finish(new Error('Voice enrollment timeout'));
    }, 90000);

    child.stdout.on('data', (chunk: Buffer) => {
      stdout += chunk.toString();
      if (stdout.length > 16384) child.kill('SIGKILL');
    });

    child.stderr.on('data', (chunk: Buffer) => {
      stderr += chunk.toString();
      if (stderr.length > 16384) child.kill('SIGKILL');
    });

    child.on('error', (error) => finish(error));
    child.on('close', (code) => {
      if (code !== 0) {
        const category =
          stderr.includes('Audio too quiet') ? 'AUDIO_TOO_QUIET' :
          stderr.includes('Clipping detected') ? 'AUDIO_CLIPPED' :
          stderr.includes('Invalid duration') ? 'AUDIO_TOO_SHORT' :
          stderr.includes('Invalid PCM size') ? 'INVALID_PCM_SIZE' :
          stderr.includes('Invalid embedding') ? 'EMBEDDING_FAILED' :
          stderr.includes('PermissionError') ? 'REGISTRY_PERMISSION' :
          'ENROLLMENT_FAILED';

        const pcmBytes = pcm ? Math.floor(pcm.length * 3 / 4) : 0;
        const durationMs = Math.round(pcmBytes / 32);

        console.error('[RC1-D-60C]', JSON.stringify({
          event: 'voice_enrollment_failed',
          category,
          exitCode: code,
          pcmBytes,
          durationMs,
        }));

        finish(new Error(category));
        return;
      }
      try {
        const lines = stdout.trim().split('\n');
        const lastLine = lines[lines.length - 1];
        if (!lastLine) throw new Error('Empty enrollment response');
        const value = JSON.parse(lastLine) as VoiceEnrollmentResult;
        if (typeof value.enabled !== 'boolean' ||
            !Number.isSafeInteger(value.samples) || value.samples < 0)
          throw new Error('Invalid enrollment response');
        finish(undefined, value);
      } catch {
        finish(new Error('Invalid enrollment response'));
      }
    });

    child.stdin.on('error', () => {});
    child.stdin.end(payload);
  });
}


export async function identifyVoiceShadow(
  registryRoot: string,
  profileId: string,
  pcm: string,
): Promise<VoiceShadowResult> {
  const python = process.env.CORNELIUS_VOICE_PYTHON ??
    '/home/greg/rc1d-speaker/.venv312/bin/python';

  const script = join(process.cwd(), 'voice', 'enrollment_cli.py');

  return new Promise((resolve, reject) => {
    const child = spawn(python, [script], {
      cwd: process.cwd(),
      stdio: ['pipe', 'pipe', 'pipe'],
      env: {
        ...process.env,
        PYTHONPATH: join(process.cwd(), 'voice'),
      },
    });

    let output = '';
    let settled = false;

    const finish = (error?: Error, value?: VoiceShadowResult) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      if (error) reject(error);
      else if (value) resolve(value);
      else reject(new Error('Résultat Shadow absent.'));
    };

    const timer = setTimeout(() => {
      child.kill('SIGKILL');
      finish(new Error('Test vocal trop long.'));
    }, 90000);

    child.stdout.on('data', (chunk: Buffer) => {
      output += chunk.toString();
      if (output.length > 16384) {
        child.kill('SIGKILL');
        finish(new Error('Réponse Shadow trop volumineuse.'));
      }
    });

    child.stderr.on('data', () => {
      // Never expose raw Python diagnostics to the browser.
    });

    child.on('error', (error) => finish(error));

    child.on('close', (code) => {
      if (code !== 0) {
        finish(new Error('Test vocal impossible.'));
        return;
      }

      try {
        const last = output.trim().split('\n').at(-1);
        if (!last) throw new Error('Empty response');

        const value: unknown = JSON.parse(last);
        if (!value || typeof value !== 'object')
          throw new Error('Invalid response');

        const result = value as VoiceShadowResult;

        if (!['candidate', 'unknown', 'ambiguous'].includes(result.decision))
          throw new Error('Invalid decision');

        if (result.expectedProfileId !== profileId)
          throw new Error('Profile mismatch');

        if (result.bestProfileId !== null &&
            typeof result.bestProfileId !== 'string')
          throw new Error('Invalid profile');

        for (const score of [
          result.bestScore,
          result.secondScore,
          result.margin,
        ]) {
          if (score !== null &&
              (typeof score !== 'number' || !Number.isFinite(score)))
            throw new Error('Invalid score');
        }

        if (typeof result.comparisonMs !== 'number' ||
            !Number.isFinite(result.comparisonMs) ||
            result.comparisonMs < 0)
          throw new Error('Invalid duration');

        finish(undefined, result);
      } catch {
        finish(new Error('Réponse Shadow invalide.'));
      }
    });

    child.stdin.on('error', () => {});
    child.stdin.end(JSON.stringify({
      registryRoot,
      profileId,
      operation: 'identify-shadow',
      pcm,
    }));
  });
}
