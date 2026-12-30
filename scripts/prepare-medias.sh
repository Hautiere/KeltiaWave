#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: scripts/prepare-medias.sh [MODE] [URL [OUTPUT_FOLDER]]

Download media from a URL or process existing local files.
With no mode or URL, display the menu. Choose one operation at a time.
Downloads process a single video, without its playlist.
Default folder: download next to this script (scripts/download).
Download dependencies: python3, yt-dlp and ffmpeg (macOS: brew install yt-dlp ffmpeg).
--subtitles: download MP4 + generate Breton Vosk/Whisper SRTs + align Whisper to Vosk.
--srt: download MP4 + generate Vosk/Whisper SRTs, without alignment.
--mp4: download MP4 from a URL, without subtitles.
--mp3: download MP3 from a URL, without subtitles.
--mp3-srt: download MP3 + generate Vosk/Whisper SRTs.
--mp3-subtitles: download MP3 + generate Vosk/Whisper SRTs + align Whisper.
--mp3-vosk: download MP3 + transcribe with Vosk only.
--mp3-whisper: download MP3 + transcribe with Whisper only.
Subtitle generation requires the local backend.
--convert-mp4: select MP4 files in scripts/download and convert them to MP3.
--local-subtitles: select existing MP4 files + generate Vosk/Whisper SRTs + align Whisper.
                   Requires the local backend; no download.
--local-mp3-subtitles: same pipeline for existing MP3 files; no download.
--local-mp3-vosk: transcribe existing MP3 files with Vosk only.
--local-mp3-whisper: transcribe existing MP3 files with Whisper only.
--engine vosk|whisper|both: select engines for subtitle generation (both by default).
Existing media, SRTs and up-to-date Whisper Sync results are bypassed explicitly.
--remove-music-mp3: select MP3 files and remove music passages with YAMNet.
--remove-music-mp4: same for MP4; cut video and audio together.
                    Uses scripts/.venv-music if available; no backend required.
--max-words N: maximum words per subtitle (14).
--max-lines N: maximum lines per subtitle (1).
--max-chars N: maximum characters per line (35, except longer words).
--referer URL: player origin page (e.g. https://www.brezhoweb.bzh/).
Place options before the URL.
EOF
}

convert_local_mp4() {
  local script_dir download_dir source target stem version
  local -a videos
  script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
  download_dir="$script_dir/download"
  videos=()
  while IFS= read -r -d '' source; do
    videos+=("$source")
  done < <(find "$download_dir" -type f -iname '*.mp4' -print0)
  if [[ ${#videos[@]} -eq 0 ]]; then
    echo "No MP4 files in $download_dir." >&2
    return 1
  fi
  command -v ffmpeg >/dev/null 2>&1 || { echo "ffmpeg is required : brew install ffmpeg" >&2; return 1; }
  echo "MP4 files available in $download_dir :"
  local index=1 choice
  for source in "${videos[@]}"; do
    printf '  %s. %s\n' "$index" "${source#"$download_dir"/}"
    index=$((index + 1))
  done
  local part valid selected_index
  local -a parts selected
  while true; do
    read -r -p "MP4 numbers to convert (e.g. 1,3,4): " choice || return 2
    selected=()
    valid=1
    if [[ ! "$choice" =~ ^[[:space:]]*[0-9]+[[:space:]]*(,[[:space:]]*[0-9]+[[:space:]]*)*$ ]]; then
      valid=0
    else
      IFS=',' read -r -a parts <<< "$choice"
      for part in "${parts[@]}"; do
        part="${part//[[:space:]]/}"
        if [[ ${#part} -gt 9 ]]; then valid=0; break; fi
        index=$((10#$part))
        if (( index < 1 || index > ${#videos[@]} )); then valid=0; break; fi
        # Une sélection répétée ne doit pas produire plusieurs copies.
        selected_index=0
        for part in ${selected[@]+"${selected[@]}"}; do
          [[ "$part" == "$index" ]] && selected_index=1
        done
        [[ "$selected_index" == 1 ]] || selected+=("$index")
      done
    fi
    [[ "$valid" == 1 ]] && break
    echo "Choose numbers from 1 to ${#videos[@]}, separated by commas."
  done
  for index in "${selected[@]}"; do
    source="${videos[index-1]}"
    stem="${source%.*}"
    target="$stem.mp3"
    version=2
    while [[ -e "$target" ]]; do
      target="$stem-v$version.mp3"
      version=$((version + 1))
    done
    ffmpeg -nostdin -n -i "$source" -map 0:a:0 -vn -codec:a libmp3lame -q:a 0 "$target" || return "$?"
    printf 'MP3 saved: %s\n' "$target"
  done
}

subtitles=0
sync=0
local_subtitles=0
local_sync=1
engine=both
music_type=""
explicit_mode=0
media=mp4
referer=""
max_words=14
max_lines=1
max_chars=35
format_options=()
while [[ $# -gt 0 ]]; do
case "$1" in
  --convert-mp4) convert_local_mp4; exit $? ;;
  --local-subtitles) local_subtitles=1; explicit_mode=1; shift ;;
  --local-mp3-subtitles) local_subtitles=mp3; explicit_mode=1; shift ;;
  --local-mp3-vosk) local_subtitles=mp3; local_sync=0; engine=vosk; explicit_mode=1; shift ;;
  --local-mp3-whisper) local_subtitles=mp3; local_sync=0; engine=whisper; explicit_mode=1; shift ;;
  --remove-music-mp3) music_type=mp3; explicit_mode=1; shift ;;
  --remove-music-mp4) music_type=mp4; explicit_mode=1; shift ;;
  --referer)
    if [[ $# -lt 2 || ! "$2" =~ ^https?:// ]]; then
      echo "--referer requires an HTTP or HTTPS URL." >&2
      exit 2
    fi
    referer="$2"; shift 2 ;;
  --subtitles) subtitles=1; sync=1; explicit_mode=1; shift ;;
  --srt) subtitles=1; explicit_mode=1; shift ;;
  --mp4) explicit_mode=1; shift ;;
  --mp3) media=mp3; explicit_mode=1; shift ;;
  --mp3-srt) media=mp3; subtitles=1; explicit_mode=1; shift ;;
  --mp3-subtitles) media=mp3; subtitles=1; sync=1; explicit_mode=1; shift ;;
  --mp3-vosk) media=mp3; subtitles=1; engine=vosk; explicit_mode=1; shift ;;
  --mp3-whisper) media=mp3; subtitles=1; engine=whisper; explicit_mode=1; shift ;;
  --engine)
    if [[ $# -lt 2 || ! "$2" =~ ^(vosk|whisper|both)$ ]]; then
      echo "--engine requires vosk, whisper or both." >&2
      exit 2
    fi
    engine="$2"
    if [[ "$engine" != both ]]; then sync=0; local_sync=0; fi
    shift 2 ;;
  --max-words|--max-lines|--max-chars)
    option="$1"
    if [[ $# -lt 2 || ! "$2" =~ ^[1-9][0-9]*$ ]]; then
      echo "$option requires a positive integer." >&2
      exit 2
    fi
    case "$option" in
      --max-words) max_words="$2" ;;
      --max-lines) max_lines="$2" ;;
      --max-chars) max_chars="$2" ;;
    esac
    format_options+=("$option" "$2")
    shift 2 ;;
  --help|-h) usage; exit 0 ;;
  --*) echo "Unknown option: $1" >&2; exit 2 ;;
  *) break ;;
esac
done
if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
  usage
  exit 0
fi
if [[ $# -gt 2 ]]; then
  usage >&2
  exit 2
fi
run_local_subtitles() {
  local script_dir filter=--mp4-only
  local -a align_args
  align_args=()
  if [[ "$local_sync" == 1 && "$engine" == both ]]; then align_args+=(--align); fi
  if [[ "${1:-}" == --mp3-only ]]; then
    filter=--mp3-only
    shift
  fi
  script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
  exec python3 "$script_dir/generate-video-subtitles.py" "$filter" --engine "$engine" \
    ${align_args[@]+"${align_args[@]}"} "$@" \
    --max-words "$max_words" --max-lines "$max_lines" --max-chars "$max_chars"
}
run_remove_music() {
  local script_dir python=python3
  script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
  if [[ -x "$script_dir/.venv-music/bin/python" ]]; then
    python="$script_dir/.venv-music/bin/python"
  fi
  exec "$python" "$script_dir/remove-music-batch.py" --interactive --media-type "$1"
}
if [[ -n "$music_type" ]]; then
  if [[ $# -ne 0 ]]; then
    echo "Music removal selects files from scripts/download; do not provide a URL." >&2
    exit 2
  fi
  run_remove_music "$music_type"
fi
if [[ "$local_subtitles" != 0 ]]; then
  if [[ $# -ne 0 ]]; then
    echo "Local subtitle modes select files from scripts/download; do not provide a URL." >&2
    exit 2
  fi
  if [[ "$local_subtitles" == mp3 ]]; then
    run_local_subtitles --mp3-only
  fi
  run_local_subtitles
fi
if [[ $# -eq 0 && "$explicit_mode" == 0 ]]; then
  echo "What would you like to prepare?"
  echo ""
  echo "From a URL — download media (local backend required for SRT generation):"
  echo "  1. Download MP4 from a URL + generate Vosk/Whisper SRTs + align Whisper to Vosk"
  echo "  2. Download MP4 from a URL, without subtitles"
  echo "  3. Download MP4 from a URL + generate Vosk/Whisper SRTs"
  echo "  4. Download MP3 from a URL, without subtitles"
  echo "  5. Download MP3 from a URL + generate Vosk/Whisper SRTs"
  echo "  6. Download MP3 from a URL + generate Vosk/Whisper SRTs + align Whisper to Vosk"
  echo "  18. Download MP3 from a URL + transcribe with Vosk only"
  echo "  19. Download MP3 from a URL + transcribe with Whisper only"
  echo ""
  echo "Existing files in scripts/download — no download or backend required:"
  echo "  7. Reformat existing Vosk SRTs (characters and lines)"
  echo "  8. Reformat existing Whisper SRTs (characters and lines)"
  echo "  9. Reformat existing pairs of Vosk and Whisper SRTs"
  echo "  10. Reformat previously aligned Whisper SRTs"
  echo "  11. Align existing Whisper SRT timings to their Vosk references"
  echo "  12. Convert existing MP4 files to MP3 (keep the MP4 files)"
  echo ""
  echo "Existing media files in scripts/download — local backend required:"
  echo "  13. Generate Vosk/Whisper SRTs from existing MP4 files + align Whisper to Vosk"
  echo "  14. Generate MP3 + Vosk/Whisper SRTs + aligned SRTs from existing MP4 files"
  echo "  15. Generate Vosk/Whisper SRTs from existing MP3 files + align Whisper to Vosk"
  echo "  20. Transcribe existing MP3 files with Vosk only"
  echo "  21. Transcribe existing MP3 files with Whisper only"
  echo "  File selection: one or more numbers, e.g. 1,3,4."
  echo ""
  echo "Music removal — YAMNet environment required, no backend:"
  echo "  16. Remove music passages from existing MP3 files (keep originals)"
  echo "  17. Remove music passages from existing MP4 files (cut video and audio together)"
  echo ""
  while true; do
    if ! read -r -p "Your choice [1-21, Enter = 1]: " choice; then
      echo "No choice received." >&2
      exit 2
    fi
    case "$choice" in
      1|"") subtitles=1; sync=1; break ;;
      2) break ;;
      3) subtitles=1; break ;;
      4) media=mp3; break ;;
      5) media=mp3; subtitles=1; break ;;
      6) media=mp3; subtitles=1; sync=1; break ;;
      7|8|9|10)
        case "$choice" in 7) engine=vosk ;; 8) engine=whisper ;; 9) engine=both ;; 10) engine=whisper-sync ;; esac
        script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
        exec python3 "$script_dir/reformat-srt.py" --engine "$engine" ${format_options[@]+"${format_options[@]}"} ;;
      11)
        script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
        exec python3 "$script_dir/synchro-whisper-vosk.py" ${format_options[@]+"${format_options[@]}"} ;;
      12) convert_local_mp4; exit $? ;;
      13) run_local_subtitles ;;
      14) run_local_subtitles --mp3 ;;
      15) run_local_subtitles --mp3-only ;;
      16) run_remove_music mp3 ;;
      17) run_remove_music mp4 ;;
      18) media=mp3; subtitles=1; engine=vosk; break ;;
      19) media=mp3; subtitles=1; engine=whisper; break ;;
      20) engine=vosk; local_sync=0; run_local_subtitles --mp3-only ;;
      21) engine=whisper; local_sync=0; run_local_subtitles --mp3-only ;;
      *) echo "Choose a number from 1 to 21." ;;
    esac
  done
fi
url="${1:-}"
if [[ $# -eq 0 ]]; then
  if ! read -r -p "Video URL to download (YouTube, Vimeo…): " url; then
    echo "Error: no URL received." >&2
    exit 2
  fi
fi
# Accept links copied from rich-text chat clients.
if [[ "$url" =~ ^\[.*\]\((https?://.*)\)$ ]]; then
  url="${BASH_REMATCH[1]}"
fi
case "$url" in
  https://*|http://*) ;;
  *) echo "Error: provide an HTTP or HTTPS URL." >&2; exit 2 ;;
esac

command -v python3 >/dev/null 2>&1 || { echo "Missing dependency: python3" >&2; exit 1; }

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
output_dir="${2:-$script_dir/download}"
mkdir -p -- "$output_dir"
echo "Download folder: $output_dir"
cache_url="$url"
cached_path="$(python3 "$script_dir/media_download_cache.py" get "$output_dir" "$media" "$cache_url")"
output_template="$(python3 "$script_dir/media_download_cache.py" template "$output_dir" "$media" "$url")"

# Brezhoweb pages expose their Vimeo player in HTML, but yt-dlp does
# not have an extractor for these pages. Resolve only this known host.
if [[ -z "$cached_path" ]]; then
for dependency in yt-dlp ffmpeg; do
  if ! command -v "$dependency" >/dev/null 2>&1; then
    echo "Error: $dependency is required. macOS: brew install yt-dlp ffmpeg" >&2
    exit 1
  fi
done
case "$url" in
  https://www.brezhoweb.bzh/*|https://brezhoweb.bzh/*)
    for dependency in python3 curl; do
      command -v "$dependency" >/dev/null 2>&1 || { echo "Missing dependency: $dependency" >&2; exit 1; }
    done
    page_url="$url"
    url="$(curl --fail --silent --show-error --location -- "$page_url" | python3 -c '
import html, re, sys
page = html.unescape(sys.stdin.read()).replace("\\/", "/")
match = re.search(r"https://player\.vimeo\.com/video/[0-9]+(?:[?][^\s\"<>]*)?", page)
if not match:
    sys.exit("Error: no Vimeo player found on this Brezhoweb page.")
print(match.group(0))
')"
    if [[ -z "$referer" ]]; then referer="$page_url"; fi
    echo "Vimeo player: $url"
    ;;
esac
fi

extra_args=()
if [[ -n "$referer" ]]; then
  extra_args+=(--referer "$referer")
fi
format_args=(--format 'bv[ext=mp4]+ba[ext=m4a]/bv[ext=mp4]+ba[ext=mp4]/b[ext=mp4]' --merge-output-format mp4 --remux-video mp4)
if [[ "$media" == mp3 ]]; then
  format_args=(--format 'ba/b' --extract-audio --audio-format mp3 --audio-quality 0)
fi
result_file="$(mktemp)"
trap 'rm -f -- "$result_file"' EXIT
extra_args+=(--print-to-file 'after_move:%(filepath)j' "$result_file")

if [[ -n "$cached_path" ]]; then
  video_path="$cached_path"
  echo "Bypass download and conversion: media already exists, preserved: $video_path"
else
yt-dlp \
  --ignore-config \
  --no-playlist \
  --no-overwrites \
  --no-post-overwrites \
  --progress \
  --progress-template 'download:Download: %(progress._percent_str)s | %(progress._speed_str)s | remaining: %(progress._eta_str)s' \
  "${format_args[@]}" \
  --paths "$output_dir" \
  --trim-filenames 180 \
  --output "$output_template" \
  --print "after_move:${media} saved: %(filepath)s" \
  ${extra_args[@]+"${extra_args[@]}"} \
  -- "$url"
video_path="$(python3 -c 'import json,sys; print(json.loads(open(sys.argv[1]).read().strip()))' "$result_file")"
python3 "$script_dir/media_download_cache.py" put "$output_dir" "$media" "$cache_url" "$video_path"
fi

if [[ "$subtitles" == 1 ]]; then
  generation_args=(--engine "$engine" --max-words "$max_words" --max-lines "$max_lines" --max-chars "$max_chars")
  if [[ "$sync" == 1 && "$engine" == both ]]; then
    generation_args+=(--align)
  fi
  echo "Processing requested transcription stages ($engine)…"
  python3 "$script_dir/generate-video-subtitles.py" "$video_path" "${generation_args[@]}"
  echo "Done: files available in $output_dir"
fi
