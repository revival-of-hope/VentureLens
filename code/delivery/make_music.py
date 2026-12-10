"""Original instrumental score, reproducible from oscillators, without voice or samples."""
from pathlib import Path
import json
import shutil
import subprocess
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SR, BPM, SECONDS = 44100, 96, 150

def main():
    rng = np.random.default_rng(42)
    audio = np.zeros((SR * SECONDS, 2), dtype=np.float32)
    beat = 60 / BPM
    def note(start, duration, midi, volume, pan=0., pluck=False):
        n = min(int(duration * SR), len(audio) - int(start * SR))
        if n <= 0:return
        t = np.arange(n, dtype=np.float32) / SR
        hz = 440 * 2 ** ((midi - 69) / 12)
        if pluck:
            signal = (np.sin(2 * np.pi * hz * t) + .23 * np.sin(4 * np.pi * hz * t)) * np.exp(-t * 4)
            env = np.minimum(t / .008, 1) * np.minimum((duration - t) / .13, 1)
        else:
            signal = (.65 * np.sin(2 * np.pi * hz * t) + .22 * np.sin(2 * np.pi * hz * 1.003 * t) + .13 * np.sin(4 * np.pi * hz * t))
            env = np.minimum(t / .45, 1) * np.minimum((duration - t) / .6, 1)
        sound = signal * np.clip(env, 0, 1) * volume
        at = int(start * SR)
        audio[at:at+n, 0] += sound * np.sqrt((1-pan)/2)
        audio[at:at+n, 1] += sound * np.sqrt((1+pan)/2)
    chords = [(45, 57, 60, 64), (41, 53, 57, 60), (48, 55, 60, 64), (43, 55, 59, 62)]
    for bar in range(60):
        start = bar * 4 * beat
        chord = chords[(bar // 2) % 4]
        for j, midi in enumerate(chord):
            note(start, 4*beat+.35, midi, .045 if j == 0 else .028, (j-1.5)/3)
        if 4 <= bar < 56:
            for step in range(8):
                note(start + step * beat/2, beat*.85, chord[1 + (step % 3)] + 12, .028, (-1 if step%2 else 1)*.4, True)
            for b in range(4):
                at = int((start+b*beat)*SR)
                t = np.arange(int(.23*SR), dtype=np.float32)/SR
                kick = np.sin(2*np.pi*(47*t + 5*(1-np.exp(-t*20)))) * np.exp(-t*20) * .10
                audio[at:at+len(t)] += kick[:, None]
                at_hat = int((start+(b+.5)*beat)*SR)
                hat = rng.normal(0, 1, int(.045*SR)).astype(np.float32)
                hat = np.diff(hat, prepend=0) * np.exp(-np.arange(len(hat))/SR*100) * .012
                audio[at_hat:at_hat+len(hat)] += hat[:, None]
    for channel, delay in enumerate([.1875, .3125]):
        shift = int(delay*SR)
        audio[shift:, channel] += audio[:-shift, 1-channel].copy()*.16
    t = np.arange(len(audio))/SR
    audio *= np.clip(np.minimum(t/2, 1) * np.minimum((SECONDS-t)/4, 1), 0, 1)[:, None]
    audio /= max(1, float(np.abs(audio).max())/.85)
    tmp = ROOT / '.cache/delivery/music-original.wav'
    tmp.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(tmp), 'wb') as out:
        out.setnchannels(2);out.setsampwidth(2);out.setframerate(SR)
        out.writeframes((audio*32767).astype('<i2').tobytes())
    target = ROOT/'deliverables/source/venturelens_music.mp3'
    subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-i', str(tmp), '-af', 'loudnorm=I=-18:TP=-1.5:LRA=8', '-ar', str(SR), '-b:a', '192k', str(target)], check=True)
    public = ROOT/'code/delivery/video/public';public.mkdir(parents=True, exist_ok=True)
    shutil.copy2(target, public/target.name)
    metadata = {'title':'VentureLens — Evidence in Motion','duration_seconds':SECONDS,'tempo_bpm':BPM,'seed':42,'sample_rate':SR,'voice':False,'origin':'项目内通过振荡器和确定性噪声合成的原创配乐；无外部采样。','chords':'Am – F – C – G','normalization':'FFmpeg loudnorm I=-18 LUFS, TP=-1.5 dBTP, LRA=8'}
    (target.parent/'music_metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'music':str(target),'seconds':SECONDS,'bytes':target.stat().st_size},ensure_ascii=False))

if __name__ == '__main__':main()
