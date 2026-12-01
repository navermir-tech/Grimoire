"""마스코트 후보를 문서 사이트에 올린다 — raw/<id>.png → docs/public/art/mascot/<id>.jpg + 비교 그림 + docs/art/mascot-concepts.md

    python -X utf8 art/mascot/publish.py

확정(2026-11-30, 카벙클 시안 C → 우리 고유 종): make_prompts_c.py 의 JOBS · REVIEW · NAMES · LORE → mc_*.jpg(원본 크기) · 아이콘 크기 시험 mascot-c-icon-sizes.jpg · mascot-c-icon-head-sizes.jpg · 쳐낸 그림 mascot-c-cut.jpg.
v5(2026-11-27, 섬네일 탐색): make_prompts_v5.py 의 THUMBS · IDEAS_CUT · REVIEW. 보드 mascot-board-v5.jpg(남긴 것만, 번호 + 이름) · 실루엣 mascot-board-v5-silhouette.jpg · 쳐낸 섬네일 mascot-board-v5-cut.jpg.
   2차(17~32): THUMBS_R2 · IDEAS_CUT_R2 · REVIEW_R2 → mascot-board-v5b.jpg · mascot-board-v5b-silhouette.jpg · mascot-board-v5b-cut.jpg.
   3차(33~48, 전령 새): THUMBS_R3 · IDEAS_CUT_R3 · REVIEW_R3 → mascot-board-v5c.jpg · mascot-board-v5c-silhouette.jpg · mascot-board-v5c-cut.jpg.
   4차(49~64, 까치류 · 물까치 베이스): THUMBS_R4 · IDEAS_CUT_R4 · REVIEW_R4 → mascot-board-v5d.jpg · mascot-board-v5d-silhouette.jpg · mascot-board-v5d-cut.jpg.
v4(반려 2026-11-27, 톤 축): make_prompts_v4.py 의 TONES · CANDIDATES · REJECTED. 비교 그림 mascot-compare-v4.jpg(3 × 3 — 비색이 3안 + 새 후보 6).
v3(반려 2026-11-21, 한국 신화에서 출발 · 귀여움에 치중): make_prompts_v3.py — 페이지에서 접힘. 비교 그림 mascot-compare-v3.jpg.
v2(2026-11-20, 고리 먼저): make_prompts.py 의 CANDIDATES · REJECTED. 비교 그림 mascot-compare.jpg(4 × 2).
v1(반려, 2026-11-19): make_prompts_v1.py 의 DIRECTIONS — 페이지 아래 「옛 판(반려)」 접힘, 비교 그림 mascot-compare-v1.jpg.
문서 그림은 LFS 가 아니므로 JPG(가로 1536, 품질 85)로 줄인다.
"""
import html
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from make_prompts import CANDIDATES, REJECTED  # noqa: E402
from make_prompts_v3 import CANDIDATES as V3, REJECTED as V3_REJECTED  # noqa: E402
from make_prompts_v4 import CANDIDATES as V4, REJECTED as V4_REJECTED, TONES  # noqa: E402
from make_prompts_v5 import THUMBS as V5, IDEAS_CUT as V5_IDEAS_CUT, REVIEW as V5_REVIEW, BOARD_ORDER as V5_ORDER  # noqa: E402
from make_prompts_v5 import THUMBS_R2 as V5B, IDEAS_CUT_R2 as V5B_IDEAS_CUT, REVIEW_R2 as V5B_REVIEW, BOARD_ORDER_R2 as V5B_ORDER  # noqa: E402
from make_prompts_v5 import THUMBS_R3 as V5C, IDEAS_CUT_R3 as V5C_IDEAS_CUT, REVIEW_R3 as V5C_REVIEW, BOARD_ORDER_R3 as V5C_ORDER  # noqa: E402
from make_prompts_v5 import THUMBS_R4 as V5D, IDEAS_CUT_R4 as V5D_IDEAS_CUT, REVIEW_R4 as V5D_REVIEW, BOARD_ORDER_R4 as V5D_ORDER  # noqa: E402
from make_prompts_v1 import DIRECTIONS as V1  # noqa: E402
import make_prompts_c as MC  # noqa: E402

OUT_IMG = os.path.join(ROOT, "docs", "public", "art", "mascot")
OUT_MD = os.path.join(ROOT, "docs", "art", "mascot-concepts.md")
WIDTH, QUALITY = 1536, 85
FONT = "C:/Windows/Fonts/malgunbd.ttf"


def esc(text):
    return html.escape(text, quote=False).replace("{{", "&#123;&#123;")


def cell(text):
    # 표 칸 — 세로 막대를 막는다.
    return text.replace("|", "\\|")


def publish_image(job, width=WIDTH):
    src = os.path.join(HERE, "raw", job + ".png")
    if not os.path.exists(src):
        return False
    image = Image.open(src).convert("RGB")
    if image.width > width:
        image = image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)
    image.save(os.path.join(OUT_IMG, job + ".jpg"), quality=QUALITY, optimize=True)
    return True


def compare(items, out, cols):
    """후보를 한 장에 — 칸 768 × 512 + 위 이름 띠. items = [(id, 띠 제목, 한 줄)]."""
    cw, ch, band = 768, 512, 64
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cw * cols, (ch + band) * rows), (236, 232, 226))
    draw = ImageDraw.Draw(sheet)
    big = ImageFont.truetype(FONT, 28)
    small = ImageFont.truetype(FONT.replace("malgunbd", "malgun"), 18)
    for i, (job, title, line) in enumerate(items):
        x, y = (i % cols) * cw, (i // cols) * (ch + band)
        draw.rectangle([x, y, x + cw, y + band], fill=(38, 34, 52))
        draw.text((x + 16, y + 6), title, font=big, fill=(245, 230, 190))
        draw.text((x + 16, y + 38), line, font=small, fill=(200, 196, 214))
        src = os.path.join(HERE, "raw", job + ".png")
        if os.path.exists(src):
            im = Image.open(src).convert("RGB")
            im.thumbnail((cw, ch), Image.LANCZOS)
            sheet.paste(im, (x + (cw - im.width) // 2, y + band + (ch - im.height) // 2))
        else:
            draw.text((x + cw // 2 - 50, y + band + ch // 2), "그림 없음", font=big, fill=(140, 140, 140))
        draw.rectangle([x, y, x + cw - 1, y + band + ch - 1], outline=(255, 255, 255), width=2)
    sheet.save(os.path.join(OUT_IMG, out), quality=QUALITY, optimize=True)


def board(items, out, cols, cw=576, ch=384, band=46):
    """v5 섬네일 보드 — 칸마다 번호 + 이름만. items = [(id, 제목)]."""
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cw * cols, (ch + band) * rows), (236, 232, 226))
    draw = ImageDraw.Draw(sheet)
    big = ImageFont.truetype(FONT, 26)
    for i, (job, title) in enumerate(items):
        x, y = (i % cols) * cw, (i // cols) * (ch + band)
        draw.rectangle([x, y, x + cw, y + band], fill=(38, 34, 52))
        draw.text((x + 14, y + 7), title, font=big, fill=(245, 230, 190))
        im = Image.open(os.path.join(HERE, "raw", job + ".png")).convert("RGB")
        im = im.resize((cw, round(im.height * cw / im.width)), Image.LANCZOS)
        top = max(0, (im.height - ch) // 2)
        sheet.paste(im.crop((0, top, cw, top + ch)), (x, y + band))
        draw.rectangle([x, y, x + cw - 1, y + band + ch - 1], outline=(255, 255, 255), width=2)
    sheet.save(os.path.join(OUT_IMG, out), quality=QUALITY, optimize=True)


def silhouette(job, size=(576, 384)):
    """흑백 실루엣 — 단색 회색 배경(가장자리 중앙값)과 색이 다른 픽셀을 몸으로 보고, 가장자리와 이어진 배경 밖은 메운다. 채도 없는 중간 회색(접지 그림자)은 뺀다 — 회색 · 크롬 몸은 일부가 빠질 수 있다."""
    from PIL import ImageChops, ImageFilter, ImageStat
    im = Image.open(os.path.join(HERE, "raw", job + ".png")).convert("RGB")
    im = im.resize((size[0], round(im.height * size[0] / im.width)), Image.LANCZOS)
    w, h = im.size
    border = Image.new("RGB", (w * 2 + h * 2, 4))
    for k, box in enumerate([(0, 0, w, 4), (0, h - 4, w, h)]):
        border.paste(im.crop(box), (k * w, 0))
    bg = tuple(int(v) for v in ImageStat.Stat(border).median)
    diff = ImageChops.difference(im, Image.new("RGB", im.size, bg)).convert("L")
    mask = diff.point(lambda v: 255 if v > 18 else 0)
    # 접지 그림자 = 채도 없는 중간 회색(배경보다 조금 어두움) — 몸에서 뺀다. 아주 어두운 검정 몸은 남는다.
    r, g, b = im.split()
    hi = ImageChops.lighter(ImageChops.lighter(r, g), b)
    lo = ImageChops.darker(ImageChops.darker(r, g), b)
    neutral = ImageChops.subtract(hi, lo).point(lambda v: 255 if v < 10 else 0)
    bgl = sum(bg) // 3
    midgray = im.convert("L").point(lambda v: 255 if bgl - 45 < v < bgl + 12 else 0)
    shadow = ImageChops.multiply(neutral, midgray)
    mask = ImageChops.subtract(mask, shadow).filter(ImageFilter.MedianFilter(5))
    # 가장자리와 이어진 배경만 지우고 나머지(몸 속 구멍 · 유리 · 옅은 색)는 메운다.
    pad = Image.new("L", (w + 2, h + 2), 0)
    pad.paste(mask, (1, 1))
    ImageDraw.floodfill(pad, (0, 0), 128)
    mask = pad.crop((1, 1, w + 1, h + 1)).point(lambda v: 0 if v == 128 else 255).filter(ImageFilter.MedianFilter(7))
    out = Image.new("RGB", im.size, (255, 255, 255))
    out.paste((20, 20, 20), mask=mask)
    top = max(0, (h - size[1]) // 2)
    return out.crop((0, top, size[0], top + size[1]))


def silhouette_board(items, out, cols, cw=576, ch=384, band=46):
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cw * cols, (ch + band) * rows), (255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    big = ImageFont.truetype(FONT, 26)
    for i, (job, title) in enumerate(items):
        x, y = (i % cols) * cw, (i // cols) * (ch + band)
        draw.text((x + 14, y + 7), title, font=big, fill=(60, 60, 60))
        sheet.paste(silhouette(job, (cw, ch)), (x, y + band))
        draw.rectangle([x, y, x + cw - 1, y + band + ch - 1], outline=(200, 200, 200), width=2)
    sheet.save(os.path.join(OUT_IMG, out), quality=QUALITY, optimize=True)


def short_hook(c):
    # 비교 그림 띠 — 고리의 따옴표 안 첫 문장.
    h = c["hook"].split("」")[0].lstrip("「")
    return h if len(h) <= 44 else h[:43] + "…"


def big(job, name):
    # v5 표의 이름 — 누르면 섬네일 원본(가로 1024)을 연다.
    return f"<a :href=\"withBase('/art/mascot/{job}.jpg')\" target=\"_blank\"><b>{esc(name)}</b></a>"


def shot(job, alt):
    # img src 에는 base(/Grimoire/)가 저절로 붙지만 a href 에는 안 붙는다 — withBase 로 붙인다.
    url = f"/art/mascot/{job}.jpg"
    return f"<a :href=\"withBase('{url}')\" target=\"_blank\"><img src=\"{url}\" alt=\"{alt}\" loading=\"lazy\"></a>"


STYLE = """<style>
.mascot-shot img { display: block; width: 100%; height: auto; border-radius: 8px; border: 1px solid var(--vp-c-divider); }
.mascot-old summary { cursor: pointer; font-weight: 600; }
.mascot-old .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 12px; margin-top: 12px; }
.mascot-old .grid img { display: block; width: 100%; height: auto; border-radius: 6px; }
.mascot-old .grid div { font-size: 13px; color: var(--vp-c-text-2); }
</style>"""




def candidate_sections(cands, have, level, extra=()):
    """후보마다 그림 + 표. extra = 표 맨 위에 더할 (이름, 키) — v3 의 「출발한 신화」."""
    L = []
    for i, c in enumerate(cands, 1):
        L += [f"{level} {i}. {c['title']} {{#{c['id']}}}", "", f"**{c['hook']}**", ""]
        if have[c["id"]]:
            L += ['<div class="mascot-shot">' + shot(c["id"], esc(c["title"])) + "</div>", ""]
        else:
            L += ["*(그림 없음)*", ""]
        L += ["| | |", "|---|---|"]
        for label, key in extra:
            L.append(f"| {label} | {cell(c[key])} |")
        L += [
            f"| 이름 후보 | {cell(' · '.join(c['names']))} |",
            f"| 대비 | {cell(c['contrast'])} |",
            f"| 그리모리와 닿는 곳 | {cell(c['tie'])} |",
            f"| 크기 | {cell(c['size'])} |",
            f"| 생김새(메시 · 재질) | {cell(c['form'])} |",
            f"| FX | {cell(c['fx'])} |",
            f"| **닮을 위험** | {cell(c['risk'])} |",
        ]
        if c.get("review"):
            L.append(f"| **그림 평가** | {cell(c['review'])} |")
        L.append("")
    return L


# 3차 흑백 실루엣 읽기(보드를 보고 쓴다)
SIL_R4 = '꼬리가 실루엣을 살렸다 — 3차에서는 새 실루엣끼리 닮았는데, 4차는 꼬리 모양만으로 칸이 갈린다: 50 라켓꼬리(깃대 끝 둥근 판 둘) · 57 리본꼬리(꼬인 리본) · 58 갈래꼬리(Y 자) · 55 코발트 까치 · 53 하늘유리 꼬리(바닥에 끌리는 긴 자락) · 52 하늘 까치 · 61 수다쟁이(위로 휜 꼬리) · 64 무리(같은 리듬의 꼬리 다섯). 51 붉은부리 · 54 물줄기꼬리 · 59 긴꼬리 · 60 유리라켓은 흰 끝 · 유리 · 물이라 자동 실루엣이 깨졌다(그림에서는 꼬리가 또렷하다). 63 짝은 엇갈린 꼬리가 고리 모양을 만든다 — 로고 모티프가 될 수 있지만 거의 좌우 대칭이다.'
SIL_R3 = '실루엣만으로 잘 남는 것은 37 비행운 매(몸 + 휜 비행운 한 획) · 39 종이날개 매 · 41 청유리 까치 · 42 먹점 까마귀 · 43 깃펜꼬리 까마귀 · 46 숯깃 봉 · 47 세깃 봉. 33 투덜 쇠올빼미 · 36 품 부엉이 · 44 놀리는 까마귀는 실루엣이 둥근 새 덩어리이고 소품(통 · 편지)도 사라져 매력이 표정 · 색에서 나온다. 34 무음깃 원숭이올빼미 · 38 유리깃 송골매 · 40 맴도는 황조롱이 · 45 다섯깃 봉은 반투명 깃 · 흔들림이라 자동 실루엣이 깨졌고, 45 는 유리 꼬리가 빠지면 꿩처럼 보인다. 새는 실루엣끼리 서로 닮기 쉽다 — 고른다면 다듬을 때 37 · 47 처럼 몸 밖으로 뻗는 한 획(비행운 · 꼬리 판)을 민다.'


def silhouette_light(src, close=5):
    """밝은 몸(흰 털 · 투명 날개)용 실루엣 — silhouette() 는 연회색 배경과 흰 털을 못 가른다. 배경보다 밝거나 · 색이 있거나 · 아주 어두운(먹빛 발) 픽셀을 몸으로,
    배경보다 조금 어두운 무채색(바닥 그림자)은 뺀다. 가장자리와 이어진 배경만 지우고 속은 메운다. 몸 = 검정(0)."""
    from PIL import ImageChops, ImageFilter
    im = src.filter(ImageFilter.GaussianBlur(2))
    w, h = im.size
    bgl = sum(im.getpixel((5, 5))) // 3
    lum = im.convert("L")
    r, g, b = im.split()
    sat = ImageChops.subtract(ImageChops.lighter(ImageChops.lighter(r, g), b), ImageChops.darker(ImageChops.darker(r, g), b))
    m = ImageChops.lighter(ImageChops.lighter(lum.point(lambda v: 255 if v > bgl + 5 else 0), sat.point(lambda v: 255 if v > 10 else 0)),
                           lum.point(lambda v: 255 if v < bgl - 55 else 0))
    # close — 배경과 거의 같은 밝은 털(정면 얼굴)이 틈을 만들면 크게(15) 닫는다. 온몸 포즈는 작게(5) — 크게 닫으면 머리 · 날개가 붙어 용처럼 보인다.
    m = m.filter(ImageFilter.MaxFilter(close)).filter(ImageFilter.MinFilter(close))
    pad = Image.new("L", (w + 2, h + 2), 0)
    pad.paste(m, (1, 1))
    ImageDraw.floodfill(pad, (0, 0), 128)
    m = pad.crop((1, 1, w + 1, h + 1)).point(lambda v: 0 if v == 128 else 255).filter(ImageFilter.MedianFilter(7))
    return Image.eval(m, lambda v: 255 - v)


def icon_sizes(job, out, close=5):
    """로고 · 아이콘 시험 — 실루엣(위 줄)과 색 그림(아래 줄)을 높이 256 · 128 · 64 · 32 · 16 px 로 줄여 한 장에."""
    src = Image.open(os.path.join(HERE, "raw", job + ".png")).convert("RGB")
    sil = silhouette_light(src, close)
    box = sil.point(lambda v: 255 if v < 128 else 0).getbbox()
    sil, col = sil.crop(box), src.crop(box)
    sizes, pad = [256, 128, 64, 32, 16], 24
    widths = [round(sil.width * h / sil.height) for h in sizes]
    sheet = Image.new("RGB", (sum(widths) + pad * (len(sizes) + 1), 256 * 2 + pad * 3), (255, 255, 255))
    x = pad
    for h, w in zip(sizes, widths):
        sheet.paste(sil.resize((w, h), Image.LANCZOS).convert("RGB"), (x, pad + 256 - h))
        sheet.paste(col.resize((w, h), Image.LANCZOS), (x, pad * 2 + 256 * 2 - h))
        x += w + pad
    sheet.save(os.path.join(OUT_IMG, out), quality=QUALITY, optimize=True)


def final_section():
    """확정 — 카벙클 시안 C 를 다듬은 우리 고유 종(2026-11-30)."""
    for j in MC.JOBS:
        publish_image(j["id"], 1774)
    for job in MC.REVIEW:
        publish_image(job, 1774)
    cut = sorted(job for job, (v, _) in MC.REVIEW.items() if v != "남김")
    if cut:
        board([(job, "× " + MC.CUT_TITLES.get(job, job)) for job in cut], "mascot-c-cut.jpg", min(len(cut), 2))
    icon_out = {"mc_icon": "mascot-c-icon-sizes", "mc_icon_head": "mascot-c-icon-head-sizes"}
    for job, out in icon_out.items():
        if os.path.exists(os.path.join(HERE, "raw", job + ".png")):
            icon_sizes(job, out + ".jpg", 15 if job == "mc_icon_head" else 5)
    titles = {j["id"]: j["title"] for j in MC.JOBS}
    L = [
        "## 확정 — 카벙클 시안 C 를 다듬은 우리 고유 종 {#final}",
        "",
        "사용자(2026-11-30) 「카벙클은 C좋은 것 같아. 그럼 C가 되면 더 이상 카벙클이 아닌거 아냐? C로해서 얘를 마스코트로 다듬으면 어때?」 — "
        "C 는 이제 카벙클이라기보다 **카벙클 전승에서 영감을 받은 우리 고유의 종**이다. 남은 것은 원전의 씨앗(동굴에서 보석이 등불처럼 빛나는 작은 짐승)뿐이고, "
        "보석 자리(이마 → 목 둘레 결정 깃) · 이야기(결코 잡히지 않음 → 계약하면 결정을 나눠 줌) · 패싯 날개 · 지느러미 꼬리가 바뀌었다. "
        "그래서 **새 고유 이름 젬냥(Gemew)** 을 붙이고([Q245](../spec/decisions#q245) ✅ 2026-11-30) 「카벙클」은 설정 속 한 줄 고리로만 남긴다 — 파이널판타지 카벙클과도 더 멀어진다. "
        "아래 v5 1~4차 · v4 · v3 · v2 · v1 은 고르지 않은 기록이다.",
        "",
        "원본 — [생물 콘셉트의 카벙클 시안 C](./creature-concepts#carbuncle-drafts)(품질 기준: 자연스러운 해부, 마법 재질 하나 = 결정):",
        "",
        "<div class=\"mascot-shot\"><a :href=\"withBase('/art/creatures/carbuncle-c.jpg')\" target=\"_blank\"><img src=\"/art/creatures/carbuncle-c.jpg\" alt=\"카벙클 시안 C 원본\" loading=\"lazy\"></a></div>",
        "",
        "**생김새(모든 그림 공통)** — 몸길이 0.4 m(꼬리 빼고, 고양이만 함) · 여우와 고양이 사이의 날씬한 네발 짐승 · 은백 긴 털, 먹빛 발 · 귀 안 · "
        "호박색 눈 · 가장자리가 지느러미 막처럼 투명한 큰 귀 · **목둘레 패싯 결정 깃(연분홍 · 연초록 — 유일한 마법 재질, 기분 따라 빛)** · "
        "부챗살 사이가 보석 깎은 면 같은 무지갯빛 수정 판인 **날개 여섯(한쪽 셋 — [Q246](../spec/decisions#q246) 확정, 3D · 리깅은 [젬냥 3D](./mascot-3d))** · 끝이 두 갈래 투명 지느러미인 흰 털 꼬리. 이마 보석 없음. 정본 `art/mascot/make_prompts_c.py`.",
        "",
        "### 설정 {#final-lore}",
        "",
        esc(MC.LORE),
        "",
        "세계와의 관계는 [Q247](../spec/decisions#q247) 답(2026-11-30): **야생 생물로는 나오지 않고, 계약도 안 했는데 플레이어를 따라다니며 돕는 동행**이다. 어떤 파크툼으로도 계약 확률 0, 정식 계약은 이야기로 맺고 그 뒤 성장이 열린다 — 역할 · 성장 · 멀티 설계는 [젬냥 동행](../spec/companion). 2026-12-01 답(Q248 ~ Q264): 계약 전에는 선물 물어 오기 · **목소리로** 알리기(젬냥은 사람 말을 한다) · 곁잠(배 위에서 자는 연출만), 삐침은 표정 · 대사로만, 성장 트리는 외형과 무관하고 외형은 스킨 · 옷(BM), 3D 는 최고 품질로 — [젬냥 3D](./mascot-3d).",
        "",
        "### 이름 — 젬냥 · Gemew {#final-names}",
        "",
        "**2026-11-30 사용자 결정**([Q245](../spec/decisions#q245) ✅): 「마스코트 이름 '젬냥' 으로하고 영문 표기는 Gemew (제뮤) 라고 할게. 혹시 겹치는 이름이 있는지 검색해서 확인해봐.」 — "
        "**젬냥** = 젬(보석 · 결정) + 냥(고양이). 영문 **Gemew**(「제뮤」) = gem + mew(고양이 울음) — 소리를 옮기지 않고 뜻을 살린 영문 이름([Q227](../spec/decisions#q227) 원칙). "
        "「젬냥」은 종 이름이자 마스코트 이름이다 — 플레이어가 자기 젬냥에게 따로 이름을 지어 주는 것([Q248](../spec/decisions#q248) 제안)은 그대로.",
        "",
        "**겹침 검색(2026-11-30)** — 웹에서 볼 수 있는 범위만 봤다. **정식 상표 조사가 아니다** — 출시 전에 변리사 조사 또는 KIPRIS · USPTO · EUIPO · WIPO 에서 상품 분류(9 · 28 · 41류)별로 다시 본다.",
        "",
        "| 이름 | 어디서 · 무엇을 | 찾은 것 | 판단 |",
        "|---|---|---|---|",
    ]
    L += [f"| **{esc(n)}** | {cell(w)} | {cell(f)} | {cell(j)} |" for n, w, f, j in MC.NAME_CHECK]
    L += ["", "**정리 — 젬냥: 겹침 없음. Gemew: 상표 · 게임 겹침은 없고, 비슷한 것 셋(포켓몬 뮤 팬아트 · gemew.com · 개인 계정) — 위험은 포켓몬 연상이 중간, 나머지는 낮음.**", "",
          MC.NAME_MEW, "", MC.NAME_READ, "",
          "#### 2차 이름 후보(기록 — 고르지 않음) {#final-names-r2}",
          "",
          "**2차(2026-11-30)** — 사용자 「이름은 다시 추천해줘」: 1차 일곱(" + " · ".join(MC.NAMES_REJECTED) + ")은 반려. 새 정체성(계약도 안 했는데 졸졸 따라오는 고양이 같은 결정 날개 생물, 마음을 나눈 상대와만 계약)에 맞게 짧고 부르기 쉬운 이름으로 다시 골랐다. "
        "웹 검색으로 유명 IP · 상표 겹침을 1차로 확인했다 — 출시 전에 KIPRIS · USPTO · EUIPO 상표 검색이 따로 필요하다.",
        "",
          "| 한국어 | 영어 | 뜻 · 고리 | 어감 | 웹 확인 |",
          "|---|---|---|---|---|",
          ]
    L += [f"| **{esc(k)}** | {esc(e)} | {cell(esc(m))} | {cell(esc(f))} | {cell(esc(c))} |" for k, e, m, f, c in MC.NAMES]
    L += ["", "쳐낸 이름: " + " · ".join(f"{esc(n)}({esc(w)})" for n, w in MC.NAMES_CUT) + ".", "", "그때의 제안 — " + MC.NAME_PICK, ""]
    for j in MC.JOBS:
        job = j["id"]
        if not os.path.exists(os.path.join(HERE, "raw", job + ".png")):
            continue
        L += [f"### {titles[job]} {{#{job.replace('_', '-')}}}", "",
              '<div class="mascot-shot">' + shot(job, titles[job]) + "</div>", ""]
        if job in icon_out:
            L += ["작게 줄여도 읽히나 — 위 줄 실루엣 · 아래 줄 색 그림, 높이 256 · 128 · 64 · 32 · 16 px:", "",
                  '<div class="mascot-shot">' + shot(icon_out[job], titles[job] + " 크기 시험") + "</div>", ""]
        if job in MC.REVIEW:
            L += ["**자체 평가** — " + esc(MC.REVIEW[job][1]), ""]
    if cut:
        L += ["### 쳐낸 그림 {#final-cut}", "", '<div class="mascot-shot">' + shot("mascot-c-cut", "쳐낸 그림") + "</div>", "",
              "| 그림 | 쳐낸 까닭 |", "|---|---|"]
        L += [f"| {big(job, MC.CUT_TITLES.get(job, job))} | {cell(esc(MC.REVIEW[job][1]))} |" for job in cut]
        L += [""]
    return L


def main():
    os.makedirs(OUT_IMG, exist_ok=True)
    have = {c["id"]: publish_image(c["id"]) for c in CANDIDATES + V3 + V4}
    have.update({t["id"]: publish_image(t["id"], 1024) for t in V5})
    by_id = {t["id"]: t for t in V5}
    keep = [by_id[i] for i in V5_ORDER]
    assert all(V5_REVIEW[t["id"]][0] == "남김" for t in keep) and len(keep) == sum(v[0] == "남김" for v in V5_REVIEW.values())
    cut = [t for t in V5 if V5_REVIEW[t["id"]][0] != "남김"]
    board([(t["id"], f"{i}. {t['name']}") for i, t in enumerate(keep, 1)], "mascot-board-v5.jpg", 4)
    silhouette_board([(t["id"], f"{i}. {t['name']}") for i, t in enumerate(keep, 1)], "mascot-board-v5-silhouette.jpg", 4)
    if cut:
        board([(t["id"], f"× {t['name']}") for t in cut], "mascot-board-v5-cut.jpg", 4)
    have.update({t["id"]: publish_image(t["id"], 1024) for t in V5B})
    by_id_b = {t["id"]: t for t in V5B}
    keep_b = [by_id_b[i] for i in V5B_ORDER]
    assert all(V5B_REVIEW[t["id"]][0] == "남김" for t in keep_b) and len(keep_b) == sum(v[0] == "남김" for v in V5B_REVIEW.values())
    cut_b = [t for t in V5B if V5B_REVIEW[t["id"]][0] != "남김"]
    first = len(keep) + 1
    board([(t["id"], f"{i}. {t['name']}") for i, t in enumerate(keep_b, first)], "mascot-board-v5b.jpg", 4)
    silhouette_board([(t["id"], f"{i}. {t['name']}") for i, t in enumerate(keep_b, first)], "mascot-board-v5b-silhouette.jpg", 4)
    if cut_b:
        board([(t["id"], f"× {t['name']}") for t in cut_b], "mascot-board-v5b-cut.jpg", 4)
    have.update({t["id"]: publish_image(t["id"], 1024) for t in V5C})
    by_id_c = {t["id"]: t for t in V5C}
    keep_c = [by_id_c[i] for i in V5C_ORDER]
    assert all(V5C_REVIEW[t["id"]][0] == "남김" for t in keep_c) and len(keep_c) == sum(v[0] == "남김" for v in V5C_REVIEW.values())
    assert set(V5C_REVIEW) == set(by_id_c)
    cut_c = [t for t in V5C if V5C_REVIEW[t["id"]][0] != "남김"]
    first_c = len(keep) + len(keep_b) + 1
    board([(t["id"], f"{i}. {t['name']}") for i, t in enumerate(keep_c, first_c)], "mascot-board-v5c.jpg", 4)
    silhouette_board([(t["id"], f"{i}. {t['name']}") for i, t in enumerate(keep_c, first_c)], "mascot-board-v5c-silhouette.jpg", 4)
    if cut_c:
        board([(t["id"], f"× {t['bird']} · {t['name']}") for t in cut_c], "mascot-board-v5c-cut.jpg", 4)
    have.update({t["id"]: publish_image(t["id"], 1024) for t in V5D})
    by_id_d = {t["id"]: t for t in V5D}
    keep_d = [by_id_d[i] for i in V5D_ORDER]
    assert all(V5D_REVIEW[t["id"]][0] == "남김" for t in keep_d) and len(keep_d) == sum(v[0] == "남김" for v in V5D_REVIEW.values())
    assert set(V5D_REVIEW) == set(by_id_d)
    cut_d = [t for t in V5D if V5D_REVIEW[t["id"]][0] != "남김"]
    first_d = first_c + len(keep_c)
    board([(t["id"], f"{i}. {t['name']}") for i, t in enumerate(keep_d, first_d)], "mascot-board-v5d.jpg", 4)
    silhouette_board([(t["id"], f"{i}. {t['name']}") for i, t in enumerate(keep_d, first_d)], "mascot-board-v5d-silhouette.jpg", 4)
    if cut_d:
        board([(t["id"], f"× {t['name']}") for t in cut_d], "mascot-board-v5d-cut.jpg", 4)
    compare([(c["id"], f"{i}. {c['title'].split(' · ')[0]} — {c['tone']}" + (" (와일드카드)" if c.get("wild") else ""),
              "같은 고리 — " + c["contrast"] if c["id"].startswith("bisaek") else short_hook(c))
             for i, c in enumerate(V4, 1)], "mascot-compare-v4.jpg", 3)
    compare([(c["id"], f"{i}. {c['title']}", short_hook(c)) for i, c in enumerate(CANDIDATES, 1)], "mascot-compare.jpg", 4)
    doodle = next(c for c in CANDIDATES if c["id"] == "doodle")
    compare([(c["id"], f"{i}. {c['title']}", short_hook(c)) for i, c in enumerate(V3, 1)]
            + [("doodle", "비교 · v2 끄적이", short_hook(doodle))], "mascot-compare-v3.jpg", 3)
    L = [
        "---",
        "aside: false",
        "---",
        "",
        "# 마스코트 후보",
        "",
        "> 상태: **마스코트 확정 — 카벙클 시안 C 를 다듬은 우리 고유 종 · 외형 확정(날개 여섯) · 플레이어를 따라다니는 동행([설계](../spec/companion)) · 이름 젬냥 · Gemew(제뮤) — Q245 ✅** · 2026-11-30 · GPT 이미지(Codex CLI). 사용자 요청(2026-11-19) 「팰월드 까부냥, 포켓몬 피카츄처럼 게임 얼굴이 될 오리지널 마법 생물 — **오픈 베타에 꼭 넣는다**」.",
        ">",
        "> v1~v4 는 모두 반려됐다(아래 「반려에서 배운 것」). v5 는 후보만 바꾸지 않고 **방법을 바꿨다** — 설정 · 신화 · 고리 없이 생김새만, 한 칸에 생물 하나를 같은 회색 스튜디오 · 같은 조명으로. 1~4차는 번호가 이어지는 한 풀이다(3차 뒤 까치류로 좁혔다).",
        ">",
        "> **2026-11-30 사용자 결정 — 마스코트는 [카벙클 시안 C](./creature-concepts#carbuncle-drafts)**([Q215](../spec/decisions#q215) · [Q220](../spec/decisions#q220) 확정). 「카벙클은 마스코트로 쓰지 않는다」(2026-11-20)와 v5 의 「여우 · 카벙클 변형 금지」는 이 결정으로 풀렸다 — C 는 카벙클 전승에서 영감을 받은 우리 고유의 종이라 새 이름 **젬냥(Gemew)** 을 붙였다. 까치류(41 · 49~64)와 v1~v5 후보는 고르지 않은 기록으로 남긴다. 다듬은 그림 · 이름 후보 · 설정은 바로 아래 「확정」.",
        "",
        "<script setup>",
        "import { withBase } from 'vitepress'  // 그림 링크(href)는 base(/Grimoire/)가 저절로 붙지 않는다",
        "</script>",
        "",
        STYLE,
        "",
    ] + final_section() + [
        "## 반려에서 배운 것 {#lessons}",
        "",
        "같은 길을 다시 걷지 않으려고 적는다. 사용자 말은 원문 그대로.",
        "",
        "| 판 | 무엇을 했나 | 반려 이유 | 다음 판에서 바꾼 것 |",
        "|---|---|---|---|",
        "| v1 (11-19) | 귀여운 동물 + 게임 소품 6개(책장귀 · 깃펜 도롱뇽 · 서클 나방 …) | 「너무 틀에 박힌 느낌」 — 여섯이 「실제 동물 + 붙인 소품 + 인형 비율」 한 공식 | 고리(행동 · 성격)를 먼저 쓰고 기준으로 쳐냄 |",
        "| v2 (11-20) | 고리 먼저 8개(불발이 · 끄적이 · 장미창 …) | 고르지 않음 — 사용자가 「해태 · 동양 마스코트」로 방향을 돌림 | 한국 신화에서 출발 |",
        "| v3 (11-20) | 한국 신화 8개(불먹이 · 몽당이 · 비색이 …) | 「너무 귀여운거에만 치중」 — 큰 머리 · 동그란 몸 · 웃는 얼굴 · 혀 내밀기 | 톤 축 7개로 나눔, 귀여움 금지 공식 |",
        "| v4 (11-21) | 톤 축 9개(비색이 3안 · 꾀깨비 · 별등 …) | 「촌스러운 느낌 · 억지로 설정에 끼워맞춘 느낌」 | **v5 — 방법을 바꿈** ↓ |",
        "",
        "v1~v4 를 관통한 원인과 v5 에서 바꾼 것:",
        "",
        "- **억지 설정** — 후보마다 「신화 하나 + 그리모리 시스템 하나 + 고리 한 줄」 체크리스트로 만들어, 설정 때문에 붙인 부위(비색이의 턱밑 빈 홈 · 활개의 활 몸 · 맺음의 손목 매듭 · 별등의 등 위 거점)가 생김새에 그대로 드러났다. → **생김새 먼저.** 신화 · 시스템 연결 · 고리는 필수가 아니고, 사용자가 생김새를 고른 뒤에 붙인다.",
        "- **촌스러움** — 전통 무늬를 몸에 그대로 붙였고(단청 · 청자 학 · 천마도 소용돌이 · 매듭 술), 장면이 과했고(번개 · 보름달 · 석양 · 금빛 역광), 렌더가 흔한 「AI 에픽 판타지」 톤이었다. → 주색 2~3 · 현대적 형태 언어 · 깨끗한 재질 · 무늬 최소. 한국 신화 출발은 필수가 아니다(쓰더라도 은근하게).",
        "- **장면이 디자인을 가렸다** — 큰 장면 일러스트라 배경 · 조명 · 손 소품이 생김새보다 먼저 보였다. → 캐릭터만, 단색 연회색 스튜디오, 모든 칸 같은 조명 · 같은 렌더, 보드 칸엔 번호 + 이름만.",
        "- **기준점** — 생물 작업 전체에서 사용자가 좋다고 한 것은 [카벙클 1차 A](./creature-concepts) 하나뿐: 자연스러운 해부, 마법 재질 하나(결정 날개)가 몸의 구조, 우아함과 귀여움 사이. 이것을 품질 기준으로 쓰되 여우 · 카벙클 변형은 금지(v5 당시 — 2026-11-30 사용자가 카벙클 C 를 마스코트로 정해 풀렸다).",
        "",
        "## v5 — 섬네일 탐색 {#v5}",
        "",
        f"설정 없이 생김새만 그렸다. 네 차례 — **1차 1~{len(keep)}** · **2차 {len(keep) + 1}~{len(keep) + len(keep_b)}** · **3차 전령 새 {first_c}~{first_c + len(keep_c) - 1}** · **4차 까치류 {first_d}~{first_d + len(keep_d) - 1}** — 번호가 이어지므로 한 풀로 보고 번호로 고르면 된다. 그린 뒤 아래 다섯 가지로 스스로 쳐내 기준을 넘는 것만 보드에 남겼다.",
        "",
        "1. 촌스러운가 — 전통 무늬를 그대로 붙였나, 디테일 과잉인가, 뻔한 조명인가",
        "2. 설정 때문에 붙인 부위가 있나",
        "3. 실루엣만 봐도 기억나나 — 흑백 실루엣으로 줄여 확인(아래 둘째 그림)",
        "4. 카벙클 1차 A 옆에 놓아도 버티나",
        "5. 유명 IP 와 닮았나 — 지브리 · 오카미 · 포켓몬 · 팰월드 · 투슬리스 · 오리 · 할로우 나이트 · 여우 · 카벙클",
        "",
        f"### 1차 (1~{len(keep)}) {{#v5-1}}",
        "",
        f"글로 {len(V5) + len(V5_IDEAS_CUT)}개를 쓰고 {len(V5_IDEAS_CUT)}개를 쳐낸 뒤 {len(V5)}개를 그려 {len(keep)}개를 남겼다. 몸 구조(네발 · 뱀형 · 새형 · 떠다니는 것 · 무정형 · 곤충형 · 반인형 · 물건 같은 것) · 크기(손바닥 ~ 2 m) · 색 · 재질 · 톤(귀여움 · 멋 · 신비 · 기묘)을 고루 나눴다.",
        "",
        '<div class="mascot-shot">' + shot("mascot-board-v5", "v5 마스코트 섬네일 보드 1차") + "</div>",
        "",
        "흑백 실루엣(배경 회색과 다른 픽셀을 몸으로 보고 속을 메웠다, 접지 그림자는 뺐다 — 회색 · 크롬 몸은 일부가 빠질 수 있다):",
        "",
        '<div class="mascot-shot">' + shot("mascot-board-v5-silhouette", "v5 섬네일 흑백 실루엣") + "</div>",
        "",
        "실루엣만으로 가장 잘 남는 것은 4 뿔고둥 · 6 리본 장어 · 8 벨벳 방울 · 10 구름깃 장다리새 · 15 모빌. 1 유리꼬리 족제비 · 2 물막 날다람쥐 · 5 호박 젤리 · 11 털뱀은 실루엣만으로는 평범하고 매력이 재질(유리 꼬리 · 물 막 · 젤 속 뼈대 · 털)에서 나온다 — 고른다면 다듬을 때 실루엣을 더 민다. 13 수은 세발이는 크롬이 배경을 비춰 자동 실루엣이 깨졌다.",
        "",
        "| # | 이름(누르면 큰 그림) | 몸 구조 | 톤 | 크기 | 주색 | 평가 |",
        "|---|---|---|---|---|---|---|",
    ]
    for i, t in enumerate(keep, 1):
        L.append(f"| {i} | {big(t['id'], t['name'])} | {t['body']} | {t['tone']} | {cell(t['size'])} | {cell(t['palette'])} | {cell(V5_REVIEW[t['id']][1])} |")
    L += [
        "",
        f"#### 1차 — 그린 뒤 쳐낸 섬네일 {len(cut)}개",
        "",
    ]
    if cut:
        L += ['<div class="mascot-shot">' + shot("mascot-board-v5-cut", "v5 에서 쳐낸 섬네일") + "</div>", "",
              "| 이름 | 몸 구조 | 쳐낸 까닭 |", "|---|---|---|"]
        for t in cut:
            L.append(f"| {big(t['id'], t['name'])} | {t['body']} | {cell(V5_REVIEW[t['id']][1])} |")
    L += [
        "",
        f"#### 1차 — 글에서 쳐낸 아이디어 {len(V5_IDEAS_CUT)}개",
        "",
        "| 아이디어 | 쳐낸 까닭 |",
        "|---|---|",
    ]
    L += [f"| {cell(n)} | {cell(w)} |" for n, w in V5_IDEAS_CUT]
    last = len(keep) + len(keep_b)
    L += [
        "",
        f"### 2차 ({len(keep) + 1}~{last}) {{#v5-2}}",
        "",
        f"사용자 「다른 안도 뽑아줘」(1차는 그대로 두고 풀을 넓힘). 1차에 많던 「실제 동물 + 마법 재질 한 군데」 · 물건 같은 것 대신 세 방향을 더 넣었다 — ① **마법이 몸 자체**(잉크 · 비눗막 · 그림자 · 털실 · 눈 · 물 · 꽃잎 · 빛 점 같은 현상 · 재질이 몸이 된 생물, 뻔한 정령은 쳐냄) ② **성격이 보이는 포즈 · 표정**(1차는 모두 무표정 측면) ③ 1차에 없던 **몸 구조**(다리 여럿 · 껍데기 속 · 군체 · 두 몸 한 쌍 · 걷는 식물). 연출은 1차와 같은 회색 스튜디오 · 같은 조명. 글로 {len(V5B) + len(V5B_IDEAS_CUT)}개 → {len(V5B_IDEAS_CUT)}개 쳐냄 → {len(V5B)}개 그림 → {len(keep_b)}개 남김.",
        "",
        '<div class="mascot-shot">' + shot("mascot-board-v5b", "v5 마스코트 섬네일 보드 2차") + "</div>",
        "",
        '<div class="mascot-shot">' + shot("mascot-board-v5b-silhouette", "v5 2차 섬네일 흑백 실루엣") + "</div>",
        "",
        "실루엣만으로 잘 남는 것은 17 큰그림자 생쥐(그림자가 실루엣의 주인공) · 18 한줄 고양이 · 19 먹구름 양 · 22 잉크 수달 · 27 뜨개 문어 · 28 호두 속 겁쟁이 · 32 뿌리 이끼공. 21 거울깃 허세새 · 29 콩알 무리곰 · 30 병 속 반딧불 · 31 물방울 사슬은 거울 · 유리 · 옅은 회색이라 자동 실루엣이 깨졌다(그림에서는 형태가 읽힌다).",
        "",
        "| # | 이름(누르면 큰 그림) | 몸 구조 | 톤 | 크기 | 주색 | 평가 |",
        "|---|---|---|---|---|---|---|",
    ]
    for i, t in enumerate(keep_b, len(keep) + 1):
        L.append(f"| {i} | {big(t['id'], t['name'])} | {t['body']} | {t['tone']} | {cell(t['size'])} | {cell(t['palette'])} | {cell(V5B_REVIEW[t['id']][1])} |")
    L += ["", f"#### 2차 — 그린 뒤 쳐낸 섬네일 {len(cut_b)}개", ""]
    if cut_b:
        L += ['<div class="mascot-shot">' + shot("mascot-board-v5b-cut", "v5 2차에서 쳐낸 섬네일") + "</div>", "",
              "| 이름 | 몸 구조 | 쳐낸 까닭 |", "|---|---|---|"]
        for t in cut_b:
            L.append(f"| {big(t['id'], t['name'])} | {t['body']} | {cell(V5B_REVIEW[t['id']][1])} |")
    L += ["", f"#### 2차 — 글에서 쳐낸 아이디어 {len(V5B_IDEAS_CUT)}개", "", "| 아이디어 | 쳐낸 까닭 |", "|---|---|"]
    L += [f"| {cell(n)} | {cell(w)} |" for n, w in V5B_IDEAS_CUT]
    last_c = first_c + len(keep_c) - 1
    n_prop = sum(1 for t in keep_c if t.get("prop"))
    L += [
        "",
        f"### 3차 — 전령 새 ({first_c}~{last_c}) {{#v5-3}}",
        "",
        "사용자 「부엉이, 매, 까마귀 같은 새는 어때? 전령 느낌. 봉황도 괜찮고. 한번 그려봐」 — 이번엔 사용자가 **역할(전령)** 을 정했다. 역할이 억지가 되지 않게 설정 부위를 붙이지 않고 **생김새 · 자세**(날렵함 · 경계 · 멀리서 소식을 물고 오는 위엄)로 읽히게 했다. "
        f"새마다 7안(자연 + 마법 재질 하나 · 위엄 · 우아 · 성격 · 단순한 아이콘형)을 그려 4안씩 남겼다 — 한 줄에 한 새(부엉이 · 매 · 까마귀 · 봉황). 소품(봉인 편지 · 전령 통 · 끈)은 일부에만 작게 하나 — 남긴 {len(keep_c)} 가운데 {n_prop}개, 나머지는 몸만으로 읽혀야 한다. "
        "봉황은 단청 · 구름 무늬 · 금박을 몸에 붙이지 않고 현대 형태 언어로 다시 해석했고, 대통령 봉황 문장 같은 정면 대칭 구도는 피했다. "
        f"연출은 1 · 2차와 같은 회색 스튜디오 · 같은 조명. 글로 {len(V5C) + len(V5C_IDEAS_CUT)}개 → {len(V5C_IDEAS_CUT)}개 쳐냄 → {len(V5C)}개 그림 → {len(keep_c)}개 남김.",
        "",
        '<div class="mascot-shot">' + shot("mascot-board-v5c", "v5 마스코트 섬네일 보드 3차 전령 새") + "</div>",
        "",
        '<div class="mascot-shot">' + shot("mascot-board-v5c-silhouette", "v5 3차 섬네일 흑백 실루엣") + "</div>",
        "",
        SIL_R3,
        "",
        "전령 새는 유명 IP 가 많아 다섯째 체크를 넓혔다 — 해리 포터(헤드위그 · 부엉이 우편 · 폭스), 듀오링고, 오리의 쿠, 왕좌의 게임 전령 까마귀, 후긴 · 무닌, 디아발, 어쌔신 크리드 독수리, FF · 엑스맨 피닉스, 포켓몬 새(나몰빼미 · 모크나이퍼 · 야부엉 · 니로우 · 돈크로우 · 아머까오 · 파이어로 · 칠색조 · 파이어), 트위터 파랑새, 대통령 봉황 문장.",
        "",
        "| # | 새 | 이름(누르면 큰 그림) | 결 | 톤 | 크기 | 주색 | 소품 | 평가 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for i, t in enumerate(keep_c, first_c):
        L.append(f"| {i} | {t['bird']} | {big(t['id'], t['name'])} | {t['axis']} | {t['tone']} | {cell(t['size'])} | {cell(t['palette'])} | {cell(t.get('prop', '—'))} | {cell(V5C_REVIEW[t['id']][1])} |")
    L += [
        "",
        "**명단과의 관계** — [지역별 생물 명단](../spec/creature-roster)에 이미 비슷한 새가 있다: **봉황**(빛의 성소 전설, 날개 폭 12 m) · **볕까마귀**(삼족오의 작은 친척, 다리 셋 까마귀 무리, 반짝이는 것을 물어 오는 채집 일꾼) · **스트릭스 올빼미**(보랏빛 눈의 협곡 정찰 올빼미) · **번개매**(천둥새 혈통, 날개 폭 5 m 비행 탈것) · **재깃새**(불사조의 작은 친척, 재에서 깨어나는 참새). "
        "3차 안은 모두 이것들과 다른 몸으로 그렸다 — 까마귀는 다리 둘에 빛 · 불이 없고, 매는 손바닥 ~ 0.5 m 전령 크기, 부엉이는 보랏빛 눈 · 흑마법이 없다. 다만 봉황 안(45~48)은 같은 이름이고, 48 새침 봉은 그대로 「어린 봉황」, 46 숯깃 봉은 재깃새와 개념(재 · 숯 깃)이 겹친다. 겹침을 어떻게 할지는 [미결 Q229](../spec/decisions#q229).",
        "",
        f"#### 3차 — 그린 뒤 쳐낸 섬네일 {len(cut_c)}개",
        "",
    ]
    if cut_c:
        L += ['<div class="mascot-shot">' + shot("mascot-board-v5c-cut", "v5 3차에서 쳐낸 섬네일") + "</div>", "",
              "| 새 | 이름 | 결 | 쳐낸 까닭 |", "|---|---|---|---|"]
        for t in cut_c:
            L.append(f"| {t['bird']} | {big(t['id'], t['name'])} | {t['axis']} | {cell(V5C_REVIEW[t['id']][1])} |")
    L += ["", f"#### 3차 — 글에서 쳐낸 아이디어 {len(V5C_IDEAS_CUT)}개", "", "| 아이디어 | 쳐낸 까닭 |", "|---|---|"]
    L += [f"| {cell(n)} | {cell(w)} |" for n, w in V5C_IDEAS_CUT]
    last_d = first_d + len(keep_d) - 1
    n_prop_d = sum(1 for t in keep_d if t.get("prop"))
    L += [
        "",
        f"### 4차 — 까치류 · 물까치 베이스 ({first_d}~{last_d}) {{#v5-4}}",
        "",
        "사용자 「까치류로 해볼까? 물까치를 베이스로 해서 좀 이쁜 새들로 해보자.」 — 3차의 41 청유리 까치(우리 민속에서 까치 = 반가운 소식)를 기준점으로 방향을 좁혔다. "
        "베이스는 **물까치**(검은 모자 · 연회갈색 몸 · 하늘빛 날개 · 끝이 흰 긴 하늘빛 꼬리, 무리 지어 수다스러움). 사용자가 원한 것은 「예쁜 새」라 우아함 · 색 · **꼬리선**을 매력의 중심에 두고, 3차에서 새 실루엣끼리 닮았던 문제를 **긴 꼬리 하나**로 풀었다. "
        "변주 축 — 양식화(사실 → 스타일라이즈드 → 아이콘) · 마법 한 군데(유리 · 빛 · 결정 · 물 · 잉크 · 별가루 · 진주 · 서리 · 비취 중 하나만) · 색(물까치 하늘빛 기본 + 붉은부리파랑까치 · 대만파랑까치 · 녹색까치 · 스리랑카파랑까치 · 라켓꼬리 까치 · 까치에서 빌림) · 꼬리(계단식 · 라켓 · 리본 · 갈래) · 나이 · 성격 · 짝 · 무리. "
        f"소품(편지 · 전령 통)은 남긴 {len(keep_d)} 가운데 {n_prop_d}개만. 연출은 1~3차와 같은 회색 스튜디오 · 같은 조명. 글로 {len(V5D) + len(V5D_IDEAS_CUT)}개 → {len(V5D_IDEAS_CUT)}개 쳐냄 → {len(V5D)}개 그림 → {len(keep_d)}개 남김.",
        "",
        '<div class="mascot-shot">' + shot("mascot-board-v5d", "v5 마스코트 섬네일 보드 4차 까치류") + "</div>",
        "",
        '<div class="mascot-shot">' + shot("mascot-board-v5d-silhouette", "v5 4차 섬네일 흑백 실루엣") + "</div>",
        "",
        SIL_R4,
        "",
        "닮으면 안 되는 것(4차에 더함): 레귤러 쇼의 모르드개(파랑어치) · 케이팝 데몬 헌터스의 까치 · 트위터 파랑새 · 앵그리버드 파란 새 · 토론토 블루제이스 로고 · 포켓몬 새, 그리고 서울시 등 지자체 상징 새(까치) 같은 정면 대칭 문장 구도.",
        "",
        "| # | 베이스 | 이름(누르면 큰 그림) | 변주 | 톤 | 크기 | 주색 | 소품 | 평가 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for i, t in enumerate(keep_d, first_d):
        L.append(f"| {i} | {cell(t['base'])} | {big(t['id'], t['name'])} | {cell(t['axis'])} | {t['tone']} | {cell(t['size'])} | {cell(t['palette'])} | {cell(t.get('prop', '—'))} | {cell(V5D_REVIEW[t['id']][1])} |")
    L += [
        "",
        "**명단과의 관계** — [지역별 생물 명단](../spec/creature-roster)에 까치 · 물까치 · 어치는 없다. 가장 가까운 것은 같은 까마귀과의 **볕까마귀**(다리 셋 · 빛 · 반짝이는 것을 물어 오는 채집 일꾼)뿐이라, 까치류 마스코트는 새 종으로 들어간다([미결 Q229](../spec/decisions#q229)).",
        "",
        f"#### 4차 — 그린 뒤 쳐낸 섬네일 {len(cut_d)}개",
        "",
    ]
    if cut_d:
        L += ['<div class="mascot-shot">' + shot("mascot-board-v5d-cut", "v5 4차에서 쳐낸 섬네일") + "</div>", "",
              "| 베이스 | 이름 | 변주 | 쳐낸 까닭 |", "|---|---|---|---|"]
        for t in cut_d:
            L.append(f"| {cell(t['base'])} | {big(t['id'], t['name'])} | {cell(t['axis'])} | {cell(V5D_REVIEW[t['id']][1])} |")
    L += ["", f"#### 4차 — 글에서 쳐낸 아이디어 {len(V5D_IDEAS_CUT)}개", "", "| 아이디어 | 쳐낸 까닭 |", "|---|---|"]
    L += [f"| {cell(n)} | {cell(w)} |" for n, w in V5D_IDEAS_CUT]
    L += [
        "",
        "생김새 · 주색 · 크기의 정본은 `art/mascot/make_prompts_v5.py`(1차 `THUMBS` · `IDEAS_CUT` · `REVIEW`, 2차 `THUMBS_R2` · `IDEAS_CUT_R2` · `REVIEW_R2` — 2차는 `pose` 칸이 더 있다, 3차 `THUMBS_R3` · `IDEAS_CUT_R3` · `REVIEW_R3` — 3차는 `bird` · `axis` · `prop` 칸과 전령 · IP 줄 `R3_NOTE` 가 더 있다, 4차 `THUMBS_R4` · `IDEAS_CUT_R4` · `REVIEW_R4` — `base` · `group` 칸과 `R4_NOTE`). 연출(단색 회색 스튜디오 · 왼쪽 위 키 라이트 하나 · 역광 · 금빛 · 파티클 금지)은 모든 칸이 같은 `STYLE` 을 쓴다.",
        "",
        "## 옛 기준 (v2 ~ v4) {#old-criteria}",
        "",
        '<details class="mascot-old"><summary>v2 ~ v4 에서 쓴 기준 보기 — v5 는 2 · 3 · 5 와 v3 줄(신화 출발)을 필수로 두지 않는다</summary>',
        "",
        "그리기 전에 글로 통과시켰다(2026-11-20 메인 세션 정리). v2 · v3 · v4 공통.",
        "",
        "| # | 기준 |",
        "|---|---|",
        "| 1 | 「실제 동물 + 붙인 마법 소품」 금지 — 마법이 꾸밈이 아니라 몸의 구조이거나 존재 이유 |",
        "| 2 | **한 줄 고리** — 플레이어가 「걔 ○○한다?」 하고 남에게 말할 행동 · 성격 · 플레이어와의 관계 |",
        "| 3 | **대비 하나** — 귀여운데 이상하다 · 작은데 위험하다 · 아름다운데 묘하다(공포 아님) · 하찮은 것이 마법적이다 |",
        "| 4 | 실루엣으로 알아보고, 피카츄 · 이브이 · 까부냥 · 램볼 · 커비 · 토토로 · 파이널판타지 카벙클 · 모그리 등과 겹치지 않는다 |",
        "| 5 | 그리모리 정체성과 닿는다 — 마법서 · 서클 · 마나 · 파크툼 계약 · 마법탑 · 생존 |",
        "| 6 | 구현 가능성(몸은 메시 · 재질, 흩어지는 것은 FX)과 [아트 방향](../spec/art-direction)(회화적 3D 스타일라이즈드) |",
        "| v3 | 한국 신화에서 출발하되 원전을 그대로 옮기지 않는다 — 서양식 마법 세계(마탑 · 마법서 · 서클)와 섞고, 민화 · 단청의 색과 선은 2D 그림체가 아니라 **몸의 재질 · 무늬**(돌 · 쇠 · 싸리 · 청자 · 나전 · 먹 · 비단)로. 「해태」 그대로(해태제과 · 서울 해치) · 케이팝 데몬 헌터스의 민화 호랑이 · 까치 · 모코코 · 카카오 · 라인프렌즈 · 쿠키런과 겹치지 않고, 무속 · 종교 상징을 가볍게 쓰지 않는다 |",
        "| v4 | **귀여움이 중심이 아니어도 된다** — 마스코트는 「게임의 얼굴」이라 위엄 · 기묘 · 우아 · 멋 · 능청으로 끌 수 있다. 큰 머리 · 동그란 몸 · 큰 눈 · 활짝 웃는 얼굴 · 혀 내밀기 · 인형 비율 금지. 후보끼리 비율 · 크기(손바닥 ~ 40 m) · 실루엣 · 표정 · 빛이 겹치지 않게. 더 피할 것: 오카미 아마테라스 · 지브리(하쿠 · 사슴신 · 전반) · 드래곤 길들이기 투슬리스 · 오리 · 할로우 나이트 · 포켓몬 전설 · 팰월드 |",
        "",
        "그림은 시트가 아니라 **그 생물다운 순간 한 장**이다. 사람은 손 · 발 · 소매나 멀리 작은 실루엣만 보인다(크기 비교). 그린 뒤 「캡처해서 남에게 보여 주고 싶은가 · 카벙클 · 끄적이 옆에서 지지 않는가 · 신화를 그대로 옮기거나 또 동물 + 소품이 되지 않았는가 · **또 귀여움만인가**」로 스스로 평가해, 못 미친 그림은 다시 그렸다.",
        "",
        "",
        "</details>",
        "",
        "## 옛 판(반려) — v4 톤 축 후보 9개 (2026-11-21) {#v4}",
        "",
        '<details class="mascot-old"><summary>반려(2026-11-27): 촌스럽고 설정에 억지로 끼워맞춤. v4 보기 — 비색이 3안 · 별등 · 야광이 · 활개 · 꾀깨비 · 맺음 · 천마</summary>',
        "",
        "사용자 「마스코트 다른거 뽑아줘. 너무... 별로야. 다 좀 촌스러운 느낌도 들고 억지로 설정에 끼워맞춘 느낌까지 들어.」 정본은 `art/mascot/make_prompts_v4.py`.",
        "",
        "v3 여덟이 모두 「귀여움」 한 방향(큰 머리 · 동그란 몸 · 웃는 얼굴 · 혀 내밀기 · 인형 비율)이었다. 이번에는 톤 축을 먼저 정하고 축마다 고르게 나눴다. 비색이는 같은 이야기로 톤이 다른 3안, 새 후보 6개 가운데 귀여움이 매력의 중심인 것은 없다.",
        "",
        "| 톤 축 | 방향 | 후보 |",
        "|---|---|---|",
    ]
    for tone, direction in TONES:
        names = " · ".join(f"[{c['title']}](#{c['id']})" for c in V4 if c["tone"] == tone)
        L.append(f"| **{tone}** | {cell(direction)} | {names} |")
    L += [
        "",
        '<div class="mascot-shot">' + shot("mascot-compare-v4", "v4 톤 축 후보 9개 비교 — 비색이 3안과 새 후보 6") + "</div>",
        "",
        "| # | 후보 | 톤 축 | 출발 | 고리 — 「걔 ○○한다?」 | 대비 |",
        "|---|---|---|---|---|---|",
    ]
    for i, c in enumerate(V4, 1):
        L.append(f"| {i} | [**{c['title']}**](#{c['id']}) | {c['tone']} | {cell(c['myth'])} | {cell(c['hook'])} | {cell(c['contrast'])} |")
    L += [
        "",
        "비색이 3안이 함께 지키는 것 — 이야기(여의주가 없어 용이 못 된 이무기 · 동그란 것을 턱밑에 맞춰 보기 · 10서클에 용)와 「용이 되다 만」 표시: 턱밑의 **동그란 빈 홈**(여의주 자리) · 다 자라지 못한 뿔 · 몸 앞쪽에만 있는 용 비늘 · 돋다 만 앞발. v3 의 통통한 청자 뱀 인형 비율은 버렸다.",
        "",
    ]
    L += candidate_sections(V4, have, "####", extra=(("톤 축", "tone"), ("출발", "myth"), ("톤을 그림으로", "mood")))
    L += [
        f"#### v4 쳐낸 아이디어 — {len(V4_REJECTED)}개",
        "",
        f"톤 축마다 글로 쓴 {len(V4) + len(V4_REJECTED)}개 가운데 기준으로 쳐낸 것. 고리가 좋은 것은 남은 후보에 녹였다.",
        "",
        "| 아이디어 | 출발 | 톤 축 | 고리 | 쳐낸 까닭 |",
        "|---|---|---|---|---|",
    ]
    for name, myth, tone, hook, why in V4_REJECTED:
        L.append(f"| {cell(name)} | {cell(myth)} | {tone} | {cell(hook)} | {cell(why)} |")
    L += [
        "",
        "</details>",
        "",
        "## 옛 판(반려) — v3 한국 신화 후보 8개 (2026-11-20) {#v3}",
        "",
        '<details class="mascot-old"><summary>반려(2026-11-21): 귀여움에 치중 — 비색이 이야기만 살림. v3 보기 — 불먹이 · 쇠먹이 · 몽당이 · 비색이 · 우렁이 · 어둑이 · 보따리 · 불개</summary>',
        "",
        "사용자 「다별론데... 비색이는 스토리는 좋은데 생김새가 그닥이야. 너무 귀여운거에만 치중되어 있지 않아?」 — 여덟이 모두 큰 머리 · 동그란 몸 · 웃는 얼굴 · 혀 내밀기 · 인형 비율의 「귀여움」 한 방향이었다. 정본은 `art/mascot/make_prompts_v3.py`. 아홉째 칸은 비교용 v2 끄적이다.",
        "",
        '<div class="mascot-shot">' + shot("mascot-compare-v3", "v3 한국 신화 후보 8개와 v2 끄적이 비교") + "</div>",
        "",
        "| # | 후보 | 출발한 신화 | 고리 — 「걔 ○○한다?」 | 대비 |",
        "|---|---|---|---|---|",
    ]
    for i, c in enumerate(V3, 1):
        L.append(f"| {i} | [**{c['title']}**](#{c['id']}) | {cell(c['myth'])} | {cell(c['hook'])} | {cell(c['contrast'])} |")
    L.append("")
    L += candidate_sections(V3, have, "####", extra=(("출발한 신화", "myth"),))
    L += [
        f"#### v3 쳐낸 후보 — {len(V3_REJECTED)}개",
        "",
        f"한국 신화 · 민속에서 고리를 먼저 쓴 {len(V3) + len(V3_REJECTED)}개 가운데 기준으로 쳐낸 것.",
        "",
        "| 후보 | 출발한 신화 | 고리 | 쳐낸 까닭 |",
        "|---|---|---|---|",
    ]
    for name, myth, hook, why in V3_REJECTED:
        L.append(f"| {cell(name)} | {cell(myth)} | {cell(hook)} | {cell(why)} |")
    L += [
        "",
        "</details>",
        "",
        "## 옛 판 — v2 고리 먼저 쓴 후보 8개 (2026-11-20) {#v2}",
        "",
        '<details class="mascot-old"><summary>고르지 않음(사용자가 v3 「동양 마스코트」로 방향을 돌림). v2 보기 — 불발이 · 끄적이 · 갉작이 · 뒤집이 · 장미창 · 손그림자 · 도장이 · 안 깬 알</summary>',
        "",
        "v1 여섯이 모두 「귀여운 실제 동물 + 붙인 게임 소품 + 인형 비율」 한 공식이라 반려된 뒤, 고리부터 33개를 글로 쓰고 기준으로 쳐내 8개를 그렸다. 넷(불발이 · 갉작이 · 도장이 · 안 깬 알)은 첫 판을 버리고 다시 그렸다.",
        "",
        '<div class="mascot-shot">' + shot("mascot-compare", "v2 마스코트 후보 8개 비교") + "</div>",
        "",
        "| # | 후보 | 고리 — 「걔 ○○한다?」 | 대비 | 그리모리와 닿는 곳 |",
        "|---|---|---|---|---|",
    ]
    for i, c in enumerate(CANDIDATES, 1):
        L.append(f"| {i} | [**{c['title']}**](#{c['id']}) | {cell(c['hook'])} | {cell(c['contrast'])} | {cell(c['tie'])} |")
    L.append("")
    L += candidate_sections(CANDIDATES, have, "####")
    L += [
        f"#### v2 쳐낸 후보 — {len(REJECTED)}개",
        "",
        f"고리를 먼저 쓴 후보 {len(CANDIDATES) + len(REJECTED)}개 가운데 기준으로 쳐낸 것. 고리가 좋은 것은 남은 후보에 녹였다.",
        "",
        "| 후보 | 고리 | 쳐낸 까닭 |",
        "|---|---|---|",
    ]
    for name, hook, why in REJECTED:
        L.append(f"| {cell(name)} | {cell(hook)} | {cell(why)} |")
    L += [
        "",
        "</details>",
        "",
        "## 옛 판(반려) — v1 시안 6개 (2026-11-19)",
        "",
        '<details class="mascot-old"><summary>v1 보기 — 책장귀 · 깃펜 도롱뇽 · 서클 나방 · 꼬리등불 · 마나결정 천산갑 · 첨탑 소라게</summary>',
        "",
        "사용자 「너무 틀에 박힌 느낌」 — 여섯이 모두 「귀여운 실제 동물(털뭉치 · 도롱뇽 · 나방 · 다람쥐 · 천산갑 · 소라게) + 게임 소재 소품(책장 · 펜촉 · 마법진 · 등불 · 결정 · 탑) + 머리 : 몸 1 : 1 인형 비율」의 한 공식이었다. 정본은 `art/mascot/make_prompts_v1.py`.",
        "",
        '<div class="mascot-shot">' + shot("mascot-compare-v1", "v1 시안 6개 비교") + "</div>",
        '<div class="grid">',
    ]
    for d in V1:
        L.append(f"<div>{shot(d['id'], esc(d['title']))}{esc(d['title'])} — {esc(d['concept'])}</div>")
    L += [
        "</div>",
        "</details>",
        "",
        "## 만든 과정",
        "",
        "- 후보 · 프롬프트의 정본: v5 `art/mascot/make_prompts_v5.py`(`THUMBS` 섬네일 · `IDEAS_CUT` · `REVIEW` 자체 평가 · 모든 칸 같은 연출 `STYLE`, 보드 · 흑백 실루엣은 `publish.py` 의 `board` · `silhouette_board`), v4 `art/mascot/make_prompts_v4.py`(`TONES` 톤 축 · `CANDIDATES` · `REJECTED` · 귀여움 금지 공식을 넣은 `RULES`), v3 `art/mascot/make_prompts_v3.py`(`CANDIDATES` · `REJECTED` · 한국 신화 규칙 `KOREAN`), v2 `art/mascot/make_prompts.py`(`CANDIDATES` · `REJECTED` · 공통 `RULES` · `STYLE`), v1 `make_prompts_v1.py`. 프롬프트 `art/mascot/prompts/`, 이 페이지 · JPG · 비교 그림은 `art/mascot/publish.py`. 원본 PNG `art/mascot/raw/`(버린 첫 판은 `raw/rejected/`)는 git 에 올리지 않는다.",
        "- 그리기는 생물 콘셉트와 같은 `art/tools/run_codex_job.sh` — 그림 하나에 codex 세션 하나, 자기 세션 폴더의 그림인지 비교한다. 같은 파이프라인을 쓰는 다른 세션과 섞이지 않게 한 번에 2장까지만 돌렸다.",
        "",
    ]
    with open(OUT_MD, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L))
    print(f"그림 {sum(have.values())}/{len(have)} → {OUT_MD}")


if __name__ == "__main__":
    main()
