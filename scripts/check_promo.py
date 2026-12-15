"""Validate independent promo assets and its two intentional links to the game."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import re

ROOT = Path(__file__).resolve().parents[1]
GAME = 'https://wipgame.ru/'
LEGACY = 'https://zaymozay-sys.github.io/world-in-pieces/'

class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.assets = set()
        self.frames = set()
        self.play = 0
        self.transfer = 0
    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            link = dict(attrs)
            if 'play-btn' in link.get('class','').split():
                assert link.get('href') == GAME, link
                self.play += 1
            if link.get('href') == LEGACY + 'transfer.html':
                self.transfer += 1
        for key, value in attrs:
            if key == 'data-legend-src' and value:
                self.frames.add(value)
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
assert refs.play == 5 and refs.transfer == 2, (refs.play, refs.transfer)
assert refs.frames == {LEGACY + 'hero.html?demo=1&promo=1&lang=' + lang for lang in ('ru','en')}, refs.frames
print(f'Promo: {len(refs.assets)} local paths and both hero frames verified')
