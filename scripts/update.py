"""Собирает README.md и картинки профиля из данных GitHub. Нужен только Python 3.9+."""
import datetime as dt, json, math, os, re, sys, urllib.error, urllib.parse, urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
CFG = json.loads((ROOT / 'config.json').read_text('utf-8'))
USER = CFG['user']
GLYPHS = json.loads((HERE / 'glyphs.json').read_text('utf-8'))
ICONS = json.loads((HERE / 'icons.json').read_text('utf-8'))
TZ = dt.timezone(dt.timedelta(hours=5))
MONTHS = 'янв фев мар апр мая июн июл авг сен окт ноя дек'.split()
BG, LINE, CREAM, MUTE = '#2B1220', '#4A2236', '#F6E7DC', '#CDAFAE'
CAT, CATD, RED = '#D9957E', '#B56F5B', '#C8324F'
ACCENTS = ['#E8637A', '#F2A541', '#8FBF8A']
SANS = "-apple-system,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"


# ---------- данные ----------
def http(url, body=None):
    headers = {'User-Agent': USER, 'Accept': 'application/vnd.github+json'}
    token = os.environ.get('GITHUB_TOKEN')
    if token and url.startswith('https://api.github.com/'):
        headers['Authorization'] = 'Bearer ' + token
    req = urllib.request.Request(url, json.dumps(body).encode() if body else None, headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8')


def fetch():
    api = 'https://api.github.com'
    repos, page = [], 1
    while True:
        part = json.loads(http(f'{api}/users/{USER}/repos?per_page=100&page={page}'))
        repos += part
        if len(part) < 100:
            break
        page += 1
    q = urllib.parse.quote(f'author:{USER} type:pr is:public -user:{USER}')
    prs = json.loads(http(f'{api}/search/issues?per_page=20&sort=created&q={q}'))['items']
    query = ('query($u:String!){user(login:$u){contributionsCollection{contributionCalendar'
             '{totalContributions weeks{contributionDays{date contributionCount}}}}}}')
    res = json.loads(http(f'{api}/graphql', {'query': query, 'variables': {'u': USER}}))
    cal = res['data']['user']['contributionsCollection']['contributionCalendar']
    days = [d for w in cal['weeks'] for d in w['contributionDays']]
    return {'repos': repos, 'prs': prs, 'year': cal['totalContributions'],
            'week': sum(d['contributionCount'] for d in sorted(days, key=lambda d: d['date'])[-7:])}


def readme_intro(name):
    """Первый обычный абзац README: запасное описание для новых репозиториев."""
    try:
        text = http(f'https://raw.githubusercontent.com/{USER}/{name}/HEAD/README.md')
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return ''
        raise
    text = re.sub(r'```.*?```|<!--.*?-->', '', text, flags=re.S)
    for block in re.split(r'\n\s*\n', text):
        block = ' '.join(block.split())
        if block and not re.match(r'[#<>|!=\-*\d]\s?(?!\*)|\[!', block):
            block = re.sub(r'!?\[([^\]]*)\]\([^)]*\)', r'\1', block)
            return re.sub(r'[*`_]{1,3}(\S.*?)[*`_]{1,3}', r'\1', block)
    return ''


# ---------- текст ----------
def plural(n, one, few, many):
    if n % 10 == 1 and n % 100 != 11:
        return f'{n} {one}'
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return f'{n} {few}'
    return f'{n} {many}'


def day(iso):
    d = dt.datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(TZ)
    return f'{d.day} {MONTHS[d.month - 1]} {d.year}'


def wrap(text, width=36, rows=2):
    lines, cur, words = [], '', text.split()
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f'{cur} {w}'.strip()
    lines.append(cur)
    if len(lines) > rows:
        lines = lines[:rows]
        lines[-1] = lines[-1][:width - 1].rstrip(' ,.:;') + '…'
    return [l if len(l) <= width else l[:width - 1] + '…' for l in lines]


def outline(text, x, y, size, weight, limit):
    g = GLYPHS[weight]
    text = [c if c in g else '-' for c in text]
    size = min(size, limit * 1000 / sum(g[c][1] for c in text))
    out, k = [], size / 1000
    for c in text:
        out.append(f'<path transform="translate({x:.1f} {y}) scale({k:.4f})" d="{g[c][0]}"/>')
        x += g[c][1] * k
    return f'<g fill="{CREAM}">{"".join(out)}</g>'


def md(text):
    return re.sub(r'([\\\[\]*_`|~])', r'\\\1', escape(' '.join(text.split()), quote=False)).replace('@', '&#64;')


# ---------- картинки ----------
def header(d, n_repos, stars):
    fill = min(1, math.log1p(d['week']) / math.log1p(50))   # 50 вкладов за неделю = полная банка
    top = round(246 - 74 * fill)
    fruits = ''
    for i, (x, t, r, c) in enumerate([(612, .3, 15, 1), (662, .5, 12, 3), (706, .2, 14, 1),
                                      (640, .95, 11, 3), (690, .9, 13, 0), (735, .7, 11, 3)]):
        lo, hi = top + 12, 254
        r = min(r, max(6, (hi - lo) / 2 + 5))
        y = max(lo + (hi - lo) * t, lo + r * .5)
        y = min(y, 266 - r)
        color = (ACCENTS + ['#7C1433'])[c]
        fruits += (f'<g class="b" style="animation-delay:-{i * .7:.1f}s"><circle cx="{x}" cy="{y:.0f}" r="{r:.0f}" fill="{color}"/>'
                   f'<circle cx="{x - r * .3:.1f}" cy="{y - r * .35:.1f}" r="{r * .22:.1f}" fill="#fff" opacity=".45"/></g>')
    wave = f'M480 {top}' + 'q20 -9 40 0t40 0' * 5 + 'V290H480Z'
    stats = ' · '.join([plural(d['year'], 'вклад', 'вклада', 'вкладов') + ' за год',
                        plural(n_repos, 'проект', 'проекта', 'проектов'),
                        plural(stars, 'звезда', 'звезды', 'звёзд')])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 290" role="img" aria-label="{escape(USER)}: {stats}">
<style>.b{{animation:b 4s ease-in-out infinite}}.w{{animation:w 5s linear infinite}}.e{{animation:e 5s infinite;transform-origin:675px 91px}}.t{{animation:t 6s ease-in-out infinite;transform-origin:675px 130px}}
@keyframes b{{50%{{transform:translateY(-5px)}}}}@keyframes w{{to{{transform:translateX(80px)}}}}@keyframes e{{0%,94%,100%{{transform:scaleY(1)}}97%{{transform:scaleY(.08)}}}}@keyframes t{{0%,60%,100%{{transform:rotate(0)}}75%{{transform:rotate(-3deg)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<clipPath id="p"><rect width="840" height="290" rx="18"/></clipPath><clipPath id="j"><path d="M590 134Q572 146 572 168V246Q572 268 594 268H756Q778 268 778 246V168Q778 146 760 134Z"/></clipPath>
<g clip-path="url(#p)"><rect width="840" height="290" fill="{BG}"/><rect y="262" width="840" height="28" fill="#1E0B16"/>
{outline(USER, 44, 150, 50, '800', 490)}
<text x="46" y="192" font-family="{SANS}" font-size="20" fill="{MUTE}">{stats}</text>
<g clip-path="url(#j)"><rect x="572" y="130" width="206" height="140" fill="{CREAM}" opacity=".12"/></g>
<g class="t"><path d="M618 252V84L612 36Q611 28 619 32L650 52Q675 46 700 52L731 32Q739 28 738 36L732 84V252Q732 262 722 262H628Q618 262 618 252Z" fill="{CAT}"/>
<path d="M622 46L627 66L640 56ZM728 46L723 66L710 56Z" fill="{CATD}"/>
<path d="M668 49V64M675 48V68M682 49V64" stroke="{CATD}" stroke-width="4" stroke-linecap="round"/>
<g class="e"><ellipse cx="652" cy="91" rx="8" ry="10" fill="{BG}"/><ellipse cx="698" cy="91" rx="8" ry="10" fill="{BG}"/><circle cx="655" cy="87" r="2.6" fill="#fff"/><circle cx="701" cy="87" r="2.6" fill="#fff"/></g>
<path d="M670 103H680L675 109Z" fill="{RED}"/><path d="M675 109Q674 117 665 115M675 109Q676 117 685 115" fill="none" stroke="{BG}" stroke-width="2.4" stroke-linecap="round"/>
<path d="M634 104L604 99M634 110L605 113M716 104L746 99M716 110L745 113" stroke="{CREAM}" stroke-width="2" stroke-linecap="round" opacity=".75"/></g>
<g clip-path="url(#j)"><path class="w" d="{wave}" fill="{RED}" opacity=".9"/>{fruits}</g>
<path d="M590 134Q572 146 572 168V246Q572 268 594 268H756Q778 268 778 246V168Q778 146 760 134" fill="none" stroke="{CREAM}" stroke-width="4"/>
<path d="M588 170V236" stroke="#fff" stroke-width="6" stroke-linecap="round" opacity=".35"/>
<rect x="582" y="124" width="186" height="13" rx="6.5" fill="{CREAM}"/>
<rect x="622" y="114" width="28" height="32" rx="14" fill="{CAT}"/><rect x="700" y="114" width="28" height="32" rx="14" fill="{CAT}"/>
<path d="M632 134V142M640 134V142M710 134V142M718 134V142" stroke="{CATD}" stroke-width="2.4" stroke-linecap="round"/></g></svg>'''


def card(r, text, icon, color):
    rows = ''.join(f'<text x="92" y="{66 + i * 20}" fill="{MUTE}">{escape(l)}</text>' for i, l in enumerate(wrap(text)))
    meta = [r['language'] or 'Заметки']
    if r['stargazers_count']:
        meta.append(f"★ {r['stargazers_count']}")
    meta.append(day(r['pushed_at']))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="415" height="140" viewBox="0 0 415 140" font-family="{SANS}" font-size="14.5"><rect x=".5" y=".5" width="414" height="131" rx="14" fill="{BG}" stroke="{LINE}"/>
<g transform="translate(26 24)" fill="none" stroke="{color}" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round">{icon}</g>{outline(r['name'], 92, 40, 16, '600', 304)}{rows}<text x="92" y="113" fill="{color}" font-size="13" font-weight="600">{escape(' · '.join(meta))}</text></svg>'''


def main():
    fixture = os.environ.get('PROFILE_FIXTURE')
    d = json.loads(Path(fixture).read_text('utf-8')) if fixture else fetch()
    hide = {h.lower() for h in CFG['hide']}
    own = [r for r in d['repos'] if not r['fork'] and not r.get('private')
           and r['name'].lower() != USER.lower()]
    shown = sorted((r for r in own if r['name'].lower() not in hide and not r.get('archived')),
                   key=lambda r: r['pushed_at'], reverse=True)[:CFG['max_projects']]
    if not shown:
        sys.exit('GitHub не вернул ни одного проекта, оставляю старую страницу')

    files, links = {}, []
    files['header.svg'] = header(d, len(own), sum(r['stargazers_count'] for r in own))
    for i, r in enumerate(shown):
        name, extra = r['name'], CFG['projects'].get(r['name'], {})
        text = extra.get('text') or r['description'] or readme_intro(name) or 'Новый проект'
        icon = ICONS.get(extra.get('icon'), ICONS['code'])
        files[f'{name}.svg'] = card(r, text, icon, ACCENTS[i % 3])
        links.append(f'<a href="https://github.com/{USER}/{name}"><img src="assets/{name}.svg" width="415" '
                     f'alt="{escape(name)}: {escape(text)}"></a>')

    out = [f'<img src="assets/header.svg" width="100%" alt="{USER}: кот в банке компота">', '',
           f"### {CFG['title']}", '', CFG['about'], '', *links, '']
    prs = []
    for p in d['prs'][:CFG['max_pull_requests']]:
        repo = p['repository_url'].split('/repos/')[1]
        state = 'принят' if p['pull_request'].get('merged_at') else 'открыт' if p['state'] == 'open' else 'закрыт'
        prs.append(f"- [{md(p['title'])}](https://github.com/{repo}/pull/{p['number']}) в {md(repo)}: {state}")
    if prs:
        out += ['**Последние пул-реквесты в чужие проекты**', '', *prs, '']
    week = plural(d['week'], 'вклад', 'вклада', 'вкладов')
    out += [f'<sub>Чем активнее неделя, тем полнее банка. За последние 7 дней: {week}. '
            'Страница обновляется сама.</sub>', '']

    # Пишем только после того, как всё собрано: при ошибке остаётся прежняя версия.
    assets = ROOT / 'assets'
    assets.mkdir(exist_ok=True)
    for old in assets.glob('*.svg'):
        if old.name not in files:
            old.unlink()
    for n, s in files.items():
        (assets / n).write_text(s, 'utf-8')
    (ROOT / 'README.md').write_text('\n'.join(out), 'utf-8')


if __name__ == '__main__':
    main()
