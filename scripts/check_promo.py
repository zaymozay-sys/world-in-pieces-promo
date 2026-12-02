"""Validate independent promo assets and its two intentional links to the game."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import re

ROOT = Path(__file__).resolve().parents[1]
GAME = 'https://zaymozay-sys.github.io/world-in-pieces/'

class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.assets = set()
        self.frames = set()
        self.play = False
    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == 'data-legend-src' and value:
                self.frames.add(value)
            if tag == 'a' and key == 'href' and value == GAME:
                self.play = True
            if key in {'src','href','data-full','data-legend-src'} and value:
                parsed = urlsplit(value)
                if not parsed.scheme and not parsed.netloc and parsed.path:
                    self.assets.add(unquote(parsed.path))

source = (ROOT / 'index.html').read_text(encoding='utf-8')
refs = References()
refs.feed(source)
for value in re.findall(r'url\(\s*["\']?([^"\')]+)', source):
    parsed = urlsplit(value.strip())
    if not parsed.scheme and not parsed.netloc and parsed.path:
        refs.assets.add(unquote(parsed.path))
for path in refs.assets:
    assert (ROOT / path).is_file(), f'Missing promo asset: {path}'
assert refs.play, 'Missing link to the game'
assert refs.frames == {GAME + 'hero.html?demo=1&promo=1&lang=' + lang for lang in ('ru','en')}, refs.frames
print(f'Promo: {len(refs.assets)} local paths and both hero frames verified')
