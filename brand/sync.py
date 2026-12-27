"""Export the compact BYOBOTS signature to each standalone web source tree."""
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[1]
source = (root / 'brand/BYOBOTS.svg').read_text(encoding='utf-8')
# Reuse the same letter outlines and trademark in every colorway.
letters = source[source.index('  <g transform="translate(281 34)'):source.index('  <path stroke="#ffba46"')]
letters = letters.replace('translate(281 34)', 'translate(12 1)').replace('url(#ice)', 'currentColor')
outlines = ''.join(re.findall(r'    <path id="[BO]".*?\n', source))
mark = ('<svg class="wordmark" xmlns="http://www.w3.org/2000/svg" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 624 82" '
        'role="img" aria-label="BYOBOTS™">\n'
        '  <title>BYOBOTS™ · Build Your Own Bots</title>\n'
        '  <defs>\n' + outlines + '  </defs>\n' + letters + '</svg>\n')
for key in ('B', 'O'):
    mark = mark.replace(f'id="{key}"', f'id="byobots-{key}"').replace(
        f'href="#{key}"', f'href="#byobots-{key}"')
for name in ('Derby', 'FoxyBot', 'Riff-Deck'):
    output = root / name / 'web/wordmark.svg'
    if '--check' in sys.argv:
        if output.read_bytes() != mark.encode('utf-8'):
            raise SystemExit(f'{name} signature needs python3 brand/sync.py')
    else:
        output.write_bytes(mark.encode('utf-8'))
