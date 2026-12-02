// 본문 그림을 누르면 화면 가득 확대해 본다(docs/dev/docs-site.md 「그림 확대」).
// 의존성 없음. 문서 전체에 클릭 하나만 걸어(이벤트 위임) 페이지를 옮겨도 다시 붙일 일이 없다.
// - `.vp-doc img` 를 누르면 연다. `<a href="그림"><img></a>` 로 감싼 그림도 새 탭 대신 확대한다(원본은 오른쪽 위 「원본」).
// - 다른 페이지로 가는 링크 안의 그림, `.no-zoom` 이 붙은 그림은 그대로 둔다.
// - 닫기: 그림 · 바탕을 다시 누름(끌지 않았을 때) · Esc · ✕ · 뒤로 가기.
// - 데스크톱: 휠로 확대(커서 기준) · 끌어서 이동. 모바일: 두 손가락으로 확대 · 한 손가락으로 이동.

const IMAGE_HREF = /\.(png|jpe?g|gif|webp|avif|svg)(\?.*)?$/i
const MIN_SCALE = 1
const MAX_SCALE = 8
const TAP_SLOP = 6 // 이만큼(px) 안 움직이면 「누름」으로 본다

let overlay: HTMLDivElement | null = null

function zoomSource(img: HTMLImageElement): string | null {
  if (img.classList.contains('no-zoom') || img.closest('.no-zoom')) return null
  const a = img.closest('a')
  if (a) {
    const href = a.getAttribute('href') || ''
    // 그림 파일로 가는 링크만 확대로 바꾼다 — 다른 페이지로 가는 링크는 링크 그대로
    if (!IMAGE_HREF.test(href)) return null
    return a.href
  }
  return img.currentSrc || img.src
}

function open(src: string, alt: string) {
  close()
  const root = document.createElement('div')
  root.className = 'grim-zoom'
  root.setAttribute('role', 'dialog')
  root.setAttribute('aria-label', alt ? `그림 확대: ${alt}` : '그림 확대')

  const img = document.createElement('img')
  img.className = 'grim-zoom__img'
  img.src = src
  img.alt = alt
  img.draggable = false

  const bar = document.createElement('div')
  bar.className = 'grim-zoom__bar'
  const orig = document.createElement('a')
  orig.className = 'grim-zoom__btn'
  orig.href = src
  orig.target = '_blank'
  orig.rel = 'noopener'
  orig.textContent = '원본'
  const x = document.createElement('button')
  x.className = 'grim-zoom__btn'
  x.type = 'button'
  x.setAttribute('aria-label', '닫기')
  x.textContent = '✕'
  bar.append(orig, x)
  root.append(img, bar)
  document.body.append(root)
  document.documentElement.classList.add('grim-zoom-open')
  overlay = root

  // 확대 · 이동 상태
  let scale = 1, tx = 0, ty = 0
  const apply = () => { img.style.transform = `translate(${tx}px, ${ty}px) scale(${scale})` }
  const zoomAt = (next: number, cx: number, cy: number) => {
    next = Math.min(MAX_SCALE, Math.max(MIN_SCALE, next))
    // (cx, cy) 화면 점이 확대 뒤에도 같은 자리에 오게
    const r = root.getBoundingClientRect()
    const ox = cx - r.width / 2, oy = cy - r.height / 2
    tx = ox - (ox - tx) * (next / scale)
    ty = oy - (oy - ty) * (next / scale)
    scale = next
    if (scale === 1) { tx = 0; ty = 0 }
    apply()
  }

  const pts = new Map<number, { x: number; y: number }>()
  let moved = 0, pinchDist = 0
  const dist = () => { const [a, b] = [...pts.values()]; return Math.hypot(a.x - b.x, a.y - b.y) }
  const mid = () => { const [a, b] = [...pts.values()]; return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 } }

  root.addEventListener('pointerdown', (e) => {
    if ((e.target as HTMLElement).closest('.grim-zoom__bar')) return
    root.setPointerCapture(e.pointerId)
    if (pts.size === 0) moved = 0
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY })
    if (pts.size === 2) { pinchDist = dist(); moved = TAP_SLOP + 1 }
  })
  root.addEventListener('pointermove', (e) => {
    const p = pts.get(e.pointerId)
    if (!p) return
    const dx = e.clientX - p.x, dy = e.clientY - p.y
    if (pts.size === 1) {
      moved += Math.abs(dx) + Math.abs(dy)
      if (scale > 1) { tx += dx; ty += dy; apply() }
      p.x = e.clientX; p.y = e.clientY
    } else if (pts.size === 2) {
      p.x = e.clientX; p.y = e.clientY
      const d = dist(), m = mid()
      if (pinchDist > 0) zoomAt(scale * (d / pinchDist), m.x, m.y)
      pinchDist = d
    }
  })
  const up = (e: PointerEvent) => {
    if (!pts.has(e.pointerId)) return
    pts.delete(e.pointerId)
    if (pts.size === 1) pinchDist = 0
  }
  root.addEventListener('pointerup', up)
  root.addEventListener('pointercancel', up)
  // 닫기는 click 에서 — pointerup 에서 지우면 뒤따르는 click 이 밑의 그림에 떨어져 다시 열린다
  root.addEventListener('click', (e) => {
    if ((e.target as HTMLElement).closest('.grim-zoom__bar')) return
    e.stopPropagation()
    if (moved <= TAP_SLOP) close()
  })
  root.addEventListener('wheel', (e) => {
    e.preventDefault()
    zoomAt(scale * Math.exp(-e.deltaY * 0.002), e.clientX, e.clientY)
  }, { passive: false })
  x.addEventListener('click', close)
  x.focus({ preventScroll: true })
}

function close() {
  if (!overlay) return
  overlay.remove()
  overlay = null
  document.documentElement.classList.remove('grim-zoom-open')
}

let installed = false

export function installImageZoom() {
  if (installed || typeof document === 'undefined') return
  installed = true
  document.addEventListener('click', (e) => {
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return // 새 탭 열기는 그대로
    const img = (e.target as HTMLElement | null)?.closest?.('.vp-doc img') as HTMLImageElement | null
    if (!img) return
    const src = zoomSource(img)
    if (!src) return
    e.preventDefault()
    e.stopPropagation()
    open(src, img.alt)
  }, true)
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') close() })
  window.addEventListener('popstate', close)
}
