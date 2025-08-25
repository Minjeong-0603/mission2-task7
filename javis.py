#!/usr/bin/env python3
# -*- coding: utf-8 -*-

'''
javis.py (간결 버전)
- Windows 11 + VS Code, Python 3.x
- 외부 라이브러리: pyaudio(녹음 전용)만 사용
- 저장 경로: ./records/YYYYMMDD-HHMMSS.wav
'''

import argparse
import datetime
import os
import sys
import wave

try:
    import pyaudio  # type: ignore
except Exception:
    print(
        '오류: pyaudio가 필요합니다.\n'
        '설치 예) python -m pip install pipwin && pipwin install pyaudio'
    )
    sys.exit(1)

RECORD_DIR = 'records'
DEFAULT_RATE = 44100
DEFAULT_CHANNELS = 1
DEFAULT_DURATION = 5
CHUNK = 1024
FORMAT = pyaudio.paInt16  # 16bit PCM


def list_input_devices(pa) -> None:
    count = pa.get_device_count()
    rows = []
    for i in range(count):
        info = pa.get_device_info_by_index(i)
        if int(info.get('maxInputChannels', 0)) > 0:
            name = str(info.get('name', 'Unknown'))
            rate = int(info.get('defaultSampleRate', DEFAULT_RATE))
            rows.append((i, name, rate))
    if not rows:
        print('입력 가능한 마이크 장치를 찾지 못했습니다.')
        return
    print('\n사용 가능한 입력 장치:')
    print('-' * 60)
    print(f'{"Index":<7}{"Name":<40}{"Rate":>9}')
    print('-' * 60)
    for idx, name, rate in rows:
        short = name[:38] + '…' if len(name) > 39 else name
        print(f'{idx:<7}{short:<40}{rate:>9}')
    print('-' * 60)


def make_output_path() -> str:
    os.makedirs(RECORD_DIR, exist_ok=True)
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    return os.path.join(RECORD_DIR, f'{stamp}.wav')


def record_to_wav(filepath: str, duration: float, rate: int, channels: int, device: int | None) -> None:
    if duration <= 0:
        raise ValueError('duration 은 0보다 커야 합니다.')

    pa = pyaudio.PyAudio()
    stream = None
    frames = []
    total = int(rate * duration / CHUNK)

    try:
        if device is not None:
            info = pa.get_device_info_by_index(device)
            if int(info.get('maxInputChannels', 0)) <= 0:
                raise ValueError('지정한 장치는 입력을 지원하지 않습니다.')
        stream = pa.open(
            format=FORMAT,
            channels=channels,
            rate=rate,
            input=True,
            input_device_index=device,
            frames_per_buffer=CHUNK,
        )
        print('녹음 시작 (중지: Ctrl+C)')
        for _ in range(total):
            frames.append(stream.read(CHUNK, exception_on_overflow=False))
        print('녹음 완료')
    except KeyboardInterrupt:
        print('\n중단됨: 수집된 만큼 저장합니다.')
    finally:
        if stream is not None:
            stream.stop_stream()
            stream.close()
        pa.terminate()

    with wave.open(filepath, 'wb') as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(pyaudio.get_sample_size(FORMAT))
        wf.setframerate(rate)
        wf.writeframes(b''.join(frames))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog='javis.py',
        description='간단 음성 녹음기 (출력: ./records/YYYYMMDD-HHMMSS.wav)',
    )
    parser.add_argument('--list-devices', action='store_true', help='입력 장치 목록 출력 후 종료')
    parser.add_argument('--device', type=int, default=None, help='녹음 장치 인덱스(미지정 시 기본 입력)')
    parser.add_argument('--duration', type=float, default=DEFAULT_DURATION, help=f'녹음 길이(초). 기본 {DEFAULT_DURATION}')
    parser.add_argument('--rate', type=int, default=DEFAULT_RATE, help=f'샘플레이트(Hz). 기본 {DEFAULT_RATE}')
    parser.add_argument('--channels', type=int, choices=(1, 2), default=DEFAULT_CHANNELS, help=f'채널 수. 기본 {DEFAULT_CHANNELS}')
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.list_devices:
        pa = pyaudio.PyAudio()
        try:
            list_input_devices(pa)
        finally:
            pa.terminate()
        return

    out_path = make_output_path()
    print(f'출력 파일: {out_path}')
    try:
        record_to_wav(
            filepath=out_path,
            duration=args.duration,
            rate=args.rate,
            channels=args.channels,
            device=args.device,
        )
        print(f'저장 완료: {out_path}')
    except Exception as exc:
        print(f'오류: {exc}')
        sys.exit(2)


if __name__ == '__main__':
    main()
