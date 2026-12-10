"""Build the README images.

Writes (to the repo root):
  panels.svg            banner: title, intro, ASCII art, "currently working on"
  stats.svg             terminal-style GitHub stats (uptime, languages, top-languages bar)
  linkedin-button.svg   button image (linked from README.md)
  itchio-button.svg     button image (linked from README.md)

Stats are fetched from the GitHub API. If that fails, the last good numbers in
change/stats_cache.json are used, so the images always build.

Run:  python change/build_panels_svg.py
"""
import datetime as dt
import html
import json
import os
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
GITHUB_USER = 'A795da'

#editable text 
INTRO = ('# I am Ada. I love Java and currently trying to learn '
         'different things about different topics.')
WORKING_ON_LABEL = 'Currently Working on:'
WORKING_ON = ['graduation project']
PROMPT = 'A795da@github'
# shown first in the Languages row; languages found in your repos are added after these
LANGUAGES = ['Python', 'C++', 'C', 'C#', 'Java', 'SQL']
BUTTONS = {
    'linkedin-button.svg': '[ Connect on LinkedIn ]',
    'itchio-button.svg': '[ Connect to me on itch.io ]',
}

#style
MONO = "Consolas, Menlo, 'Courier New', monospace"
SERIF = "Georgia, 'Times New Roman', serif"
MONO_W = 0.55
BRAILLE_W = 0.733 
FG = '#fff'
DIM = '#9a9a9a'
BG = '#000'


def esc(s):
    return html.escape(s, quote=True)


def svg_open(w, h):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{w}" height="{h}">',
        f'<rect width="{w}" height="{h}" fill="{BG}"/>',
    ]


def write(name, parts):
    (ROOT / name).write_text('\n'.join(parts + ['</svg>']) + '\n', encoding='utf-8')


#ASCII art
def trim_art(lines):
    """Drop the shared left margin and trailing spaces (braille blank counts as space)."""
    norm = [l.replace('⠀', ' ') for l in lines]
    filled = [l for l in norm if l.strip()]
    lead = min(len(l) - len(l.lstrip()) for l in filled)
    out = [l[lead:].rstrip() for l in lines]
    return out, max(len(l.replace('⠀', ' ').rstrip()) for l in out)


def art_block(lines, x, y, fs, char_w_em=MONO_W, family=MONO):
    """Monospace block. textLength pins each line's width, so the art keeps its
    shape whichever monospace font the viewer's machine falls back to."""
    cw = fs * char_w_em
    parts = [f'<text font-family="{family}" font-size="{fs:.2f}" fill="{FG}" '
             f'xml:space="preserve" style="white-space:pre">']
    for i, line in enumerate(lines):
        if not line.replace('⠀', ' ').strip():
            continue
        parts.append(
            f'<tspan x="{x:.1f}" y="{y + fs * (i + 1) - fs * 0.2:.1f}" '
            f'textLength="{len(line) * cw:.1f}" lengthAdjust="spacingAndGlyphs">'
            f'{esc(line)}</tspan>')
    parts.append('</text>')
    return parts


def split_two_lines(text):
    """Split at the space closest to the middle."""
    mid = len(text) // 2
    spaces = [i for i, c in enumerate(text) if c == ' ']
    cut = min(spaces, key=lambda i: abs(i - mid))
    return [text[:cut], text[cut + 1:]]


# banner
def build_banner():
    data = json.loads((HERE / 'panels_layout_data.json').read_text(encoding='utf-8'))
    plain = [b for b in data['blocks'] if b['type'] == 'plain']
    title = next(b for b in plain if len(b['lines']) == 7)['lines']
    braille = next(b for b in plain if any('⠀' <= c <= '⣿' for c in b['lines'][0]))['lines']
    bird = next(b for b in plain if len(b['lines']) > 30)['lines']
    avatar = data['avatar']['lines']

    W, M, GAP = 960, 20, 16
    title, title_n = trim_art(title)
    avatar, avatar_n = trim_art(avatar)
    bird, bird_n = trim_art(bird)
    braille, braille_n = trim_art(braille)

    parts = []

    # title, scaled to the full width
    fs_t = min(9.0, (W - 2 * M) / (title_n * MONO_W))
    tw = title_n * MONO_W * fs_t
    parts += art_block(title, (W - tw) / 2, 24, fs_t)
    y0 = 24 + len(title) * fs_t + 10  # top of the art row

    fs_a = 7.0
    aw, ah = avatar_n * MONO_W * fs_a, len(avatar) * fs_a
    bw, bh = bird_n * MONO_W * fs_a, len(bird) * fs_a
    parts += art_block(avatar, M, y0 + 2, fs_a)
    parts += art_block(bird, W - M - bw, y0 - 2, fs_a)

    intro_cx = 580
    intro_lines = split_two_lines(INTRO)
    for i, line in enumerate(intro_lines):
        parts.append(f'<text x="{intro_cx}" y="{y0 + 40 + i * 28:.1f}" text-anchor="middle" '
                     f'font-family="{SERIF}" font-size="20" fill="{FG}">{esc(line)}</text>')
    intro_bottom = y0 + 40 + (len(intro_lines) - 1) * 28  # last baseline

    GAP_FISH = 38
    fs_b = 9.5
    brw = braille_n * BRAILLE_W * fs_b
    braille_top = intro_bottom + GAP_FISH
    parts += art_block(braille, 481 - brw / 2, braille_top, fs_b, BRAILLE_W, MONO)
    braille_bottom = braille_top + (len(braille) - 1.6) * fs_b

    # "Currently Working on:" left-aligned, just right of the avatar
    tx = 240
    label_y = braille_bottom + GAP_FISH + 18 * 0.7  # 0.7 em = top of the capitals
    parts.append(f'<text x="{tx}" y="{label_y:.1f}" font-family="{SERIF}" font-size="18" '
                 f'font-weight="700" fill="{FG}">{esc(WORKING_ON_LABEL)}</text>')
    for i, line in enumerate(WORKING_ON, 1):
        parts.append(f'<text x="{tx}" y="{label_y + i * 28:.1f}" font-family="{SERIF}" '
                     f'font-size="18" fill="{FG}">{esc(line)}</text>')

    H = int(y0 + max(ah, bh) + M)
    write('panels.svg', svg_open(W, H) + parts)
    return W, H


#stats
def api(path):
    req = urllib.request.Request(f'https://api.github.com{path}', headers={
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'profile-banner-builder',
    })
    token = os.environ.get('GITHUB_TOKEN')
    if token:
        req.add_header('Authorization', f'Bearer {token}')
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def fetch_stats():
    user = api(f'/users/{GITHUB_USER}')
    repos = api(f'/users/{GITHUB_USER}/repos?per_page=100&type=owner')
    totals = {}
    for repo in repos:
        if repo.get('fork'):
            continue
        for lang, n in api(f'/repos/{GITHUB_USER}/{repo["name"]}/languages').items():
            totals[lang] = totals.get(lang, 0) + n
    return {'created_at': user['created_at'], 'languages': totals}


def load_stats():
    cache = HERE / 'stats_cache.json'
    try:
        stats = fetch_stats()
        if not stats['languages'] and cache.exists():
            raise ValueError('no language data returned')
        cache.write_text(json.dumps(stats, indent=2, sort_keys=True) + '\n', encoding='utf-8')
        return stats, 'GitHub API'
    except Exception as e:  # network down, rate limit, ...
        if cache.exists():
            return json.loads(cache.read_text(encoding='utf-8')), f'cache ({e})'
        return {'created_at': dt.datetime.now(dt.timezone.utc).isoformat(),
                'languages': {'Java': 1}}, f'placeholder ({e})'


def uptime(created_at, today=None):
    start = dt.date.fromisoformat(created_at[:10])
    today = today or dt.date.today()
    months = (today.year - start.year) * 12 + today.month - start.month
    if today.day < start.day:
        months -= 1
    anchor_y, anchor_m = divmod(start.month - 1 + months, 12)
    anchor_y += start.year
    day = start.day
    while True:  # clamp e.g. Jan 31 + 1 month
        try:
            anchor = dt.date(anchor_y, anchor_m + 1, day)
            break
        except ValueError:
            day -= 1
    days = (today - anchor).days
    years, months = divmod(months, 12)
    unit = lambda n, w: f'{n} {w}' + ('' if n == 1 else 's')
    bits = ([unit(years, 'year')] if years else []) + \
           ([unit(months, 'month')] if months or years else []) + [unit(days, 'day')]
    return ', '.join(bits)


def top_languages(totals, n=5):
    items = sorted(totals.items(), key=lambda kv: -kv[1])
    total = sum(totals.values()) or 1
    top, rest = items[:n], items[n:]
    if rest:
        top.append(('Other', sum(v for _, v in rest)))
    return [(name, v / total * 100) for name, v in top]


PATTERNS = '''<defs>
<pattern id="p1" width="4" height="4" patternUnits="userSpaceOnUse"><path d="M-1,1 l2,-2 M0,4 l4,-4 M3,5 l2,-2" stroke="#fff" stroke-width="1.2"/></pattern>
<pattern id="p2" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="1.6" height="4" fill="#fff"/></pattern>
<pattern id="p3" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#fff"/></pattern>
<pattern id="p4" width="5" height="5" patternUnits="userSpaceOnUse"><path d="M0,0 L5,5 M5,0 L0,5" stroke="#fff" stroke-width="0.8"/></pattern>
</defs>'''
FILLS = ['#fff', 'url(#p1)', 'url(#p2)', 'url(#p3)', 'url(#p4)', 'none']


def build_stats():
    stats, source = load_stats()
    langs = top_languages(stats['languages'])
    # 470x264 has the GIF's aspect ratio (498x280), so side by side at 50% / 50%
    # (README.md) the two are the same height.
    W, H, M = 470, 264, 22
    fs = 15
    cw = fs * MONO_W
    cols = int((W - 2 * M) / cw)

    def mono_line(text, y, x=M):
        return (f'<text x="{x:.1f}" y="{y}" font-family="{MONO}" font-size="{fs}" fill="{FG}" '
                f'xml:space="preserve" style="white-space:pre" textLength="{len(text) * cw:.1f}" '
                f'lengthAdjust="spacingAndGlyphs">{esc(text)}</text>')

    def row(label, value, y):
        room = cols - len(label) - 2
        if len(value) > room - 3:
            value = value[:room - 4].rstrip(', ') + '…'
        return mono_line(f'{label} {"." * (room - len(value))} {value}', y)

    def wrapped(label, items, y, step=20, max_lines=3):
        """'. Languages: ... a, b, c,' then the rest wrapped under the first item."""
        head = f'{label} ... '
        width = cols - len(head)
        lines, cur = [], ''
        for i, item in enumerate(items):
            piece = item + (',' if i < len(items) - 1 else '')
            if cur and len(cur) + 1 + len(piece) > width:
                lines.append(cur)
                cur = piece
            else:
                cur = f'{cur} {piece}' if cur else piece
        lines.append(cur)
        if len(lines) > max_lines:  # keep the panel from overflowing
            lines = lines[:max_lines]
            lines[-1] = lines[-1].rstrip(',') + ' …'
        out = [mono_line(head + lines[0], y)]
        out += [mono_line(l, y + i * step, M + len(head) * cw) for i, l in enumerate(lines[1:], 1)]
        return out, len(lines)

    parts = svg_open(W, H) + [PATTERNS]
    y = M + 14
    parts.append(f'<text x="{M}" y="{y}" font-family="{MONO}" font-size="{fs + 1}" '
                 f'font-weight="700" fill="{FG}">{esc(PROMPT)}</text>')
    y += 16
    parts.append(f'<text x="{M}" y="{y}" font-family="{MONO}" font-size="{fs}" fill="{DIM}">'
                 f'{"-" * len(PROMPT)}</text>')
    y += 28
    parts.append(row('. Uptime:', uptime(stats['created_at']), y))
    y += 24
    # your own list first, then any other language found in your repos (most used first)
    found = [n for n, _ in sorted(stats['languages'].items(), key=lambda kv: -kv[1])]
    all_langs = LANGUAGES + [n for n in found if n not in LANGUAGES]
    lang_parts, n = wrapped('. Languages:', all_langs, y)
    parts += lang_parts
    y += (n - 1) * 20 + 34
    parts.append(f'<text x="{M}" y="{y}" font-family="{MONO}" font-size="13" fill="{DIM}" '
                 f'letter-spacing="2">[ TOP LANGUAGES ]</text>')

    # bar
    y += 12
    bar_w, bar_h, gap = W - 2 * M, 12, 3
    usable = bar_w - gap * (len(langs) - 1)
    x = M
    for i, (name, pct) in enumerate(langs):
        w = max(usable * pct / 100, 2)
        parts.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{bar_h}" '
                     f'fill="{FILLS[i]}" stroke="#fff" stroke-width="1"/>')
        x += w + gap

    y += bar_h + 26
    ncol = 3
    col_x, x = [], M
    for c in range(ncol):
        col_x.append(x)
        entries = [f'{n} {p:.0f}%' for n, p in langs[c::ncol]]
        x += 20 + max((len(e) for e in entries), default=0) * cw + 22
    for i, (name, pct) in enumerate(langs):
        lx = col_x[i % ncol]
        ly = y + (i // ncol) * 22
        parts.append(f'<rect x="{lx}" y="{ly - 10}" width="11" height="11" '
                     f'fill="{FILLS[i]}" stroke="#fff" stroke-width="1"/>')
        parts.append(f'<text x="{lx + 20}" y="{ly}" font-family="{MONO}" font-size="{fs}" '
                     f'fill="{FG}">{esc(name)} <tspan fill="{DIM}">{pct:.0f}%</tspan></text>')

    write('stats.svg', parts)
    return source, langs


#  buttons
def build_button(name, label):
    fs, pad, H = 16, 26, 52
    tw = len(label) * MONO_W * fs
    W = int(tw + 2 * pad)
    parts = svg_open(W, H) + [
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" fill="none" stroke="#fff" stroke-width="1.5"/>',
        f'<text x="{pad}" y="{H / 2 + fs * 0.35:.1f}" font-family="{MONO}" font-size="{fs}" '
        f'fill="{FG}" xml:space="preserve" style="white-space:pre" textLength="{tw:.1f}" '
        f'lengthAdjust="spacingAndGlyphs">{esc(label)}</text>',
    ]
    write(name, parts)
    return W, H


if __name__ == '__main__':
    print('panels.svg  %dx%d' % build_banner())
    source, langs = build_stats()
    print(f'stats.svg   470x264  (data from {source})')
    print('            ' + ', '.join(f'{n} {p:.0f}%' for n, p in langs))
    for name, label in BUTTONS.items():
        print(f'{name:<20}%dx%d' % build_button(name, label))
