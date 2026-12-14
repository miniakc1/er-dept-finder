"""E2E 테스트용 가상 응답 스냅샷 만들기.  실행: python dev/make_fixtures.py [출력 폴더]

실제 API 응답이 없을 때 쓰는 **가상 자료**다. 병원 이름에 '가상'을 붙였고 좌표·병상·메시지는 모두 지어낸 값이다.
외상센터 20곳만 앱의 TRAUMA 상수와 같은 hpid·이름을 쓴다 (외상센터 화면 검사용).
기본 출력 폴더: dev/fixtures/cities  (mock_api.py 의 기본 경로와 같다)

판정 탭 검사를 위해 '내과'를 골랐을 때 세 상태가 모두 나오게 만든다.
  no   : 응급 메시지 진료과가 소화기내과·순환기내과인 병원
  warn : 메시지는 없지만 응급실 일반 병상(hvec)이 0인 병원
  warn : 진료과가 '응급실'인 메시지(응급실 전체 제한)가 걸린 병원
  ok   : 나머지
"""
import os, sys

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), 'fixtures', 'cities')

TRAUMA = [
    ('A1100052', '서울특별시 중구', '국립중앙의료원'), ('A1400001', '인천광역시 남동구', '길병원'),
    ('A2100002', '경기도 수원시', '아주대학교병원'), ('A2100040', '경기도 의정부시', '의정부성모병원'),
    ('A2200001', '강원특별자치도 원주시', '원주세브란스기독병원'), ('A2300001', '충청북도 청주시', '충북대학교병원'),
    ('A2400002', '충청남도 천안시', '단국대학교의과대학부속병원'), ('A1600002', '대전광역시 서구', '대전을지대학교병원'),
    ('A2500001', '전북특별자치도 익산시', '원광대학교병원'), ('A1500002', '광주광역시 동구', '전남대학교병원'),
    ('A2600011', '전라남도 목포시', '목포한국병원'), ('A1300002', '대구광역시 중구', '경북대학교병원'),
    ('A2700014', '경상북도 안동시', '안동병원'), ('A1200002', '부산광역시 서구', '부산대학교병원'),
    ('A1700004', '울산광역시 동구', '울산대학교병원'), ('A2800001', '경상남도 진주시', '경상국립대학교병원'),
    ('A2900001', '제주특별자치도 제주시', '제주한라병원'), ('A1100014', '서울특별시 구로구', '고려대학교의과대학부속구로병원'),
    ('A1100008', '서울특별시 성북구', '안암병원'), ('A1100017', '서울특별시 종로구', '서울대학교병원'),
]
CITIES = {  # 도시 폴더: (시 이름, 중심 좌표)
    'gangneung': ('강릉시', 37.75, 128.89), 'wonju': ('원주시', 37.34, 127.92), 'chuncheon': ('춘천시', 37.88, 127.73),
    'sokcho': ('속초시', 38.20, 128.59), 'donghae': ('동해시', 37.52, 129.11), 'samcheok': ('삼척시', 37.45, 129.17),
}
# (hpid, 도시, 이름, hvec, 메시지 진료과 또는 None)
GW = [
    ('X0000001', 'gangneung', '가상강릉병원', 5, '소화기내과'),
    ('X0000002', 'gangneung', '가상강릉의료원', 0, None),
    ('X0000003', 'gangneung', '가상경포병원', 3, '안과'),
    ('A2200001', 'wonju', '원주세브란스기독병원', 8, None),
    ('X0000004', 'wonju', '가상원주의료원', 2, None),
    ('X0000005', 'chuncheon', '가상춘천병원', 4, None),
    ('X0000006', 'chuncheon', '가상춘천성심병원', 0, None),
    ('X0000007', 'sokcho', '가상속초의료원', 1, None),
    ('X0000008', 'donghae', '가상동해병원', 2, None),
    ('X0000009', 'samcheok', '가상삼척의료원', 3, '순환기내과'),
    ('X0000010', 'samcheok', '가상삼척병원', 4, '응급실'),   # 응급실 전체 제한 → 사전 확인
]

# 중증질환 메시지: 비슷한 공식 질환명('거미막하 출혈' / '거미막하 출혈 외')을 섞어 쓰지 않는지 검사용
SEV = [('X0000003', 'gangneung', '뇌출혈수술(거미막하 출혈)')]

def item(**kw):
    return '<item>' + ''.join(f'<{k}>{v}</{k}>' for k, v in kw.items()) + '</item>'

def wrap(its):
    return ('<?xml version="1.0" encoding="UTF-8"?><response><header><resultCode>00</resultCode>'
            '<resultMsg>NORMAL SERVICE.</resultMsg></header><body><items>' + ''.join(its) +
            f'</items><numOfRows>{len(its)}</numOfRows><pageNo>1</pageNo><totalCount>{len(its)}</totalCount></body></response>')

def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8').write(text)

basic = []
for i, (hp, area, nm) in enumerate(TRAUMA):
    if hp == 'A2200001': continue   # 강원 목록에서 따로 넣는다
    basic.append(item(hpid=hp, dutyName=nm, dutyAddr=f'{area} 가상로 {i + 1}', dutyEryn='1',
                      wgs84Lat=f'{36 + i * 0.05:.4f}', wgs84Lon=f'{127 + i * 0.03:.4f}', dutyTel1='02-000-0000', dutyTel3='02-000-0001'))
for i, (hp, c, nm, _, _) in enumerate(GW):
    city, lat, lng = CITIES[c]
    basic.append(item(hpid=hp, dutyName=nm, dutyAddr=f'강원특별자치도 {city} 가상로 {i + 1}', dutyEryn='1',
                      wgs84Lat=f'{lat + i * 0.002:.4f}', wgs84Lon=f'{lng + i * 0.002:.4f}', dutyTel1='033-000-0000', dutyTel3='033-000-0001'))
write(os.path.join(OUT, 'basic-info.xml'), wrap(basic))

for c, (city, _, _) in CITIES.items():
    beds = [item(hpid=hp, dutyName=nm, hvidate='20261208090000', hvec=hv, hvs01=10, hv28=1, hvs02=3, hv42='Y', hvs26=2,
                 hv29=0, hvs03=1, hv30=1, hvs04=2, hvctayn='Y', hvmriayn='Y', hvangioayn='N', hvventiayn='Y', hvamyn='Y')
            for hp, cc, nm, hv, _ in GW if cc == c]
    msgs = [item(hpid=hp, symBlkMsg=f'{d} 진료 불가 (가상)', symBlkMsgTyp='응급', symTypCodMag='', symOutDspYon='차단',
                 symBlkSttDtm='20260101000000', symBlkEndDtm='20261231235959', trtPrtCodMag=d)
            for hp, cc, nm, _, d in GW if cc == c and d]
    msgs += [item(hpid=hp, symBlkMsg=f'{k} 불가 (가상)', symBlkMsgTyp='중증', symTypCodMag=k, symOutDspYon='차단',
                  symBlkSttDtm='20260101000000', symBlkEndDtm='20261231235959', trtPrtCodMag='신경외과')
             for hp, cc, k in SEV if cc == c]
    write(os.path.join(OUT, c, 'realtime-beds.xml'), wrap(beds))
    write(os.path.join(OUT, c, 'active-messages.xml'), wrap(msgs))
# 강원 밖 외상센터 병상: mock_api가 area(시도 시군구)로 골라 준다
write(os.path.join(OUT, 'trauma-beds.xml'), wrap([
    item(hpid=hp, dutyName=nm, area=area, hvidate='20261208090000', hvec=i + 1, hvs01=30, hv28=1, hvs02=3, hv42='Y', hvs26=2)
    for i, (hp, area, nm) in enumerate(TRAUMA) if hp != 'A2200001']))
print('가상 스냅샷을 만들었습니다:', OUT)
