"""Name media downloads and remember completed files separately for MP3 and MP4."""
import argparse
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import unquote, urlsplit


def output_template(url):
    # Leave space for .part files, ASR prefixes and synchronization reports.
    default = '%(title).120B [%(id).32B].%(ext)s'
    parsed = urlsplit(url)
    if parsed.hostname == 'media.radiofrance-podcast.net':
        match = re.fullmatch(r'27756-(\d{2})\.(\d{2})\.(\d{4})-[^/]+\.mp3',
                             unquote(parsed.path).rsplit('/', 1)[-1], re.I)
        if match:
            day, month, year = map(int, match.groups())
            try:
                episode_date = date(year, month, day)
            except ValueError:
                return default
            # Radio France programme 27756 = Keleier Breizh 6e30.
            return f'Keleier-{episode_date.isoformat()}-0630.%(ext)s'
    return default


def load(folder):
    try:
        value = json.loads((folder/'.prepare-downloads.json').read_text())
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def key(media, url):
    # Keep query parameters / signed URLs out of the index.
    return media+':'+hashlib.sha256(url.encode()).hexdigest()


def lookup(folder, media, url):
    relative = load(folder).get(key(media, url))
    if not isinstance(relative, str):
        return None
    path = (folder/relative).resolve()
    if not path.is_relative_to(folder) or path.suffix.lower() != '.'+media:
        return None
    if path.is_file() and path.stat().st_size:
        return path
    # Accommodate files organized into subdirectories after downloading.
    matches = [p for p in folder.rglob('*')
               if p.name == path.name and p.is_file() and p.stat().st_size
               and p.resolve().is_relative_to(folder)]
    return matches[0] if len(matches) == 1 else None


def remember(folder, media, url, path):
    path = path.resolve()
    if (not path.is_relative_to(folder) or not path.is_file()
            or not path.stat().st_size or path.suffix.lower() != '.'+media):
        return
    data = load(folder)
    data[key(media, url)] = str(path.relative_to(folder))
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=folder,
                                     prefix='.prepare-downloads-', delete=False) as handle:
        temporary = Path(handle.name)
        json.dump(data, handle, ensure_ascii=False, indent=2)
    try:
        os.replace(temporary, folder/'.prepare-downloads.json')
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('get', 'put', 'template'))
    parser.add_argument('folder', type=Path)
    parser.add_argument('media', choices=('mp3', 'mp4'))
    parser.add_argument('url')
    parser.add_argument('path', nargs='?', type=Path)
    args = parser.parse_args()
    folder = args.folder.expanduser().resolve()
    if args.action == 'template':
        print(output_template(args.url))
    elif args.action == 'get':
        path = lookup(folder, args.media, args.url)
        if path:
            print(path)
    else:
        if args.path is None:
            parser.error('put requires a media path')
        try:
            remember(folder, args.media, args.url, args.path)
        except OSError:
            print('Download index unavailable; the media file is preserved.', file=sys.stderr)


if __name__ == '__main__':
    main()
