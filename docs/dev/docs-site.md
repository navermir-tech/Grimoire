# 문서 사이트 · 배포

이 사이트는 저장소의 `docs/` 폴더에 있는 Markdown 을 [VitePress](https://vitepress.dev) 로 만든 것이다. 파일을 고치고 push 하면 GitHub Actions 가 다시 빌드해 GitHub Pages(https://navermir-tech.github.io/Grimoire/)에 배포한다. 아티팩트 같은 외부 저장소에 의존하지 않고, **문서 원본은 늘 git 안에** 있다.

## 로컬에서 실시간으로 보기

프로젝트 루트에서(처음 한 번 `npm install`):

```bash
npm install
npm run docs:dev
```

`http://localhost:5173/Grimoire/` 가 열리고, `docs/**/*.md` 를 저장하면 **즉시** 화면이 바뀐다(핫 리로드).

| 명령 | 뜻 |
|---|---|
| `npm run docs:dev` | 개발 서버(핫 리로드) |
| `npm run docs:build` | 정적 사이트 빌드 → `docs/.vitepress/dist/`. **깨진 링크가 있으면 실패한다** — 커밋 전에 한 번 돌린다 |
| `npm run docs:preview` | 빌드 결과 미리보기 |

## 문서 추가하기

1. `docs/spec/` 또는 `docs/systems/` 에 `.md` 파일을 만든다. 첫 줄은 `# 제목`.
2. `docs/.vitepress/config.mts` 의 `sidebar` 에 한 줄 더한다.
3. 다른 문서로의 링크는 상대 경로 + 확장자 없이: `[마법](../spec/magic)`.
4. 그림은 `docs/public/` 에 두고 `/그림.png` 로 참조한다(마크다운 `![](/art/...)` · 링크에는 VitePress 가 사이트 base `/Grimoire/` 를 붙여 준다. 마크다운 안에 raw HTML `<img src="/...">` 를 직접 쓰면 base 가 안 붙으니 마크다운 문법이나 상대 경로를 쓴다). `docs/` 아래 그림은 LFS 가 아니라 일반 git 으로 올라간다(배포 워크플로가 LFS 파일을 받지 않기 때문 — `.gitattributes` 참고). 큰 그림은 줄여서 넣는다.
5. **본문 그림은 누르면 화면 가득 확대된다**(아래 「그림 확대」). 따로 할 일은 없다. 큰 원본을 따로 두고 싶으면 `<a href="큰그림.jpg"><img src="작은그림.jpg"></a>` 로 감싼다 — 확대 화면은 링크의 큰 그림을 띄운다. 확대하지 않을 그림(아이콘 등)에는 `class="no-zoom"` 을 붙인다.

## 그림 확대

- 바꾸는 곳: `docs/.vitepress/theme/imageZoom.ts`(동작) · `imageZoom.css`(모양). 테마 `index.ts` 가 브라우저에서 한 번 건다. 새 npm 의존성은 없다.
- 문서 전체에 클릭 하나만 건다(이벤트 위임). 그래서 페이지를 옮겨도 다시 붙일 일이 없다. 대상은 본문(`.vp-doc`)의 `img` 다. 마크다운 그림 · SVG 그림 · `<a href="그림"><img></a>` 보드가 모두 해당한다.
  - 그림 파일이 아닌 다른 페이지로 가는 링크 안의 그림은 링크 그대로 둔다.
  - Ctrl · ⌘ 를 누른 채 누르면 브라우저 기본 동작(새 탭)을 그대로 쓴다.
- **닫기**: 다시 누르기(끌지 않았을 때) · Esc · 오른쪽 위 ✕ · 뒤로 가기.
- **확대 화면 조작**:
  - 오른쪽 위 「원본」은 그림을 새 탭에서 연다.
  - 데스크톱: 휠로 커서 기준 확대(최대 8 배) · 끌어서 이동.
  - 모바일: 두 손가락으로 확대 · 한 손가락으로 이동.
- 확인: [QA — 문서 사이트](../qa/docs-site) QA-DOC-025.

## 미결 질문 카드

[결정 기록 · 미결 질문](../spec/decisions#미결-질문)의 표는 줄이 길어 표로 두면 가로 스크롤이 생겨서 **카드 목록으로 보여 준다. 원본은 그대로 파이프 표다** — 줄을 더하는 법은 같다(`| Q번호 | 질문 | 후보 | 결정 |`).

**절이 곧 상태다(2026-12-02)**: 질문 표는 「미결 질문」 · 「보류」 · 「답한 질문」 세 절에 하나씩 있다. 사용자가 「352부터는 이미 답 했던 것 같은데 왜 아직도 미결이지」라고 했다 — 답한 줄도 결정 칸만 채운 채 한 표(미결 질문)에 남아 있었기 때문이다. 이제 답을 받으면 줄을 「답한 질문」으로, 미루면 「보류」로 옮긴다(규칙은 [결정 기록 · 질문](../spec/decisions) 머리 「줄을 어디에 두나」). 사이드바 「결정 기록 · 질문」 아래에 세 절이 바로 간다.

- 바꾸는 곳: `docs/.vitepress/questionCards.ts`(markdown-it 규칙 — `spec/decisions.md` 의 「미결 질문」 · 「보류」 · 「답한 질문」 절마다 첫 표, 빌드할 때) → `docs/.vitepress/theme/QuestionBoard.vue`(카드 CSS, `plain` 이면 필터 줄 없이 모두 보임 — 세 절 모두 `plain`. 미결 · 답변됨 · 전체 필터는 `plain` 없이 쓸 때만). 테마는 기본 테마를 그대로 쓰고 이 컴포넌트만 더한다. 다른 표는 건드리지 않는다.
- **뱃지는 결정 칸의 첫 글자로 정한다**: `✅` · `🔸`(방향만 답) 답변됨 · `⏸` 보류 · `→` 넘김(다른 번호로) · 빈칸이나 `▢` 미결. 표식은 뱃지로 보이므로 카드 글에서는 뗀다(`🔸` 는 남김).
- `#q48` 처럼 번호로 링크할 수 있다(번호를 누르면 그 카드 주소가 된다). 앵커는 세 절 어디에 있든 같아서 줄을 옮겨도 링크가 안 깨진다. 세 절 모두 카드가 다 보이니 브라우저 찾기(Ctrl+F)도 그대로 된다.
- 사이트 검색은 카드별로 찾는다(`Q12` → 그 카드로). 검색 색인은 머리글 단위로 나뉘는데 **머리글 줄이 한 줄이고 끝이 `#앵커` 링크일 때만** 절로 잡히므로, 카드 제목(`h4`)을 여러 줄로 나누면 안 된다. `h4` 인 까닭은 목차(`outline` 은 h2 · h3)에 안 올라오게 하려는 것.
- 확인: [QA — 문서 사이트](../qa/docs-site).

## GitHub Pages 배포

설정은 `.github/workflows/docs.yml` 에 있다. `main` 에 push 하면 `docs/**` · `package.json` · `package-lock.json` · 워크플로 파일이 바뀐 커밋만 빌드한다(언리얼 에셋만 바뀐 커밋은 건너뜀). Node 22 · `npm ci` · `npm run docs:build` → `docs/.vitepress/dist` 를 Pages 에 올린다. 체크아웃은 LFS 를 받지 않는다.

- 주소: https://navermir-tech.github.io/Grimoire/ — 프로젝트 사이트라 `config.mts` 에 `base: '/Grimoire/'` 가 있다. 로컬 `docs:dev` 도 `http://localhost:5173/Grimoire/` 로 열린다.
- 저장소 설정 Settings → Pages → Build and deployment → Source 가 **GitHub Actions** 여야 한다(처음 한 번).
- 손으로 다시 돌리기: Actions → docs → Run workflow, 또는 `gh workflow run docs.yml`.

### 배포 때 그림 줄이기 {#slim}

배포 묶음이 크면 `actions/deploy-pages` 가 10분 제한(늘릴 수 없음)에 걸려 배포가 취소된다. 2026-12-11 에 묶음 509 MiB 로 세 번 연속 그랬다. GitHub 쪽 속도가 들쭉날쭉해, 같은 크기로 27초에 끝난 날도 있다. 그래서 build 잡이 `npm run docs:build` 뒤 · 올리기 앞에서 **dist 안 그림만** 손본다. 차례는 「안 쓰는 그림 빼기 → 남은 그림 줄이기」다.

- **저장소의 원본 그림은 그대로 둔다.** 다시 압축해 커밋하면 git 기록이 영구히 불어나고 원본 품질을 잃는다. 안 쓰는 그림도 `docs/public/` 에서는 지우지 않는다. 로컬 `npm run docs:build` 는 손보지 않는다.
- 스크립트: `Scripts/Docs/slim_dist.py`(Pillow — CI 는 `actions/setup-python` 뒤 `pip install pillow`, npm 의존성은 더하지 않는다).
- **안 쓰는 그림 빼기**(`--prune-unreferenced`):
  - dist 의 글(html · js · json · css · svg …) 어디에도 이름이 안 나오는 그림 · 영상을 dist 에서 뺀다.
  - 보수적으로 남긴다. 파일 이름만으로 견주고(날 것 · 퍼센트 인코딩 · HTML 이스케이프), 경로가 달라도 이름이 어디든 나오면 남긴다. `assets/` 의 해시 파일은 보지 않는다.
  - 페이지가 `'/art/creatures-3d/' + s[0] + '-layers.jpg'` 처럼 주소를 조각으로 이으면(생물 3D · 젬냥 3D · 리깅 가이드), 컴파일된 js 에서 그 꼴을 찾는다. 그 폴더의 「앞 + 가운데 + 꼬리」 파일은 가운데 글자가 어디든 나오면 남긴다.
  - 사이트 밖에서 그림 주소를 직접 거는 것은 `Scripts/Docs/slim_keep.txt`(dist 기준 경로, 한 줄에 하나)에 적는다. 12-11 에 저장소를 찾아봤을 때 그런 곳은 없었다.
- **남은 그림 줄이기**(값은 워크플로의 인자 · 스크립트 머리 상수):
  - JPG: 긴 변이 **1600 화소**를 넘으면 줄인다(키우지 않음). 품질 **82** · progressive 로 저장하고 EXIF 방향은 화소에 반영한다. 1280 은 확대하면 라벨 글자가 물러 쓰지 않는다.
  - PNG: 긴 변 1600 으로 줄이고 optimize. 투명 · 팔레트 형식은 그대로다.
  - 결과가 원본보다 **10 % 넘게** 작을 때만 바꾼다. 그림 하나가 실패해도 건너뛰고 빌드는 계속한다.
  - 파일 이름 · 확장자 · 경로가 그대로라 링크는 바뀌지 않는다.
  - GIF 는 `--gif` 일 때만 줄이고, CI 는 켜지 않는다. Pillow 로 줄이면 색 띠가 생기고, 화질을 지키면 거의 줄지 않는다(원본이 이미 잘 최적화돼 있음).
- 로그 세 줄: `slim_dist 빼기: …장 · … MiB 뺌`, `slim_dist 줄이기(…): 바꾼 …장 · … MiB 줄임 …`, `slim_dist 합계: 앞 → 뒤 MiB`.
- 12-11 측정(로컬 Pillow 13, `3ead0fbd0` 빌드의 사본): 안 쓰는 그림 363장 99.7 MiB 를 빼고, 남은 그림 614장을 68.2 MiB 줄였다. dist 는 540.4 → **372.5 MiB**(−31 %)이고 11초 걸렸다. html 이 가리키는 그림 1,374개는 모두 남았다. 다른 값의 합계 · 견줌은 [QA-DOC-035](../qa/docs-site).
- 사이트의 [그림 확대](#그림-확대)로 크게 볼 때, 긴 변 1600 을 넘던 큰 보드는 원본만큼의 세부가 없다. 원본이 필요하면 저장소의 `docs/public/` 파일을 본다.

### 확인 · 문제

- Actions 탭의 docs 실행 로그를 본다. 로컬에서 `npm run docs:build` 가 되면 워크플로에서도 된다.
- **파일 300개가 넘게 바뀐 푸시**(맵 다시 만들기 · 에셋 합치기)는 GitHub 이 경로 필터를 처음 300개로만 보므로 docs 가 안 돌 수 있다. 그때는 `gh workflow run docs.yml --ref main` 으로 손으로 돌린다.
- 저장소가 공개라 무료 · 횟수 제한 없음. 저장소를 비공개로 바꾸면 무료 플랜에서는 Pages 가 꺼진다.
- 예전 Netlify(grimoire2026.netlify.app)는 무료 크레딧 소진으로 2026-11-05 18:10 이후 배포가 멈춰 그만 썼다([결정 기록](../spec/decisions#결정-기록)).
