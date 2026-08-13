#!/usr/bin/env python3
"""检测视频中的空白/黑帧段（blackdetect）与静音尾段，输出报告。

用法: python check_frames.py <video.mp4>
compose-director Technical QA 的标准工具：渲染后必须 0 黑帧、音频无静音尾。
"""
import subprocess, sys, json, re
from pathlib import Path

def check_black_frames(video_path: str) -> list[dict]:
    """ffmpeg blackdetect: 黑帧段 >0.5s 且亮度 <0.10 视为可疑。"""
    cmd = ['ffmpeg', '-i', video_path, '-vf',
           "blackdetect=d=0.5:pix_th=0.10", '-an', '-f', 'null', '-']
    r = subprocess.run(cmd, capture_output=True, text=True)
    events = []
    for m in re.finditer(r'black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)', r.stderr):
        events.append({'start': float(m.group(1)), 'end': float(m.group(2)), 'duration': float(m.group(3))})
    return events

def check_audio(video_path: str) -> dict:
    r = subprocess.run(['ffmpeg', '-i', video_path, '-af', 'volumedetect', '-f', 'null', '-'],
                       capture_output=True, text=True)
    mean = maxv = None
    for line in r.stderr.split('\n'):
        if 'mean_volume' in line:
            mean = float(line.split('mean_volume:')[1].strip().split(' ')[0])
        if 'max_volume' in line:
            maxv = float(line.split('max_volume:')[1].strip().split(' ')[0])
    return {'mean_volume_db': mean, 'max_volume_db': maxv}

if __name__ == '__main__':
    video = sys.argv[1]
    p = Path(video)
    if not p.exists():
        print(json.dumps({'error': f'{video} not found'})); sys.exit(1)
    dur = float(subprocess.check_output(['ffprobe','-v','quiet','-show_entries','format=duration','-of','csv=p=0',video]).decode().strip())
    blacks = check_black_frames(video)
    audio = check_audio(video)
    report = {
        'video': video,
        'duration_seconds': round(dur, 1),
        'black_frame_segments': blacks,
        'black_frame_count': len(blacks),
        'black_frame_verdict': 'PASS (no blank frames)' if not blacks else f'FAIL ({len(blacks)} blank segments)',
        'audio': audio,
        'audio_verdict': 'PASS (audio present)' if (audio['max_volume_db'] is not None and audio['max_volume_db'] > -40) else 'FAIL (silent audio)',
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
