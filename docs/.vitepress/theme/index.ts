import DefaultTheme from 'vitepress/theme'
import type { Theme } from 'vitepress'
import { inBrowser } from 'vitepress'
import QuestionBoard from './QuestionBoard.vue'
import { installImageZoom } from './imageZoom'
import './imageZoom.css'

// 기본 테마에 「미결 질문」 카드 목록과 그림 클릭 확대를 더한다(docs/dev/docs-site.md).
export default {
  extends: DefaultTheme,
  enhanceApp({ app }) {
    app.component('QuestionBoard', QuestionBoard)
    if (inBrowser) installImageZoom()
  },
} satisfies Theme
