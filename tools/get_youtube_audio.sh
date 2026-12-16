#!/usr/bin/env bash
# 教会のYouTube礼拝配信から音声だけを取り出す（教会自身の配信に限って使う）
# 使い方: bash tools/get_youtube_audio.sh "https://www.youtube.com/watch?v=XXXX" 2026-12-20
# 必要: pip install yt-dlp と ffmpeg
set -euo pipefail
URL="${1:?YouTubeのURLを指定してください}"
DAY="${2:?礼拝日 YYYY-MM-DD を指定してください}"
mkdir -p inbox
yt-dlp -x --audio-format m4a -o "inbox/${DAY}.%(ext)s" "$URL"
echo "完了: inbox/${DAY}.m4a  →  次は python tools/transcribe.py inbox/${DAY}.m4a"
