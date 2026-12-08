"""휴대폰 화면 크기 E2E 테스트.  실행: python dev/e2e_test.py  (저장소 루트에서)

- 앱 파일은 https://app.test/ 로 서빙한다 (위치·WebCrypto는 보안 컨텍스트 필요).
- 지역은 강원(목업 데이터가 있는 곳)으로 고정한다.
"""
import asyncio, os, sys, urllib.parse as up
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(__file__))
from mock_api import api, TEST_KEY

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
fails = []
def check(name, ok, detail=''):
    print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if detail else ''))
    if not ok: fails.append(name)

def serve(route):
    p = up.urlparse(route.request.url).path
    return route.fulfill(path=ROOT + (p if p != '/' else '/index.html'))

async def main():
    async with async_playwright() as p:
        # BROWSER=webkit 이면 iPhone 13 (Safari 엔진)으로 돌린다. 기본은 Chromium 모바일 화면.
        if os.environ.get('BROWSER') == 'webkit':
            b = await p.webkit.launch(); dev = dict(p.devices['iPhone 13'])
        else:
            b = await p.chromium.launch(); dev = dict(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True)
        print('브라우저:', b.browser_type.name)
        ctx = await b.new_context(**dev, permissions=['geolocation'], geolocation={'latitude': 37.34, 'longitude': 127.92})
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.route('https://apis.data.go.kr/**', api)
        await pg.route('https://app.test/**', serve)
        await pg.add_init_script(f"localStorage.setItem('erh2.key',JSON.stringify({TEST_KEY!r}));"
                                 "localStorage.setItem('erh2.sido',JSON.stringify('강원특별자치도'))")
        await pg.goto('https://app.test/'); await pg.wait_for_timeout(1800)

        cards = lambda: pg.eval_on_selector_all('.card', 'e=>e.length')
        check('목록 로드', await cards() > 0, await pg.inner_text('#title'))
        check('정렬 버튼 4개', (await pg.eval_on_selector_all('#sorts button', 'e=>e.map(x=>x.textContent)')) == ['일반병상순','소아병상순','분만실순','내 위치순'])
        check('진료과 목록 스크롤', (await pg.eval_on_selector('#dlist', 'e=>e.scrollHeight>e.clientHeight')))

        await pg.tap('[data-sort="hv42"]'); await pg.wait_for_timeout(200)
        check('분만실순 선택 표시', (await pg.eval_on_selector_all('#sorts .cur', 'e=>e.map(x=>x.dataset.sort)')) == ['hv42'])
        await pg.tap('[data-sort="dist"]'); await pg.wait_for_timeout(600)
        check('내 위치순', 'km' in (await pg.inner_text('.card .nm small')))

        # 진료과 선택 → 판정 탭
        await pg.fill('#q', '내과'); await pg.wait_for_timeout(150)
        await pg.tap('#dlist [data-q="내과"]'); await pg.wait_for_timeout(300)
        check('판정 탭 표시', not await pg.eval_on_selector('#tabs', 'e=>e.hidden'))
        total = await cards()
        for k in ['ok', 'warn', 'no', 'all']:
            await pg.tap(f'#tabs [data-tab="{k}"] b'); await pg.wait_for_timeout(250)
            cur = await pg.eval_on_selector_all('#tabs .cur', 'e=>e.map(x=>x.dataset.tab)')
            n = await pg.eval_on_selector(f'#tabs [data-tab="{k}"] b', 'e=>+e.textContent')
            check(f'탭 {k} 선택', cur == [k] and await cards() == n, f'cur={cur} cards={await cards()} badge={n}')
            bg = await pg.eval_on_selector('#tabs .cur', 'e=>getComputedStyle(e).backgroundColor')
            check(f'탭 {k} 배경 채움', bg not in ('rgb(255, 255, 255)', 'rgba(0, 0, 0, 0)'), bg)
            await pg.wait_for_timeout(500)   # 부드러운 스크롤이 끝나길 기다림
            top = await pg.eval_on_selector('#tabs', 'e=>{const r=e.getBoundingClientRect();return r.top>=document.querySelector("header").offsetHeight&&r.bottom<=innerHeight}')
            check(f'탭 {k} 화면 안에 보임', top)
            if k != 'all':
                t = await pg.inner_text('#title'); lbl = await pg.eval_on_selector(f'#tabs [data-tab="{k}"]', 'e=>e.lastChild.textContent')
                check(f'탭 {k} 제목에 표시', f'{lbl} {n}곳' in t, t)
        check('전체 탭 복귀 시 카드 수', await cards() == total)

        # 외상센터
        await pg.tap('#btnTrauma'); await pg.wait_for_timeout(400)
        check('외상센터 20곳', await cards() == 20, await pg.inner_text('#title'))
        await pg.fill('#tq', '충남'); await pg.wait_for_timeout(200)
        check('외상센터 지역 검색', await cards() == 1)
        await pg.tap('#btnTrauma'); await pg.wait_for_timeout(300)

        # 메시지 화면
        await pg.tap('[data-view="er"]'); await pg.wait_for_timeout(300)
        check('응급실 메시지 화면', '메시지' in await pg.inner_text('#mTitle'))
        await pg.tap('[data-view="list"]'); await pg.wait_for_timeout(300)

        check('JS 오류 없음', not errs, '; '.join(errs))
        await b.close()
    print('\n실패 %d건' % len(fails) if fails else '\n모두 통과')
    sys.exit(1 if fails else 0)

asyncio.run(main())
