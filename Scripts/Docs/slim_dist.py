"""문서 사이트 배포 묶음(dist) 안의 그림을 줄인다 — 배포 직전 CI 에서만 쓴다.

저장소의 원본 그림(docs/public 등)은 건드리지 않는다. `npm run docs:build` 가 만든
dist 사본만 고친다. 파일 이름 · 확장자 · 경로는 그대로라 링크가 바뀌지 않는다.

규칙(값은 아래 상수):
  - JPG: 긴 변이 MAX_SIDE 를 넘으면 줄이고(키우지 않음) 품질 JPG_QUALITY · progressive 로 다시 저장.
  - PNG: 긴 변이 MAX_SIDE 를 넘으면 줄이고 optimize. 투명 · 팔레트는 형식 그대로.
  - GIF: `--gif` 일 때만. 긴 변이 GIF_MAX_SIDE 를 넘으면 프레임마다 줄인다(프레임 시간 · 반복 그대로).
  - 결과가 원본보다 MIN_SAVING 넘게 작을 때만 바꾼다. 그림 하나가 실패해도 건너뛰고 계속한다.

쓰는 법:  python Scripts/Docs/slim_dist.py docs/.vitepress/dist [--gif]
필요한 것: Pillow (CI 는 actions/setup-python 뒤 pip install pillow).
"""
import argparse
import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

from PIL import Image, ImageOps, ImageSequence

MAX_SIDE = 1600        # JPG · PNG 긴 변 상한(화소)
JPG_QUALITY = 82       # JPG 다시 저장 품질
GIF_MAX_SIDE = 800     # --gif 일 때 GIF 긴 변 상한(화소)
MIN_SAVING = 0.10      # 이만큼 넘게 작아질 때만 바꾼다

Image.MAX_IMAGE_PIXELS = None  # 우리 그림만 읽는다 — 큰 원화도 줄인다


def _fit(size, limit):
    w, h = size
    s = max(w, h)
    if s <= limit:
        return None
    k = limit / s
    return max(1, round(w * k)), max(1, round(h * k))


def _jpg(src, dst, max_side, quality):
    with Image.open(src) as im:
        icc = im.info.get('icc_profile')
        im = ImageOps.exif_transpose(im)  # 방향 태그를 화소에 반영(태그는 버린다)
        if im.mode not in ('RGB', 'L'):
            im = im.convert('RGB')
        new = _fit(im.size, max_side)
        if new:
            im = im.resize(new, Image.LANCZOS)
        kw = dict(quality=quality, progressive=True, optimize=True)
        if icc:
            kw['icc_profile'] = icc
        im.save(dst, 'JPEG', **kw)


def _png(src, dst, max_side):
    with Image.open(src) as im:
        im.load()
        info = {k: im.info[k] for k in ('icc_profile', 'transparency') if k in im.info}
        new = _fit(im.size, max_side)
        if new:
            mode = im.mode
            if mode == 'P':
                # 팔레트는 줄이기 전에 풀었다가 다시 팔레트로(형식 그대로)
                # (FASTOCTREE 는 알파도 팔레트에 담는다)
                rgba = im.convert('RGBA').resize(new, Image.LANCZOS)
                im = rgba.quantize(colors=256, method=Image.Quantize.FASTOCTREE)
                info.pop('transparency', None)
            elif mode in ('1', 'I', 'I;16', 'F'):
                im = im.convert('RGBA' if 'transparency' in im.info else 'RGB').resize(new, Image.LANCZOS)
                info.pop('transparency', None)
            else:
                im = im.resize(new, Image.LANCZOS)
        im.save(dst, 'PNG', optimize=True, **info)


def _gif(src, dst, max_side):
    with Image.open(src) as im:
        new = _fit(im.size, max_side)
        if not new:
            return False
        frames, durations = [], []
        for fr in ImageSequence.Iterator(im):
            durations.append(fr.info.get('duration', im.info.get('duration', 100)))
            f = fr.convert('RGBA').resize(new, Image.LANCZOS)
            frames.append(f)
        loop = im.info.get('loop', 0)
        frames[0].save(dst, 'GIF', save_all=True, append_images=frames[1:],
                       duration=durations, loop=loop, disposal=2, optimize=True)
    return True


def work(job):
    """(경로, 종류) → (경로, 앞 바이트, 뒤 바이트, 상태). 상태: changed · kept · error:<까닭>"""
    path, kind, (max_side, quality, gif_max_side) = job
    before = os.path.getsize(path)
    fd, tmp = tempfile.mkstemp(suffix=os.path.splitext(path)[1], dir=os.path.dirname(path))
    os.close(fd)
    try:
        if kind == 'jpg':
            _jpg(path, tmp, max_side, quality)
        elif kind == 'png':
            _png(path, tmp, max_side)
        else:
            if not _gif(path, tmp, gif_max_side):
                return path, before, before, 'kept'
        after = os.path.getsize(tmp)
        if after < before * (1 - MIN_SAVING):
            os.replace(tmp, path)
            tmp = None
            return path, before, after, 'changed'
        return path, before, before, 'kept'
    except Exception as e:  # 그림 하나가 깨져도 빌드는 계속
        return path, before, before, f'error:{type(e).__name__}: {e}'
    finally:
        if tmp and os.path.exists(tmp):
            os.remove(tmp)


def dir_size(root):
    return sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(root) for f in fs)


def main():
    ap = argparse.ArgumentParser(description='dist 안 그림 줄이기(배포 전용)')
    ap.add_argument('dist')
    ap.add_argument('--gif', action='store_true', help='GIF 도 줄인다(기본 끔)')
    ap.add_argument('--max-side', type=int, default=MAX_SIDE, help=f'JPG · PNG 긴 변 상한(기본 {MAX_SIDE})')
    ap.add_argument('--quality', type=int, default=JPG_QUALITY, help=f'JPG 품질(기본 {JPG_QUALITY})')
    ap.add_argument('--gif-max-side', type=int, default=GIF_MAX_SIDE, help=f'GIF 긴 변 상한(기본 {GIF_MAX_SIDE})')
    ap.add_argument('--jobs', type=int, default=os.cpu_count() or 2)
    a = ap.parse_args()
    opts = (a.max_side, a.quality, a.gif_max_side)

    kinds = {'.jpg': 'jpg', '.jpeg': 'jpg', '.png': 'png'}
    if a.gif:
        kinds['.gif'] = 'gif'
    jobs = []
    for d, _, fs in os.walk(a.dist):
        for f in fs:
            k = kinds.get(os.path.splitext(f)[1].lower())
            if k:
                jobs.append((os.path.join(d, f), k, opts))

    total_before = dir_size(a.dist)
    changed = kept = errors = 0
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        for path, b, af, st in ex.map(work, jobs, chunksize=8):
            if st == 'changed':
                changed += 1
            elif st == 'kept':
                kept += 1
            else:
                errors += 1
                print(f'건너뜀 {os.path.relpath(path, a.dist)} — {st[6:]}', file=sys.stderr)
    total_after = dir_size(a.dist)
    mib = 1024 * 1024
    print(f'slim_dist(긴 변 {a.max_side} · 품질 {a.quality}' + (f' · GIF {a.gif_max_side}' if a.gif else '') + f'): {total_before / mib:.1f} → {total_after / mib:.1f} MiB · '
          f'바꾼 {changed} 장 · 그대로 {kept} 장 · 건너뛴 {errors} 장 (그림 {len(jobs)} 장)')


if __name__ == '__main__':
    main()
