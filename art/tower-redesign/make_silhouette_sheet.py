"""실루엣 비례 안(Q368) 한 장 — blender_silhouette_options.py 결과를 원화와 나란히 + 숫자 표.

python -X utf8 art/tower-redesign/make_silhouette_sheet.py <블렌더 결과 폴더>
→ docs/public/art/tower-redesign/t3-silhouette-options.jpg
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
S = Path(sys.argv[1])
OUT = ROOT / "docs/public/art/tower-redesign/t3-silhouette-options.jpg"
fb = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24)
f = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 19)
fs = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 17)
W = Image.new("RGB", (1800, 2500), "white")
d = ImageDraw.Draw(W)
d.text((16, 10), "마법탑 실루엣 비례 안(Q368) — 남서 215° 에서 내려다봄(원화 외관 A 와 같은 쪽 · 3:2) · 회색 덩어리 · 빨간 막대 = 사람 1.8 m", fill=(20, 20, 30), font=fb)
tiles = [(ROOT / "docs/public/art/tower-redesign/ext-a2.jpg", "원화 외관 A(ext-a2)"), (S / "persp_now.png", "지금 뼈대"), (S / "persp_A.png", "가 · 치수 그대로 + 꾸밈 비례"),
         (S / "persp_B.png", "나 · 몸을 굵고 낮게"), (S / "persp_C.png", "다 · 기단을 넓게(Ø50)"), (S / "persp_D.png", "라 · 넓은 기단 + 낮은 몸")]
for i, (p, t) in enumerate(tiles):
    im = Image.open(p).convert("RGB").resize((600, 400))
    x, y = (i % 3) * 600, 52 + (i // 3) * 440
    W.paste(im, (x, y + 36))
    d.text((x + 8, y + 4), t, fill=(20, 20, 30), font=fb)
y0 = 52 + 880 + 10
d.text((16, y0), "정투영 옆모습(같은 축척) — 왼쪽부터 지금 · 가 · 나 · 다 · 라", fill=(20, 20, 30), font=fb)
W.paste(Image.open(S / "ortho_row.png").convert("RGB").resize((1800, 600)), (0, y0 + 36))
y = y0 + 36 + 610
rows = [("", "높이(혼천의 끝)", "기단 ÷ 몸 폭", "몸 높이 ÷ 폭", "몸 층(14 m ~)", "빠지거나 옮기는 방", "탑 둘레에 미치는 것", "다시 짓는 양"),
        ("원화 A", "—", "약 2.4", "약 1.4", "서너 층으로 보임", "—", "—", "—"),
        ("지금", "92 m", "1.5 ~ 1.7", "2.2", "11(14 ~ 64) + 등실", "—", "—", "—"),
        ("가", "97 m", "1.5 ~ 1.7", "2.2", "11 그대로", "망루 입구 59 → 14 m(테라스)", "없음", "평면 상수 · 꾸밈(고리 띠 2.6 m · 혼천의 Ø22 · 큰 창 7.5 m · 몸 유리창 줄)"),
        ("나", "약 75 m", "1.4", "1.1", "6(방 깊이 4 → 6.5 m)", "11 층 방을 6 층에 둘씩", "없음", "평면 LEVELS · 반지름 → 키트 · 배치 다시, 기숙사 등 자리"),
        ("다", "97 m", "2.0 ~ 2.3", "2.2", "11 그대로", "대홀이 넓어지거나 1층 바깥 고리 방", "비탈 Ø54 — 화단 · 장작 · 1판 헛간 · 통 옮김, 정문 계단 4 m 밖으로", "평면 · 키트 · 배치 + 둘레 배치 다시"),
        ("라", "약 79 m", "2.0 ~ 2.2", "1.5", "7(14 ~ 44) + 등실", "빈 층 · 서고 위층 · 공방 → 기단 바깥 고리, 스승의 방 → 서재 층", "다 와 같음", "평면 · 키트 · 배치 + 둘레 배치 다시")]
cw = [90, 160, 150, 150, 230, 330, 380, 310]
for r, row in enumerate(rows):
    x = 10
    for c, cell in enumerate(row):
        d.rectangle([x, y, x + cw[c], y + 66], outline=(190, 190, 190), fill=(245, 240, 228) if r == 0 else None)
        lines, cur = [], ""
        for ch in cell:
            if d.textlength(cur + ch, font=fs) > cw[c] - 12:
                lines.append(cur)
                cur = ch
            else:
                cur += ch
        lines.append(cur)
        for k, l in enumerate(lines[:3]):
            d.text((x + 6, y + 4 + k * 20), l, fill=(20, 20, 30), font=fs)
        x += cw[c]
    y += 66
d.text((16, y + 8), "원화 비례(그림에서 잼): 기단 폭 ÷ 몸 폭 약 2.4 · 몸 높이 ÷ 기단 높이 약 1.3 · 고리 띠 폭 ÷ 몸 폭 약 0.11 · 혼천의 지름 ÷ 등실 지름 약 1.5 · 큰 아치 창 폭 = 기단 높이의 약 0.5", fill=(20, 20, 30), font=f)
d.text((16, y + 36), "지금 뼈대: 고리 띠 0.64 m(몸 폭의 0.03) · 혼천의 Ø8(등실의 0.5) · 큰 창 4.2 m(기단 높이의 0.3) · 망루 58 ~ 78 m", fill=(20, 20, 30), font=f)
W = W.crop((0, 0, 1800, y + 70))
W.save(OUT, quality=84)
print(OUT, W.size)
