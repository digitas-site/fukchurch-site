#!/usr/bin/env python3
"""礼拝の録音を文字起こしする（手元のパソコンで動く。音声は外部に送らない）。

使い方:
  python tools/transcribe.py inbox/2026-12-20.m4a
  python tools/transcribe.py inbox/2026-12-20.m4a --date 2026-12-20 --lang mixed
  python tools/transcribe.py inbox/2026-12-20.m4a --model medium   # 速さ優先

出力:
  transcripts/<日付>.txt   … [分:秒] 付きの読みやすい文字起こし
  transcripts/<日付>.json  … 区間ごとの開始・終了・言語・本文

言語 (--lang):
  mixed … 区間ごとに日本語／韓国語を判定（既定。日韓両語の説教向け）
  ja / ko … 片方の言語に固定（片方だけの説教なら精度が上がる）

必要なもの: pip install -r requirements.txt と ffmpeg
初回はモデル（large-v3 は約3GB）を自動でダウンロードします。
"""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "transcripts"


def guess_date(path: Path) -> str:
    m = re.search(r"(20\d{2})[-_.]?(\d{2})[-_.]?(\d{2})", path.name)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    return date.today().isoformat()


def mmss(sec: float) -> str:
    sec = int(sec)
    return f"{sec // 3600:01d}:{sec % 3600 // 60:02d}:{sec % 60:02d}" if sec >= 3600 else f"{sec // 60:02d}:{sec % 60:02d}"


def main() -> int:
    ap = argparse.ArgumentParser(description="礼拝音声の文字起こし")
    ap.add_argument("audio", type=Path)
    ap.add_argument("--date", help="礼拝日 YYYY-MM-DD（省略時はファイル名から推測）")
    ap.add_argument("--lang", default="mixed", choices=["mixed", "ja", "ko"])
    ap.add_argument("--model", default="large-v3", help="large-v3（高精度）/ medium / small")
    ap.add_argument("--device", default="auto", help="auto / cpu / cuda")
    args = ap.parse_args()

    if not args.audio.exists():
        print(f"音声ファイルが見つかりません: {args.audio}", file=sys.stderr)
        return 1
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("faster-whisper が入っていません。 pip install -r requirements.txt を実行してください。", file=sys.stderr)
        return 1

    day = args.date or guess_date(args.audio)
    OUT.mkdir(exist_ok=True)
    compute = "int8" if args.device in ("auto", "cpu") else "float16"
    print(f"モデル {args.model} を読み込み中…（初回はダウンロードに時間がかかります）")
    model = WhisperModel(args.model, device=args.device, compute_type=compute)

    # 教会でよく出る言葉をヒントとして渡すと、固有名詞の誤変換が減る
    prompt = "福岡中央教会。辛治善牧師。在日大韓基督教会。主日礼拝。聖書。イエス・キリスト。아멘. 하나님. 예수 그리스도. 설교."
    kw = dict(beam_size=5, vad_filter=True, initial_prompt=prompt, condition_on_previous_text=False)
    if args.lang == "mixed":
        try:
            segments, info = model.transcribe(str(args.audio), multilingual=True, **kw)
        except TypeError:
            print("※ この faster-whisper は区間ごとの言語判定に未対応です。ja で処理します（pip install -U faster-whisper で更新可）。")
            segments, info = model.transcribe(str(args.audio), language="ja", **kw)
    else:
        segments, info = model.transcribe(str(args.audio), language=args.lang, **kw)

    rows = []
    for seg in segments:
        lang = getattr(seg, "language", None) or getattr(info, "language", None) or args.lang
        rows.append({"start": round(seg.start, 2), "end": round(seg.end, 2), "lang": lang, "text": seg.text.strip()})
        print(f"[{mmss(seg.start)}] {seg.text.strip()}")

    meta = {"date": day, "audio": str(args.audio), "model": args.model, "lang_mode": args.lang,
            "duration_sec": round(getattr(info, "duration", 0) or 0, 1), "segments": rows}
    (OUT / f"{day}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [f"# 文字起こし {day}（{args.audio.name} / {args.model}）", ""]
    lines += [f"[{mmss(r['start'])}] ({r['lang']}) {r['text']}" for r in rows]
    (OUT / f"{day}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n完了: transcripts/{day}.txt と transcripts/{day}.json を作りました（{len(rows)} 区間）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
