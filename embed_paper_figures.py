"""Convert the two publisher images in index.html to embedded Base64.
Run: python embed_paper_figures.py
Optional: save original PNG files next to this script as tang2025-fig7.png
and zou2020-fig5.png if automatic downloads are blocked.
"""
from pathlib import Path
from urllib.request import Request, urlopen
import base64
import re
import sys
import struct

root = Path(__file__).resolve().parent
src = root / 'index.html'
dst = root / 'index_base64.html'
html = src.read_text(encoding='utf-8')
for key in ('tang2025-fig7', 'zou2020-fig5'):
    pattern = re.compile(r'(data-paper-figure="' + re.escape(key) + r'"\s+src=")([^"]+)(")')
    match = pattern.search(html)
    if not match or len(pattern.findall(html)) != 1:
        sys.exit(f'Invalid or missing image: {key}')
    local = root / f'{key}.png'
    try:
        if local.exists():
            data = local.read_bytes()
        else:
            req = Request(match.group(2), headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'image/png,image/*;q=0.8'})
            with urlopen(req, timeout=35) as response:
                data = response.read()
        if len(data) < 33 or data[:8] != b'\x89PNG\r\n\x1a\n' or data[12:16] != b'IHDR':
            raise ValueError('Not a PNG image. Save the original publisher PNG locally and retry.')
        w, h = struct.unpack('>II', data[16:24])
        if w < 500 or h < 250:
            raise ValueError(f'Unexpected image dimensions: {w} x {h}')
        uri = 'data:image/png;base64,' + base64.b64encode(data).decode('ascii')
        html = pattern.sub(lambda m: m.group(1) + uri + m.group(3), html, count=1)
        print(f'{key}: {w} x {h}, {len(data):,} bytes embedded.')
    except Exception as e:
        sys.exit(f'{key}: {e}\nDownload the original PNG from {match.group(2)} and save as {local.name}, then run again. No HTML output was overwritten.')
assert html.count('data-paper-figure=') == 2
html = html.replace('<!-- Published figures; use embed_paper_figures.py to convert the two image src attributes to Base64 before deployment. -->','<!-- Published figures embedded as original PNG bytes (Base64). -->')
dst.write_text(html, encoding='utf-8')
print(f'Saved: {dst}')
