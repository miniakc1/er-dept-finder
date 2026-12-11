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

        # 응급실 전체 제한은 진료과와 상관없이 '사전 확인'
        await pg.fill('#q', '내과'); await pg.tap('#dlist [data-q="내과"]'); await pg.wait_for_timeout(300)   # 외상센터 화면을 거치며 선택이 풀림
        check('내과 다시 선택', not await pg.eval_on_selector('#tabs', 'e=>e.hidden'))
        st = await pg.eval_on_selector_all('#list .card', 'cs=>cs.filter(c=>c.textContent.includes("가상삼척병원")).map(c=>c.querySelector(".st")?.textContent)')
        check('응급실 전체 제한 → 사전 확인', st == ['사전 확인'], str(st))

        # 메시지 조회 실패: '제한 없음'이 하나도 없어야 함
        async def no_msg(route):
            if 'getEmrrmSrsillDissMsgInqire' in route.request.url: return await route.abort()
            await api(route)
        await pg.unroute('https://apis.data.go.kr/**'); await pg.route('https://apis.data.go.kr/**', no_msg)
        await pg.tap('#btnRefresh'); await pg.wait_for_timeout(1500)
        ok_n = await pg.eval_on_selector('#tabs [data-tab="ok"] b', 'e=>+e.textContent')
        check('메시지 실패 시 제한 없음 0곳', ok_n == 0, f'ok={ok_n}')
        check('메시지 실패 표시', '메시지 조회 실패' in await pg.inner_text('#meta'), await pg.inner_text('#meta'))

        # 전부 실패 + 기본정보 만료 → 같은 지역 저장본을 날짜와 함께 표시
        await pg.unroute('https://apis.data.go.kr/**'); await pg.route('https://apis.data.go.kr/**', lambda r: r.abort())
        await pg.evaluate("()=>{const b=JSON.parse(localStorage.getItem('erh2.base'));b.t=0;localStorage.setItem('erh2.base',JSON.stringify(b))}")
        await pg.reload(); await pg.wait_for_timeout(1800)
        meta = await pg.inner_text('#meta')
        check('저장본은 날짜와 저장 자료 표시', '저장 자료' in meta and '/' in meta, meta)
        check('저장본 목록 표시', await cards() > 0)
        await pg.unroute('https://apis.data.go.kr/**'); await pg.route('https://apis.data.go.kr/**', api)

        st_of = lambda name: pg.eval_on_selector_all('#list .card', f'cs=>cs.filter(c=>c.querySelector(".nm b").textContent==="{name}").map(c=>c.querySelector(".st")?.textContent ?? null)')
        # 중증질환: '거미막하 출혈' 제한이 '거미막하 출혈 외'에 걸리면 안 됨
        await pg.fill('#q', '거미막하'); await pg.tap('#dlist [data-q="뇌출혈수술(거미막하 출혈 외)"]'); await pg.wait_for_timeout(300)
        check('비슷한 중증질환명 섞지 않음', await st_of('가상경포병원') == ['불가 메시지 없음'], str(await st_of('가상경포병원')))
        await pg.fill('#q', '거미막하'); await pg.tap('#dlist [data-q="뇌출혈수술(거미막하 출혈)"]'); await pg.wait_for_timeout(300)
        check('같은 중증질환명은 수용 불가', await st_of('가상경포병원') == ['수용 불가'], str(await st_of('가상경포병원')))
        await pg.tap('#dlist [data-q="뇌출혈수술(거미막하 출혈)"]'); await pg.wait_for_timeout(200)   # 선택 해제

        # 터치 영역 44px 이상
        hs = await pg.evaluate("()=>[...document.querySelectorAll('#dlist button,#dFold,#list .cp')].filter(e=>e.offsetParent).map(e=>Math.round(e.getBoundingClientRect().height))")
        check('진료과·접기·주소복사 44px 이상', hs and min(hs) >= 44, f'min={min(hs) if hs else None}')

        # STAGE1 통신 오류는 기억하지 않고, 빈 응답만 기억
        async def s1_fail(route):
            q = dict(up.parse_qsl(up.urlparse(route.request.url).query))
            if 'Sckbd' in route.request.url and 'STAGE2' not in q: return await route.abort()
            await api(route)
        await pg.unroute('https://apis.data.go.kr/**'); await pg.route('https://apis.data.go.kr/**', s1_fail)
        await pg.evaluate("()=>localStorage.setItem('erh2.stage1','{}')"); await pg.reload(); await pg.wait_for_timeout(1800)
        s1 = await pg.evaluate("()=>JSON.parse(localStorage.getItem('erh2.stage1'))")
        check('STAGE1 통신 오류는 저장 안 함', '강원특별자치도' not in s1, str(s1))
        await pg.unroute('https://apis.data.go.kr/**'); await pg.route('https://apis.data.go.kr/**', api)
        await pg.tap('#btnRefresh'); await pg.wait_for_timeout(1500)
        s1 = await pg.evaluate("()=>JSON.parse(localStorage.getItem('erh2.stage1'))")
        check('STAGE1 빈 응답은 시각으로 저장', isinstance(s1.get('강원특별자치도'), (int, float)) and s1['강원특별자치도'] > 1, str(s1))

        # 외상센터: 시군구를 고르면 그 밖의 센터는 목록에 남고 판정만 보류
        await pg.select_option('#selSgg', '강릉시'); await pg.wait_for_timeout(1500)
        await pg.tap('#btnTrauma'); await pg.wait_for_timeout(400)
        check('시군구 선택 시 외상센터 20곳 유지', await cards() == 20)
        check('조회 밖 외상센터는 판정 보류', await st_of('원주세브란스기독병원') == [None], str(await st_of('원주세브란스기독병원')))
        await pg.tap('#btnTrauma'); await pg.select_option('#selSgg', ''); await pg.wait_for_timeout(1500)

        # 늦게 온 이전 지역(강원) 응답이 새 지역(충남) 자료를 덮지 않아야 함
        async def slow_gw(route):
            if '%EA%B0%95%EC%9B%90' in route.request.url: await asyncio.sleep(1.5)   # STAGE1=강원… 요청만 늦게
            await api(route)
        await pg.unroute('https://apis.data.go.kr/**'); await pg.route('https://apis.data.go.kr/**', slow_gw)
        await pg.tap('#btnRefresh'); await pg.wait_for_timeout(100)
        await pg.select_option('#selSido', '충청남도'); await pg.wait_for_timeout(4500)   # 강원 6개 시 × 1.5초(동시 3개)가 끝날 때까지
        snap = await pg.evaluate("()=>JSON.parse(localStorage.getItem('erh2.snap'))")
        check('이전 지역 응답 무시', snap['sido'] == '충청남도' and not any(k.startswith('X') or k == 'A2200001' for k in snap['beds']), str(list(snap['beds'])[:5]))
        await pg.unroute('https://apis.data.go.kr/**'); await pg.route('https://apis.data.go.kr/**', api)

        check('JS 오류 없음', not errs, '; '.join(errs))
        await b.close()
    print('\n실패 %d건' % len(fails) if fails else '\n모두 통과')
    sys.exit(1 if fails else 0)

asyncio.run(main())
