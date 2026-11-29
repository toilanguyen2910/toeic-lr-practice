# -*- coding: utf-8 -*-
"""
SINH MP3 CHO 600 TU VUNG.

Vi sao can: ban dau nut loa dung `SpeechSynthesis` cua trinh duyet. Cach do phu
thuoc vao may nguoi dung — may nao khong cai giong tieng Anh thi bam loa khong
nghe gi. Do la loi nguoi dung bao ("an vo loa khong nghe gi").

Nay moi tu co mot file MP3 rieng, phat bang the <audio> — chay giong nhau tren
moi may, khong can mang sau lan tai dau, khong phu thuoc giong he dieu hanh.

Nguon: Google Translate TTS (mien phi, khong can API key). Chat luong du tot cho
mot tu don le — khac voi doc ca doan hoi thoai.

Cach dung:
  python scripts/generate-vocab-audio.py            # sinh phan con thieu
  python scripts/generate-vocab-audio.py --check    # chi kiem, khong tai
  python scripts/generate-vocab-audio.py --force    # sinh lai tat ca
  python scripts/generate-vocab-audio.py --limit 20 # lam 20 tu dau (de thu)
"""

import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "src" / "data" / "vocab"
OUT_DIR = ROOT / "public" / "audio" / "vocab"
MANIFEST = OUT_DIR / "manifest.json"

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
TTS_URL = "https://translate.google.com/translate_tts"


def read_words() -> list[dict]:
    """
    Doc `id` + `word` cua tung tu tu cac tep chu de.

    Chi boc hai truong can cho ten file va noi dung doc; khong can doc ca cau
    truc TypeScript.
    """
    words = []
    for path in sorted(DATA_DIR.glob("*.ts")):
        if path.name in ("index.ts", "vocab.test.ts"):
            continue
        text = path.read_text(encoding="utf-8")
        for m in re.finditer(
            r"\{\s*id:\s*'(v-\d{4})',\s*word:\s*'((?:[^'\\]|\\.)*)'", text
        ):
            word_id = m.group(1)
            word = m.group(2).replace("\\'", "'")
            words.append({"id": word_id, "word": word})
    return words


def fetch_tts(text: str, retries: int = 3) -> bytes | None:
    """Tai mot file MP3 tu Google Translate TTS."""
    params = urllib.parse.urlencode(
        {"ie": "UTF-8", "q": text, "tl": "en", "client": "tw-ob"}
    )
    url = f"{TTS_URL}?{params}"

    for attempt in range(retries):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(request, timeout=30) as response:
                data = response.read()
            if len(data) > 800 and data[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2", b"ID"):
                return data
            # Mot so truong hop Google tra ve trang loi HTML thay vi MP3.
            if len(data) > 800:
                return data
        except Exception:  # noqa: BLE001
            pass
        time.sleep(1.2 * (attempt + 1))
    return None


def main() -> int:
    check_only = "--check" in sys.argv
    force = "--force" in sys.argv
    limit = None
    for i, arg in enumerate(sys.argv):
        if arg == "--limit" and i + 1 < len(sys.argv):
            limit = int(sys.argv[i + 1])

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    manifest: dict[str, str] = {}
    if MANIFEST.exists():
        try:
            manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            manifest = {}

    words = read_words()
    print(f"Tim thay {len(words)} tu.")

    missing = [
        w for w in words if force or not (OUT_DIR / f"{w['id']}.mp3").exists()
    ]
    if limit:
        missing = missing[:limit]

    print(f"Can sinh: {len(missing)} file.\n")

    if check_only:
        print("(che do --check, khong tai)")
        return 0

    made = 0
    failed = 0
    quota_hit = 0

    for index, item in enumerate(missing, start=1):
        target = OUT_DIR / f"{item['id']}.mp3"
        data = fetch_tts(item["word"])

        if data is None:
            failed += 1
            quota_hit += 1
            print(f"  [{index}/{len(missing)}] {item['id']} '{item['word']}': FAIL")
            # Ba lan lien tiep that bai thi nghi bi chan tam thoi.
            if quota_hit >= 5:
                print("\nNhieu lan that bai lien tiep — dung de tranh bi chan.")
                break
            continue

        quota_hit = 0
        target.write_bytes(data)
        manifest[item["id"]] = item["word"]
        made += 1

        if index % 25 == 0 or index == len(missing):
            print(f"  [{index}/{len(missing)}] da sinh {made} file")

        # Google gioi han toc do; 0,35s giu duoi nguong.
        time.sleep(0.35)

    MANIFEST.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=0, sort_keys=True),
        encoding="utf-8",
    )

    total = len(list(OUT_DIR.glob("*.mp3")))
    print(f"\nXong: sinh moi {made}, that bai {failed}. Tong so file: {total}/{len(words)}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
