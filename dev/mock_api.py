"""data.go.kr 응급의료기관 API 목업 (Playwright route 핸들러).

FIXTURES 환경변수: 강원 6개 도시 응답 스냅샷 폴더
  basic-info.xml, <city>/realtime-beds.xml, <city>/active-messages.xml
테스트 인증키는 'MY+KEY/abc==' 하나만 통과시킨다.
"""
import os, re, urllib.parse as up

F = os.environ.get('FIXTURES', os.path.join(os.path.dirname(__file__), 'fixtures', 'cities')) + '/'
TEST_KEY = 'MY+KEY/abc=='
CITY = {'강릉시':'gangneung','원주시':'wonju','춘천시':'chuncheon','속초시':'sokcho','동해시':'donghae','삼척시':'samcheok'}
HEAD = '<?xml version="1.0"?><response><header><resultCode>00</resultCode><resultMsg>NORMAL SERVICE.</resultMsg></header><body>'
EMPTY = HEAD + '<items/><totalCount>0</totalCount></body></response>'
calls = []

def items_of(path):
    return re.findall(r'<item>.*?</item>', open(path, encoding='utf-8').read(), re.S)

def wrap(its):
    return HEAD + '<items>' + ''.join(its) + f'</items><totalCount>{len(its)}</totalCount></body></response>'

def messages():
    its = []
    for c in ['gangneung', 'samcheok']:
        its.extend(items_of(F + c + '/active-messages.xml'))
    its = [re.sub(r'<symBlkEndDtm>\d+', '<symBlkEndDtm>20991231000000', i) for i in its]   # 유효 기간으로 바꿈
    its.append('<item><hpid>A2200001</hpid><symBlkMsg>성인 위장관 응급내시경 불가</symBlkMsg><symBlkMsgTyp>중증</symBlkMsgTyp>'
               '<symTypCodMag>위장관 응급내시경(성인)</symTypCodMag><symOutDspYon>차단</symOutDspYon>'
               '<symBlkSttDtm>20260101000000</symBlkSttDtm><symBlkEndDtm>20991231000000</symBlkEndDtm><trtPrtCodMag>소화기내과</trtPrtCodMag></item>')
    its.append('<item><hpid>A2200001</hpid><symBlkMsg>해제된 메시지</symBlkMsg><symBlkMsgTyp>응급</symBlkMsgTyp><symOutDspYon>해제</symOutDspYon><trtPrtCodMag>안과</trtPrtCodMag></item>')
    return wrap(its)

async def api(route):
    u = up.urlparse(route.request.url); q = dict(up.parse_qsl(u.query)); op = u.path.split('/')[-1]
    calls.append((op, {k: v for k, v in q.items() if k != 'serviceKey'}))
    if q.get('serviceKey') != TEST_KEY:
        body = ('<OpenAPI_ServiceResponse><cmmMsgHeader><errMsg>SERVICE ERROR</errMsg>'
                '<returnAuthMsg>SERVICE_KEY_IS_NOT_REGISTERED_ERROR</returnAuthMsg><returnReasonCode>30</returnReasonCode></cmmMsgHeader></OpenAPI_ServiceResponse>')
    elif op == 'getEgytBassInfoInqire':
        body = open(F + 'basic-info.xml', encoding='utf-8').read() if q.get('numOfRows') != '1' \
            else wrap(items_of(F + 'basic-info.xml')[:1]).replace('<totalCount>1', '<totalCount>533')
    elif op == 'getEmrrmRltmUsefulSckbdInfoInqire':
        s2 = q.get('STAGE2'); area = f"<area>{q.get('STAGE1')} {s2}</area>"
        body = wrap(items_of(F + CITY[s2] + '/realtime-beds.xml')) if s2 in CITY \
            else wrap([i for i in items_of(F + 'trauma-beds.xml') if area in i]) if os.path.exists(F + 'trauma-beds.xml') else EMPTY
    elif op == 'getEmrrmSrsillDissMsgInqire':
        body = messages()
    else:
        body = EMPTY
    await route.fulfill(status=200, content_type='application/xml', headers={'access-control-allow-origin': '*'}, body=body)
