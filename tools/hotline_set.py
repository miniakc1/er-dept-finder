"""핫라인 한 병원의 번호 또는 파일 암호 바꾸기. 평문 파일을 디스크에 남기지 않는다.

사용:
  python tools/hotline_set.py <병원명> <mobile|work> <새 번호> [--gui]
  python tools/hotline_set.py --rekey [--gui]        # 파일 암호 바꾸기 (새 암호 16자 이상)
  예) python tools/hotline_set.py 보령아산병원 work 041-000-0000

- 암호는 HOT_PW 환경변수, 없으면 입력받는다 (--gui 이면 별표로 가리는 입력 창).
- 병원명이 정확히 한 곳과 일치해야 바꾼다. 바꾼 뒤 다시 풀어서 확인하고 그 병원 줄만 출력한다.
"""
import json, os, sys, getpass
sys.path.insert(0, os.path.dirname(__file__))
from hotline_crypt import encrypt, decrypt

ENC = os.path.join(os.path.dirname(__file__), '..', 'hotline.enc.json')
COL = {'mobile': 2, 'work': 3}

def ask_pw(gui, label='핫라인 암호', env='HOT_PW'):
    if os.environ.get(env): return os.environ[env]
    if not gui: return getpass.getpass(label + ': ')
    import tkinter as tk
    from tkinter import simpledialog
    root = tk.Tk(); root.withdraw(); root.attributes('-topmost', True)
    pw = simpledialog.askstring(label, f'{label}를 입력하세요\n(Claude에게 전달되지 않습니다)', show='*', parent=root)
    root.destroy()
    if not pw: sys.exit('암호 입력이 취소되었습니다.')
    return pw

def save(blob):   # 쓰다가 멈춰도 원본이 남도록 임시 파일에 쓴 뒤 바꾼다
    with open(ENC + '.tmp', 'w', encoding='utf-8') as f: json.dump(blob, f, ensure_ascii=False)
    os.replace(ENC + '.tmp', ENC)

def rekey(gui):
    blob = json.load(open(ENC, encoding='utf-8'))
    try: rows = decrypt(blob, ask_pw(gui, '지금 쓰는 핫라인 암호'))
    except Exception: sys.exit('복호화 실패: 암호가 맞지 않습니다. 파일은 바꾸지 않았습니다.')
    new = ask_pw(gui, '새 핫라인 암호 (16자 이상)', 'HOT_PW_NEW')
    if len(new) < 16: sys.exit('새 암호는 16자 이상이어야 합니다. 파일은 바꾸지 않았습니다.')
    if ask_pw(gui, '새 핫라인 암호 다시', 'HOT_PW_NEW') != new: sys.exit('새 암호가 서로 다릅니다. 파일은 바꾸지 않았습니다.')
    out = encrypt(rows, new)
    if decrypt(out, new) != rows: sys.exit('검증 실패. 파일은 바꾸지 않았습니다.')
    save(out)
    print(f'암호 변경 완료: {len(rows)}곳')

def main():
    args = [a for a in sys.argv[1:] if a != '--gui']
    if args == ['--rekey']: return rekey('--gui' in sys.argv)
    if len(args) != 3 or args[1] not in COL: sys.exit(__doc__)
    name, field, num = args
    pw = ask_pw('--gui' in sys.argv)
    blob = json.load(open(ENC, encoding='utf-8'))
    try: rows = decrypt(blob, pw)
    except Exception: sys.exit('복호화 실패: 암호가 맞지 않습니다. 파일은 바꾸지 않았습니다.')
    hit = [r for r in rows if r[0] == name] or [r for r in rows if name in r[0]]
    if len(hit) != 1:
        sys.exit(f'"{name}"과 일치하는 병원이 {len(hit)}곳입니다: ' + ', '.join(r[0] for r in hit) + '. 파일은 바꾸지 않았습니다.')
    r = hit[0]; old = r[COL[field]]
    r[COL[field]] = num
    out = encrypt(rows, pw)
    if decrypt(out, pw) != rows: sys.exit('검증 실패. 파일은 바꾸지 않았습니다.')
    save(out)
    print(f'변경 완료: {r[0]} ({r[1]}) {field}: {old} -> {num}')
    print(f'  휴대폰 {r[2]} / 업무 {r[3]} / 전체 {len(rows)}곳')

if __name__ == '__main__':
    main()
