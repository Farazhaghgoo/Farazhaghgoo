"""Render the control room: a year of contributions, public and private, as counts only.

Its numbers are GitHub's own contribution calendar, so the total matches the
"contributions in the last year" figure on the profile. Two public sources, no token needed:

- The contribution calendar gives the total per day, private contributions included
  (the profile shares those counts).
- The profile's day view gives the number of private contributions on a given day.

No repository names or commit messages, public or private, are requested, shown or stored.
Python standard library only.
"""
import argparse
import datetime as dt
from html import escape, unescape
from html.parser import HTMLParser
import json
import math
from pathlib import Path
import re
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

USER = 'Farazhaghgoo'
WEB = 'https://github.com'
FEED_WEEKS = 16            # rows in the scrolling week-by-week panel, newest first
RECHECK_DAYS = 7           # older days are final; their private counts are reused from the last snapshot
UA = 'profile-control-room-renderer'

BG, BAR, PANEL, LINE, MUTED, CREAM = '#0B0E14', '#161B24', '#111722', '#29313C', '#939BA8', '#F3EFE5'
PUBLIC, PRIVATE, AMBER, TEAL = '#FF642D', '#C6FF00', '#FFC857', '#7CE0C3'
MONO = 'Consolas,monospace'
MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
# The year grid uses GitHub's own greens for activity levels 1–4, public and private alike.
RAMP = ['#0E4429', '#006D32', '#26A641', '#39D353']


# ───────────────────────── data ─────────────────────────

class Calendar(HTMLParser):
    """GitHub's public contribution calendar: date, level and count for every day of the last year."""

    def __init__(self):
        super().__init__()
        self.cells, self.tips, self.tip = {}, {}, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'td' and a.get('data-date'):
            level = int(a['data-level'])
            if not 0 <= level <= 4:
                raise ValueError('Unexpected activity level')
            self.cells[a['id']] = {'date': dt.date.fromisoformat(a['data-date']).isoformat(), 'level': level}
        elif tag == 'tool-tip' and a.get('for'):
            self.tip = a['for']
            self.tips[self.tip] = ''

    def handle_data(self, data):
        if self.tip is not None:
            self.tips[self.tip] += data

    def handle_endtag(self, tag):
        if tag == 'tool-tip':
            self.tip = None

    def days(self):
        result = []
        for key, cell in self.cells.items():
            match = re.match(r'(No|[\d,]+) contributions? on ', self.tips.get(key, '').strip())
            if not match:
                raise ValueError('GitHub tooltip format changed; preserving previous image')
            count = 0 if match[1] == 'No' else int(match[1].replace(',', ''))
            if (count == 0) != (cell['level'] == 0):
                raise ValueError('Calendar level/count mismatch')
            result.append({**cell, 'count': count})
        result.sort(key=lambda d: d['date'])
        if not 350 <= len(result) <= 380:
            raise ValueError('Incomplete public calendar; preserving previous image')
        dates = [dt.date.fromisoformat(d['date']) for d in result]
        if len(set(dates)) != len(dates) or (dates[-1] - dates[0]).days != len(dates) - 1:
            raise ValueError('Non-contiguous calendar; preserving previous image')
        return result


def fetch(url, headers):
    for attempt in (1, 2, 3, 4):
        try:
            with urlopen(Request(url, headers={'User-Agent': UA, **headers}), timeout=30) as response:
                return response.read().decode('utf-8')
        except HTTPError as error:
            if attempt == 4 or error.code not in (403, 429, 500, 502, 503):
                raise
            time.sleep(25 * attempt)


def private_on(day):
    """Private contributions on one day, read from the profile's public day view."""
    page = fetch(f'{WEB}/{USER}?tab=overview&from={day}&to={day}', {'Accept': 'text/html', 'X-Requested-With': 'XMLHttpRequest'})
    text = unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', page)))
    if 'Contribution activity' not in text:
        raise ValueError('Activity view changed; preserving previous image')
    match = re.search(r'([\d,]+) contributions? in private repositor', text)
    return int(match[1].replace(',', '')) if match else 0


def read_calendar():
    """The profile's own contribution calendar: one request, and the only one when nothing changed."""
    parser = Calendar()
    parser.feed(fetch(f'{WEB}/users/{USER}/contributions', {'Accept': 'text/html'}))
    return parser.days()


def collect(today, previous, calendar):
    """Split every day's total into public and private. Days already settled in the last snapshot are reused."""
    known = {d['date']: d for d in (previous or {}).get('days', [])}
    final_before = (today - dt.timedelta(days=RECHECK_DAYS)).isoformat()
    days, lookups = [], 0
    for cell in calendar:
        day, total = cell['date'], cell['count']
        if total == 0:
            private = 0
        elif day < final_before and day in known and known[day]['total'] == total:
            private = known[day]['private']
        else:
            private = min(total, private_on(day))
            lookups += 1
            time.sleep(0.4)
        days.append({'date': day, 'level': cell['level'], 'total': total, 'private': private})
    if previous and previous.get('private', 0) >= 10 and not any(d['private'] for d in days):
        raise ValueError('Private counts vanished; preserving previous image')
    print(f'{lookups} day views read.')
    return summarize(days)


def summarize(days):
    """Everything the panels show, worked out from the daily counts alone."""
    total, private = sum(d['total'] for d in days), sum(d['private'] for d in days)
    weeks = {}                  # Monday to Sunday; `from` and `date` are the first and last active day
    for d in days:
        if d['total']:
            date = dt.date.fromisoformat(d['date'])
            week = weeks.setdefault((date - dt.timedelta(days=date.weekday())).isoformat(), {'from': d['date'], 'public': 0, 'private': 0})
            week['date'] = d['date']
            week['public'] += d['total'] - d['private']
            week['private'] += d['private']
    streak = run = 0
    for d in days:
        run = run + 1 if d['total'] else 0
        streak = max(streak, run)
    best = max(days, key=lambda d: (d['total'], d['date']))
    return {'from': days[0]['date'], 'to': days[-1]['date'], 'total': total, 'public': total - private, 'private': private,
            'active': sum(1 for d in days if d['total']), 'streak': streak, 'best': {'date': best['date'], 'total': best['total']},
            'recent': [{'days': n, 'total': sum(d['total'] for d in days[-n:])} for n in (7, 30, 90, 180)],
            'weeks': [weeks[k] for k in sorted(weeks, reverse=True)][:FEED_WEEKS], 'days': days}


# ───────────────────────── drawing ─────────────────────────

SEGMENTS = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd',
            '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg'}
CYCLE = 14          # seconds: the readouts boot, count up, hold, blink off and start again
BOOT = (4, 24)      # percent of the cycle in which the readouts count up
HOLD_END = 95       # percent of the cycle after which the readouts blink off


def stamp(day, start=None):
    d = dt.date.fromisoformat(day)
    if start and start != day:
        a = dt.date.fromisoformat(start)
        return f'{MONTHS[a.month - 1]} {a.day:02d}–{d.day:02d}' if a.month == d.month else f'{MONTHS[a.month - 1]} {a.day:02d}–{MONTHS[d.month - 1]} {d.day:02d}'
    return f'{MONTHS[d.month - 1]} {d.day:02d}'


def segment_shapes(w, h, t):
    """The seven segments of one digit in a w x h box, as point lists."""
    g, r, m = t * 0.18, t / 2, h / 2

    def hor(cy):
        x1, x2 = r + g, w - r - g
        return [(x1, cy), (x1 + r, cy - r), (x2 - r, cy - r), (x2, cy), (x2 - r, cy + r), (x1 + r, cy + r)]

    def ver(cx, y1, y2):
        return [(cx, y1), (cx + r, y1 + r), (cx + r, y2 - r), (cx, y2), (cx - r, y2 - r), (cx - r, y1 + r)]

    return {'a': hor(r), 'g': hor(m), 'd': hor(h - r), 'f': ver(r, r + g, m - g), 'b': ver(w - r, r + g, m - g),
            'e': ver(r, m + g, h - r - g), 'c': ver(w - r, m + g, h - r - g)}


def digits_width(n, h):
    return n * h * 0.56 + (n - 1) * h * 0.16


def seven_seg(uid, x, y, value, places, h, color, css):
    """A seven-segment readout. Each digit counts up from 0 to its value while the panel boots."""
    s = str(value).rjust(places)
    w, t, gap = h * 0.56, h * 0.12, h * 0.16
    shapes = segment_shapes(w, h, t)

    def path(letters, ox):
        return ''.join('M' + 'L'.join(f'{px + ox:.1f} {py:.1f}' for px, py in shapes[c]) + 'Z' for c in letters)

    ghosts, lit = '', ''
    start, end = BOOT
    for i, ch in enumerate(s):
        ox = i * (w + gap)
        ghosts += path('abcdefg', ox)
        if ch == ' ':
            continue
        final = int(ch)
        for k in range(final + 1):
            name = f'{uid}{i}x{k}'
            a = start + (end - start) * k / (final + 1)
            b = start + (end - start) * (k + 1) / (final + 1)
            if k == final:
                css.append(f'@keyframes {name}{{0%,{a:.2f}%{{opacity:0}}{a + .01:.2f}%,{HOLD_END}%{{opacity:1}}{HOLD_END + .01}%,100%{{opacity:0}}}}'
                           f'.{name}{{animation:{name} {CYCLE}s linear infinite}}')
            else:
                css.append(f'@keyframes {name}{{0%,{a:.2f}%{{opacity:0}}{a + .01:.2f}%,{b:.2f}%{{opacity:1}}{b + .01:.2f}%,100%{{opacity:0}}}}'
                           f'.{name}{{opacity:0;animation:{name} {CYCLE}s linear infinite}}')
            lit += f'<path class="{name}" d="{path(SEGMENTS[str(k)], ox)}"/>'
    return (f'<g transform="translate({x:.1f},{y:.1f}) skewX(-6)"><path d="{ghosts}" fill="{color}" fill-opacity=".07"/>'
            f'<g fill="{color}" filter="url(#glow)">{lit}</g></g>')


def render(data, snapshot):
    W, H = 1200, 900
    css = []

    def t(x, y, s, size=20, color=MUTED, weight=400, extra=''):
        return (f'<text x="{x}" y="{y}" fill="{color}" font-family="{MONO}" font-size="{size}" '
                f'font-weight="{weight}"{extra}>{escape(str(s))}</text>')

    def lock(x, y, color, scale=1.0):
        return (f'<g transform="translate({x},{y}) scale({scale})"><path d="M-4.5 -1V-4.5a4.5 4.5 0 0 1 9 0V-1" fill="none" stroke="{color}" stroke-width="2.2"/>'
                f'<rect x="-7" y="-1.5" width="14" height="11" rx="2.5" fill="{color}"/></g>')

    def panel(x, y, w, h, label, color=MUTED):
        s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{PANEL}" stroke="{LINE}" stroke-width="1.5"/>'
        for sx, sy in ((x + 12, y + 12), (x + w - 12, y + 12), (x + 12, y + h - 12), (x + w - 12, y + h - 12)):
            s += f'<circle cx="{sx}" cy="{sy}" r="3" fill="{LINE}"/>'
        return s + t(x + 28, y + 40, label, 20, color, extra=' letter-spacing="2"')

    total, public, private, days, weekly = data['total'], data['public'], data['private'], data['days'], data['weeks']
    body = ''

    # ── Header, with a light running along its lower edge.
    body += (f'<rect width="{W}" height="64" fill="{BAR}"/>'
             + t(28, 42, 'CONTRIBUTIONS / LAST 12 MONTHS', 24, CREAM, 700, ' letter-spacing="1"')
             + t(W - 140, 41, f'UPDATED {stamp(snapshot)}', 20, extra=' text-anchor="end"')
             + f'<circle class="led" cx="{W - 112}" cy="34" r="7" fill="{PRIVATE}"/>'
             + t(W - 96, 41, 'LIVE', 22, PRIVATE, 700)
             + f'<rect y="63" width="{W}" height="2" fill="{LINE}"/><rect class="beam" x="-360" y="62" width="360" height="3" fill="url(#beam)"/>')
    css.append(f'@keyframes beam{{to{{transform:translateX({W + 360}px)}}}}.beam{{animation:beam 5s linear infinite}}'
               '@keyframes led{50%{opacity:.25}}.led{animation:led 1.6s ease-in-out infinite}')

    # ── Panel 1: the year's total, and the public / private split, on seven-segment displays.
    body += panel(24, 84, 580, 260, 'TOTAL', CREAM)
    n = max(3, len(str(total)))
    big = min(160, 330 / (0.72 * n - 0.16))
    body += seven_seg('t', 70, 314 - big, total, n, big, AMBER, css)
    n = max(3, len(str(public)), len(str(private)))
    small = min(62, 140 / (0.72 * n - 0.16))
    body += (t(430, 124, 'PUBLIC', 20, PUBLIC, extra=' letter-spacing="2"') + seven_seg('p', 440, 140, public, n, small, PUBLIC, css)
             + lock(438, 237, PRIVATE) + t(456, 244, 'PRIVATE', 20, PRIVATE, extra=' letter-spacing="2"')
             + seven_seg('q', 440, 258, private, n, small, PRIVATE, css))

    # ── Panel 2: a gauge for active days, and how much of the work is recent.
    body += panel(616, 84, 560, 260, 'ACTIVE DAYS', TEAL)
    cx, cy, R = 752, 268, 100
    frac = data['active'] / len(days)
    px, py = cx - R * math.cos(math.pi * frac), cy - R * math.sin(math.pi * frac)
    body += f'<path d="M{cx - R} {cy}A{R} {R} 0 0 1 {cx + R} {cy}" fill="none" stroke="#1D2531" stroke-width="18"/>'
    body += f'<path class="arc" d="M{cx - R} {cy}A{R} {R} 0 0 1 {px:.1f} {py:.1f}" pathLength="1" stroke-dasharray="1" fill="none" stroke="{TEAL}" stroke-width="18"/>'
    for k in range(11):
        a = math.pi * k / 10
        r1, r2 = R + 16, R + (28 if k % 5 == 0 else 22)
        body += (f'<path d="M{cx - r1 * math.cos(a):.1f} {cy - r1 * math.sin(a):.1f}L{cx - r2 * math.cos(a):.1f} {cy - r2 * math.sin(a):.1f}" '
                 f'stroke="{MUTED}" stroke-width="{2.5 if k % 5 == 0 else 1.5}"/>')
    turn = 180 * frac
    body += (f'<g transform="translate({cx},{cy})"><g class="needle"><path d="M0 -4L-{R - 10} 0L0 4Z" fill="{CREAM}"/></g>'
             f'<circle r="10" fill="{CREAM}"/><circle r="4" fill="{PANEL}"/></g>')
    places = len(str(len(days)))
    body += seven_seg('a', cx - digits_width(places, 40) / 2 - 24, 286, data['active'], places, 40, TEAL, css)
    body += t(cx + 38, 322, f'/{len(days)}', 22)
    css.append(f'@keyframes needle{{0%,{BOOT[0]}%{{transform:rotate(0deg)}}{BOOT[1]}%,{HOLD_END}%{{transform:rotate({turn:.1f}deg)}}100%{{transform:rotate(0deg)}}}}'
               f'.needle{{transform:rotate({turn:.1f}deg);animation:needle {CYCLE}s cubic-bezier(.3,1.35,.5,1) infinite}}'
               f'@keyframes arc{{0%,{BOOT[0]}%{{stroke-dashoffset:1}}{BOOT[1]}%,{HOLD_END}%{{stroke-dashoffset:0}}100%{{stroke-dashoffset:1}}}}'
               f'.arc{{animation:arc {CYCLE}s ease-out infinite}}')

    # Each light is on if that period had any work.
    body += t(904, 124, 'IN THE LAST', 20, extra=' letter-spacing="2"')
    for i, (row, col) in enumerate(zip(data['recent'], (PRIVATE, TEAL, AMBER, PUBLIC))):
        y = 168 + i * 46
        if row['total']:
            body += (f'<circle class="led" style="animation-delay:{i * 0.3:.1f}s" cx="914" cy="{y - 7}" r="9" fill="{col}"/>'
                     f'<circle cx="914" cy="{y - 7}" r="14" fill="none" stroke="{col}" stroke-opacity=".35" stroke-width="2"/>')
        else:
            body += f'<circle cx="914" cy="{y - 7}" r="9" fill="#232A35" stroke="{col}" stroke-opacity=".45" stroke-width="1.5"/>'
        body += t(938, y, f'{row["days"]} DAYS', 22, col, 700) + t(1152, y, row['total'], 22, CREAM, 700, ' text-anchor="end"')

    # ── Panel 3: every day of the year, as on the profile's own calendar, coloured by who saw the work.
    body += panel(24, 360, 1152, 250, 'EVERY DAY')
    best = data['best']
    body += (t(250, 400, f'STREAK {data["streak"]}', 20, CREAM) + t(440, 400, f'BEST {stamp(best["date"])} · {best["total"]}', 20, CREAM)
             + t(938, 401, 'LESS', 18, extra=' text-anchor="end"')
             + ''.join(f'<rect x="{950 + k * 26}" y="386" width="18" height="18" rx="3" fill="{c}"/>' for k, c in enumerate(['#161D28'] + RAMP))
             + t(1084, 401, 'MORE', 18))
    first = dt.date.fromisoformat(days[0]['date'])
    offset = (first.weekday() + 1) % 7          # GitHub's calendar rows start on Sunday
    weeks = (offset + len(days) + 6) // 7
    pitch = min(20.6, 1096 / weeks)
    gx, gy = 52 + (1096 - weeks * pitch) / 2, 448
    cell = pitch - 4
    grid, labelled = '', -9
    for week in range(weeks):
        col = ''
        for row in range(7):
            i = week * 7 + row - offset
            if not 0 <= i < len(days):
                continue
            d = days[i]
            date = dt.date.fromisoformat(d['date'])
            if date.day == 1 and week - labelled >= 3 and week < weeks - 1:
                body += t(round(gx + week * pitch, 1), gy - 12, MONTHS[date.month - 1], 18)
                labelled = week
            fill = RAMP[d['level'] - 1] if d['level'] else '#161D28'
            hot = ' class="hot"' if d['level'] == 4 else ''     # the busiest days glow
            col += (f'<rect{hot} x="{gx + week * pitch:.1f}" y="{gy + row * pitch:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="3" fill="{fill}">'
                    f'<title>{d["date"]}: {d["total"]} contributions, {d["private"]} private</title></rect>')
        grid += f'<g class="wk" style="animation-delay:{week * 0.06:.2f}s">{col}</g>'
    body += grid
    i = len(days) - 1 + offset
    body += (f'<rect class="today" x="{gx + (i // 7) * pitch - 2:.1f}" y="{gy + (i % 7) * pitch - 2:.1f}" width="{cell + 4:.1f}" height="{cell + 4:.1f}" '
             f'rx="4" fill="none" stroke="{CREAM}" stroke-width="2"/>')
    body += f'<rect class="scan" x="-3" y="{gy - 6}" width="4" height="{7 * pitch + 8:.1f}" rx="2" fill="{CREAM}"/>'
    span = (gx, gx + weeks * pitch)
    css.append('@keyframes wk{0%,12%,100%{opacity:1}5%{opacity:.45}}.wk{animation:wk 8s ease-in-out infinite}'
               '@keyframes hot{50%{opacity:.6}}.hot{filter:url(#glow);animation:hot 1.8s ease-in-out infinite}'
               '@keyframes today{50%{opacity:.2}}.today{animation:today 1.4s ease-in-out infinite}'
               f'@keyframes scan{{0%{{transform:translateX({span[0]:.0f}px);opacity:0}}3%{{opacity:.8}}55%{{transform:translateX({span[1]:.0f}px);opacity:.8}}58%,100%{{transform:translateX({span[1]:.0f}px);opacity:0}}}}'
               '.scan{opacity:0;animation:scan 8s linear infinite}')

    # ── Panel 4: the newest active weeks, scrolling. Each bar is that week's public and private work, to scale.
    body += panel(24, 626, 1152, 250, 'WEEK BY WEEK')
    body += t(1148, 666, 'COUNTS ONLY', 18, extra=' text-anchor="end"')
    fx, fy, fw, fh, rh = 52, 684, 1096, 176, 46
    bar_x, bar_w = 200, 500
    scale = bar_w / max(w['public'] + w['private'] for w in weekly)
    rows_svg = ''
    for i, week in enumerate(weekly + weekly):
        rows_svg += f'<g transform="translate(0,{i * rh})">' + t(0, 30, stamp(week['date'], week['from']), 20)
        x = bar_x
        for count, col in ((week['public'], PUBLIC), (week['private'], PRIVATE)):
            if count:
                w = max(6, count * scale)
                rows_svg += f'<rect class="bar" style="animation-delay:{i * 0.2 % 2.8:.1f}s" x="{x:.1f}" y="15" width="{w:.1f}" height="17" rx="4" fill="{col}"/>'
                x += w + 4
        rows_svg += (t(885, 30, f'{week["public"]} PUBLIC', 20, PUBLIC if week['public'] else MUTED, 700, ' text-anchor="end"')
                     + lock(926, 20, PRIVATE if week['private'] else MUTED, 1.05)
                     + t(fw, 30, f'{week["private"]} PRIVATE', 20, PRIVATE if week['private'] else MUTED, 700, ' text-anchor="end"'))
        rows_svg += f'<path d="M0 45.5H{fw}" stroke="#1A222E" fill="none"/></g>'
    loop = len(weekly) * rh
    css.append(f'@keyframes feed{{to{{transform:translateY(-{loop}px)}}}}.feed{{animation:feed {max(10, loop / 22):.1f}s linear infinite}}'
               '@keyframes bar{0%,100%{opacity:.55}50%{opacity:.85}}.bar{opacity:.7;animation:bar 2.8s ease-in-out infinite}')
    body += (f'<clipPath id="fv"><rect x="{fx}" y="{fy}" width="{fw}" height="{fh}"/></clipPath>'
             f'<g clip-path="url(#fv)"><g transform="translate({fx},{fy})"><g class="feed">{rows_svg}</g></g>'
             f'<rect x="{fx}" y="{fy}" width="{fw}" height="26" fill="url(#ft)"/><rect x="{fx}" y="{fy + fh - 40}" width="{fw}" height="40" fill="url(#fb)"/></g>')

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">'
        f'<title id="t">Control room: {total} contributions in the last year, {public} public and {private} private, on {data["active"]} active days</title>'
        f'<desc id="d">Longest streak {data["streak"]} days; busiest day {best["date"]} with {best["total"]}. Counts only, no project names. '
        + escape(', '.join(f'{r["total"]} in the last {r["days"]} days' for r in data['recent'])) + '.</desc>'
        '<style>' + ''.join(css) + '@media(prefers-reduced-motion:reduce){*{animation:none!important}}</style>'
        '<defs>'
        '<filter id="glow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="3.5" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        f'<linearGradient id="beam"><stop stop-color="{PUBLIC}" stop-opacity="0"/><stop offset=".5" stop-color="{PUBLIC}"/><stop offset="1" stop-color="{PRIVATE}"/></linearGradient>'
        f'<linearGradient id="ft" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{PANEL}"/><stop offset="1" stop-color="{PANEL}" stop-opacity="0"/></linearGradient>'
        f'<linearGradient id="fb" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{PANEL}" stop-opacity="0"/><stop offset="1" stop-color="{PANEL}"/></linearGradient>'
        f'<clipPath id="card"><rect width="{W}" height="{H}" rx="16"/></clipPath>'
        '</defs>'
        f'<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="{BG}"/>{body}</g>'
        f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="15.25" fill="none" stroke="{LINE}" stroke-width="1.5"/></svg>'
    )


# ───────────────────────── entry point ─────────────────────────

KEYS = ('from', 'to', 'total', 'public', 'private', 'active', 'streak', 'best', 'recent', 'weeks', 'days')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input', type=Path, help='Render from an existing contributions.json instead of reading GitHub')
    p.add_argument('--seed', type=Path, help='An older snapshot whose private counts can be reused')
    p.add_argument('--force', action='store_true', help='Redraw even if the data has not changed (after a design change)')
    p.add_argument('--output-dir', type=Path, default=Path(__file__).resolve().parents[1] / 'assets')
    args = p.parse_args()
    target = args.output_dir / 'contributions.json'
    previous = json.loads(target.read_text(encoding='utf-8')) if target.exists() else None
    if args.seed:
        previous = json.loads(args.seed.read_text(encoding='utf-8'))
    if args.input:
        stored = json.loads(args.input.read_text(encoding='utf-8'))
        data, snapshot = summarize(stored['days']), stored['snapshot']
    else:
        today = dt.datetime.now(dt.timezone.utc).date()
        calendar = read_calendar()
        # Runs every few minutes: if the calendar has not moved since the last snapshot today, stop after one request.
        if (not args.force and previous and previous.get('snapshot') == today.isoformat()
                and [(d['date'], d['total']) for d in previous['days']] == [(c['date'], c['count']) for c in calendar]):
            print('Calendar unchanged; nothing to do.')
            return
        data, snapshot = collect(today, previous, calendar), today.isoformat()
        if not args.force and previous and all(previous.get(k) == data[k] for k in KEYS) and previous.get('snapshot') == snapshot:
            print('Control room unchanged; keeping the previous snapshot.')
            return
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / 'contributions.svg').write_text(render(data, snapshot), encoding='utf-8', newline='\n')
    payload = {'source': [f'{WEB}/users/{USER}/contributions', f'{WEB}/{USER}?tab=overview'],
               'snapshot': snapshot,
               'scope': 'GitHub contribution calendar totals, split into public and private as daily counts only, as shared on the public profile',
               **data}
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
    print(f'Rendered {data["total"]} contributions: {data["public"]} public, {data["private"]} private, {data["active"]} active days.')


if __name__ == '__main__':
    main()
