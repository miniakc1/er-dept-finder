"""핫라인 연락처 암호화/복호화 도구 (앱의 unlockHot()과 같은 형식).

형식: hotline.enc.json = {"v":1, "it":210000, "s":salt(b64), "iv":iv(b64, 12바이트), "ct":AES-GCM 암호문(b64, 태그 포함)}
키:   PBKDF2-HMAC-SHA256(암호, salt, it회) → 256비트 AES-GCM 키
평문: [[병원명, 지역약칭, 휴대폰, 업무전화, 위도, 경도], ...]  (JSON, 공백 없이)

사용:
  python tools/hotline_crypt.py encrypt hot.json hotline.enc.json   # 암호는 실행 중에 입력
  python tools/hotline_crypt.py decrypt hotline.enc.json hot.json
평문 파일(hot.json)은 저장소에 올리지 마세요. 저장소가 공개입니다.
"""
import base64, getpass, json, os, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

IT = 210000
b64e = lambda b: base64.b64encode(b).decode()

def key(pw, salt, it):
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=it).derive(pw.encode())

def encrypt(rows, pw):
    salt, iv = os.urandom(16), os.urandom(12)
    ct = AESGCM(key(pw, salt, IT)).encrypt(iv, json.dumps(rows, ensure_ascii=False, separators=(',', ':')).encode(), None)
    return {'v': 1, 'it': IT, 's': b64e(salt), 'iv': b64e(iv), 'ct': b64e(ct)}

def decrypt(blob, pw):
    d = base64.b64decode
    return json.loads(AESGCM(key(pw, d(blob['s']), blob['it'])).decrypt(d(blob['iv']), d(blob['ct']), None))

if __name__ == '__main__':
    if len(sys.argv) != 4 or sys.argv[1] not in ('encrypt', 'decrypt'):
        sys.exit(__doc__)
    mode, src, dst = sys.argv[1:]
    pw = os.environ.get('HOT_PW') or getpass.getpass('암호: ')
    data = json.load(open(src, encoding='utf-8'))
    out = encrypt(data, pw) if mode == 'encrypt' else decrypt(data, pw)
    json.dump(out, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':') if mode == 'decrypt' else None)
    print(f'{mode} 완료: {dst} ({len(out) if isinstance(out, list) else "1"}건)')
