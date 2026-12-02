import { defineConfig } from 'vitepress'
import { questionCards } from './questionCards'

// 그리모리 문서 사이트 설정. 문서를 추가하면 아래 sidebar 에 한 줄 더한다.
export default defineConfig({
  // GitHub Pages 프로젝트 사이트(https://navermir-tech.github.io/Grimoire/)라 경로 앞에 저장소 이름이 붙는다.
  base: '/Grimoire/',
  lang: 'ko-KR',
  title: '그리모리 Grimoire',
  description: '마법세계 오픈월드 생존 게임 「그리모리」의 스펙 · 시스템 · 개발 문서',
  cleanUrls: true,
  lastUpdated: true,

  markdown: {
    config: (md) => md.use(questionCards),
  },

  themeConfig: {
    siteTitle: '그리모리 문서',

    nav: [
      { text: '스펙', link: '/spec/', activeMatch: '/spec/' },
      { text: '시스템', link: '/systems/', activeMatch: '/systems/' },
      { text: '아트', link: '/art/costumes-tutorial', activeMatch: '/art/' },
      { text: '개발', link: '/dev/setup', activeMatch: '/dev/' },
      { text: 'QA', link: '/qa/', activeMatch: '/qa/' },
    ],

    sidebar: {
      '/spec/': [
        {
          text: '스펙 문서 (무엇을)',
          items: [
            { text: '개요 · 요구사항 R01~R16', link: '/spec/' },
            { text: '세계 · 환경', link: '/spec/world' },
            { text: '지도 · 미니맵', link: '/spec/map' },
            { text: '아트 방향', link: '/spec/art-direction' },
            { text: '초원 꾸밈 · 작은 흥미지점', link: '/spec/meadow-dressing' },
            { text: '마법', link: '/spec/magic' },
            { text: '스킬북 목록', link: '/spec/skillbooks' },
            { text: '성장 — 레벨 · 성장 트리', link: '/spec/progression' },
            { text: '장비 · 내구도 · 인챈트', link: '/spec/equipment' },
            { text: '인챈트 목록 · 밸런스', link: '/spec/enchants' },
            { text: '캐릭터 커스터마이징', link: '/spec/customization' },
            { text: '생존', link: '/spec/survival' },
            { text: '채집물 · 획득물 — 얻는 곳과 쓰임', link: '/spec/items-sources' },
            { text: '마법 생물', link: '/spec/creatures' },
            { text: '지역별 생물 명단', link: '/spec/creature-roster' },
            { text: '젬냥 동행(마스코트)', link: '/spec/companion' },
            { text: '생물 행동 — 맨드레이크 · 세이렌 · 검은 개', link: '/spec/creature-behaviors' },
            { text: '팰월드 수상 팰 조사', link: '/spec/palworld-water-pals' },
            { text: '오픈 베타 NPC', link: '/spec/openbeta-npcs' },
            { text: '바다 크기 — 아스피도켈론', link: '/spec/sea-size' },
            { text: '하우징 · 거점', link: '/spec/housing' },
            { text: '세력 · 서사', link: '/spec/factions' },
            { text: '멀티플레이', link: '/spec/multiplayer' },
            {
              text: '결정 기록 · 질문',
              link: '/spec/decisions',
              items: [
                { text: '미결 질문', link: '/spec/decisions#미결-질문' },
                { text: '보류', link: '/spec/decisions#보류' },
                { text: '답한 질문', link: '/spec/decisions#답한-질문' },
              ],
            },
            { text: '레퍼런스 조사', link: '/spec/references' },
          ],
        },
      ],
      '/systems/': [
        {
          text: '시스템 문서 (어떻게)',
          items: [
            { text: '아키텍처 개요', link: '/systems/' },
            { text: '마법 · 상호작용', link: '/systems/magic' },
            { text: '투사체 · 시전 감각', link: '/systems/spell-feel' },
            { text: '마법 이펙트 자체 제작', link: '/systems/magic-fx-authoring' },
            { text: '생존', link: '/systems/survival' },
            { text: '전투 상태', link: '/systems/combat-state' },
            { text: '환경 · 날씨', link: '/systems/environment' },
            { text: '마법 생물 · 생태계', link: '/systems/creatures' },
            { text: '젬냥 동행(계약 전)', link: '/systems/companion' },
            { text: '건축 · 농사 · 생산', link: '/systems/building' },
            { text: '월드 · 멀티플레이 · 세이브', link: '/systems/world-multiplayer' },
            { text: '로드맵 · 리스크', link: '/systems/roadmap' },
            { text: 'M1 작업 분할', link: '/systems/m1-plan' },
            { text: 'M1.5 작업 분할', link: '/systems/m15-plan' },
            { text: 'M2 작업 분할', link: '/systems/m2-plan' },
            { text: 'M2 후반 작업 분할', link: '/systems/m2b-plan' },
            { text: 'M3 작업 분할', link: '/systems/m3-plan' },
            { text: 'M4 작업 계획 — 거점', link: '/systems/m4-plan' },
            { text: '레벨 · 성장 트리', link: '/systems/progression' },
            { text: '커스터마이징 — 외형 조립', link: '/systems/customization' },
            { text: '마법탑 튜토리얼 · 퀘스트', link: '/systems/tutorial' },
            { text: '지형 1차 (오픈 베타 땅)', link: '/systems/terrain' },
            { text: '초원 꾸밈 · 작은 흥미지점', link: '/systems/meadow-dressing' },
            { text: '구역 이름 표시 · 크레딧 탭', link: '/systems/world-zones' },
            { text: '지도 · 미니맵 구현', link: '/systems/map-minimap' },
            { text: '성능 예산 · 최적화 규칙', link: '/systems/performance' },
          ],
        },
      ],
      '/art/': [
        {
          text: '아트 디자인',
          items: [
            { text: '마법사 의상 — 튜토리얼 NPC 시안', link: '/art/costumes-tutorial' },
            { text: '1번 지역 콘셉트 아트', link: '/art/region1-concepts' },
            { text: '1번 지역 — 필요한 3D 모델', link: '/art/region1-assets' },
            { text: '마법 생물 콘셉트 — 오픈 베타 후보', link: '/art/creature-concepts' },
            { text: '마법 생물 3D — 1번 지역', link: '/art/creature-3d' },
            { text: '마스코트 후보', link: '/art/mascot-concepts' },
            { text: '젬냥 3D · 리깅 계획', link: '/art/mascot-3d' },
            { text: '생물 리깅 기준 · 자동 검사', link: '/art/rigging-guide' },
            { text: '마법탑 구역 아트 시범', link: '/art/tower-art' },
            { text: '마법탑 실내 레벨 디자인', link: '/art/tower-interior' },
            { text: '마법탑 둘레 꾸밈 계획', link: '/art/tower-surroundings' },
            { text: '아트 톤 2차 개선', link: '/art/art-tone-pass2' },
            { text: '마법탑 건축 — 조사 · 다시 세우기 계획', link: '/art/tower-architecture' },
            { text: '마법탑 리디자인 원화', link: '/art/tower-redesign' },
            { text: 'Fab 무료 에셋 후보', link: '/art/fab-free-assets' },
            { text: '크레딧 — 출처 표기', link: '/art/credits' },
          ],
        },
      ],
      '/dev/': [
        {
          text: '개발 가이드',
          items: [
            { text: '시작하기', link: '/dev/setup' },
            { text: '규칙 · 명명', link: '/dev/conventions' },
            { text: '문서 사이트 · 배포', link: '/dev/docs-site' },
            { text: '마켓 · Fab 에셋 팩', link: '/dev/market-assets' },
            { text: '성능 측정 방법', link: '/dev/perf-measure' },
            { text: 'QA 절차', link: '/dev/qa' },
            { text: '테스트 치트', link: '/dev/cheats' },
            { text: '레벨 디자인 노트', link: '/dev/level-design' },
            { text: '개발 기록 — 무엇을 · 어떻게', link: '/dev/history' },
            { text: '문서 갱신 체크리스트', link: '/dev/docs-checklist' },
          ],
        },
      ],
      '/qa/': [
        {
          text: 'QA (직접 검증)',
          items: [
            { text: 'QA 현황', link: '/qa/' },
            { text: '버그 목록', link: '/qa/bugs' },
            { text: '캐릭터 · 입력 · 조준', link: '/qa/character' },
            { text: '마법 · 상호작용', link: '/qa/magic' },
            { text: '생존 · 밤낮 · 날씨', link: '/qa/survival' },
            { text: '튜토리얼 · 세이브 · 접속', link: '/qa/tutorial' },
            { text: '생물 · 길들이기 · 보관함', link: '/qa/creatures' },
            { text: '리깅 — 관절 · 늘어남 · 발', link: '/qa/rigging' },
            { text: '커스터마이징', link: '/qa/customization' },
            { text: '치트 · 개발 명령', link: '/qa/cheats' },
            { text: '이펙트', link: '/qa/fx' },
            { text: '성능 예산', link: '/qa/perf' },
            { text: '레벨 아트', link: '/qa/level-art' },
            { text: '초원 꾸밈', link: '/qa/meadow' },
            { text: '구역 이름 · 크레딧', link: '/qa/world-zones' },
            { text: '지도 · 미니맵', link: '/qa/map' },
            { text: '문서 사이트', link: '/qa/docs-site' },
            { text: 'M4 거점 + 생물 보관 통합', link: '/qa/m4-base' },
            { text: 'QA 절차', link: '/dev/qa' },
          ],
        },
      ],
    },

    search: {
      provider: 'local',
      options: {
        translations: {
          button: { buttonText: '검색', buttonAriaLabel: '문서 검색' },
          modal: {
            noResultsText: '결과가 없습니다',
            resetButtonTitle: '지우기',
            displayDetails: '자세히',
            footer: { selectText: '선택', navigateText: '이동', closeText: '닫기' },
          },
        },
      },
    },

    editLink: {
      pattern: 'https://github.com/navermir-tech/Grimoire/edit/main/docs/:path',
      text: 'GitHub 에서 이 문서 고치기',
    },
    lastUpdated: { text: '마지막 수정' },
    outline: { level: [2, 3], label: '이 문서의 목차' },
    docFooter: { prev: '이전 문서', next: '다음 문서' },
    sidebarMenuLabel: '메뉴',
    returnToTopLabel: '맨 위로',
    darkModeSwitchLabel: '테마',
    lightModeSwitchTitle: '밝은 테마로',
    darkModeSwitchTitle: '어두운 테마로',
    socialLinks: [{ icon: 'github', link: 'https://github.com/navermir-tech/Grimoire' }],
    footer: {
      message: '그리모리 Grimoire — 스펙 · 시스템 · 개발 문서',
      copyright: '© 2026 navermir',
    },
  },
})
