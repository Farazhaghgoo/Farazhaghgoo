"""Rebuild the hand-designed profile artwork. Every block of the README is a dark image, so the
profile looks the same in GitHub's light and dark themes: intro, buttons, project and work
cards, the NUTS strip, toolkit, footer, marquee and section labels.

Python standard library only. Run it after editing a design below:

    python3 scripts/build_art.py

The face in the NUTS strip is scripts/source/nuts.png, a copy of icons/on-128.png in the NUTS repository.
"""
import base64
import re
import sys
import textwrap
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / 'assets'
SOURCE = HERE / 'source'      # artwork that other blocks nest: the work covers, the skill icons and the NUTS face

BG, PANEL, LINE, MUTED, CREAM = '#0B0E14', '#111722', '#29313C', '#939BA8', '#F3EFE5'
INSET, ORANGE = '#0A0F18', '#FF642D'
MONO, SANS = 'Consolas,monospace', 'Arial,Helvetica,sans-serif'
RM = '@media(prefers-reduced-motion:reduce){*{animation:none!important}}'


def text(x, y, s, fill=MUTED, size=12, family=MONO, weight=400, ls=0, extra=''):
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-family="{family}" font-size="{size}" '
            f'font-weight="{weight}" letter-spacing="{ls}"{extra}>{escape(s)}</text>')


def card(label, title, tagline, accent, css, art, desc, footer='VIEW SOURCE'):
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="580" height="260" viewBox="0 0 580 260" role="img" aria-labelledby="t d">'
        f'<title id="t">{escape(title)} — {escape(tagline)}</title><desc id="d">{escape(desc)}</desc>'
        f'<style>{css}{RM}</style>'
        f'<rect x="0" y="0" width="580" height="260" rx="16" fill="{BG}"/>'
        f'<rect x="1" y="1" width="578" height="258" rx="14" fill="{PANEL}" stroke="{LINE}"/>'
        + text(23, 33, label, MUTED, 13)
        + text(23, 103, title, CREAM, 46, SANS, 900, -1.15)
        + text(24, 138, tagline, accent, 13)
        + art
        + f'<path d="M24 215L556 215" stroke="{LINE}" stroke-width="1" fill="none"/>'
        + text(24, 242, footer, MUTED, 13)
        + text(532, 245, '↗', accent, 22, SANS, 400, -0.55)
        + '</svg>'
    )


# ───────────────────────── shared pieces for the all-dark layout ─────────────────────────

SOFT = '#C9CED6'     # body copy on dark panels


def wrap(s, chars):
    return textwrap.wrap(s, chars)


def frame(W, H, title, desc, css, body, defs=''):
    """A dark card: the outer shape every block of the profile shares."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">'
        f'<title id="t">{escape(title)}</title><desc id="d">{escape(desc)}</desc>'
        f'<style>{css}{RM}</style>'
        f'<defs><clipPath id="cc"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14"/></clipPath>{defs}</defs>'
        f'<rect width="{W}" height="{H}" rx="16" fill="{BG}"/>'
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14" fill="{PANEL}" stroke="{LINE}"/>'
        f'<g clip-path="url(#cc)">{body}</g></svg>'
    )


def embed(path, x, y, w, view):
    """Nest another of the profile's SVGs, cropped to `view` (x, y, width, height of its own canvas)."""
    s = path.read_text(encoding='utf-8')
    s = re.sub(r'<title[^>]*>.*?</title>|<desc[^>]*>.*?</desc>', '', s, flags=re.S)
    inner = s[s.index('>', s.index('<svg')) + 1:s.rindex('</svg>')]
    vx, vy, vw, vh = view
    h = w * vh / vw
    return f'<svg x="{x}" y="{y:.1f}" width="{w}" height="{h:.1f}" viewBox="{vx} {vy} {vw} {vh}">{inner}</svg>', h


def pill(label, filename, accent=ORANGE, dot=None):
    """A small dark button, the same family as the GitHub and LinkedIn buttons."""
    w = round(len(label) * 7.9) + (64 if dot else 48)
    x = 15
    body = ''
    if dot:
        body += f'<circle cx="21" cy="20" r="4" fill="{dot}"/>'
        x = 35
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="40" viewBox="0 0 {w} 40" role="img" aria-labelledby="t">'
        f'<title id="t">{escape(label)}</title>'
        f'<rect width="{w}" height="40" rx="8" fill="{BG}"/><rect x=".5" y=".5" width="{w - 1}" height="39" rx="7.5" fill="none" stroke="{LINE}"/>'
        + body + text(x, 26, label, CREAM, 13, weight=600)
        + text(w - 27, 26, '↗', accent, 17, SANS)
        + '</svg>'
    )
    (OUT / filename).write_text(svg, encoding='utf-8')


# ───────────────────────── intro, buttons, strips ─────────────────────────

def intro():
    W, H = 1200, 200
    css = ('@keyframes beam{to{transform:translateX(1560px)}}.beam{animation:beam 6s linear infinite}')
    body = (
        f'<rect class="beam" x="-360" y="1" width="360" height="3" fill="url(#ib)"/>'
        f'<text x="600" y="80" text-anchor="middle" font-family="{SANS}" font-size="32" fill="{CREAM}" letter-spacing="-0.4">'
        f'I’m <tspan font-weight="900">Faraz</tspan>, a developer and product builder in <tspan font-weight="900" fill="{ORANGE}">Turin, Italy</tspan>.</text>'
        + text(600, 128, 'Industrial interfaces by day. Independent experiments whenever an idea won’t leave me alone.', SOFT, 22, SANS, extra=' text-anchor="middle"')
        + text(600, 164, 'I care about the system underneath, the interaction on top, and the details in between.', SOFT, 22, SANS, extra=' text-anchor="middle"')
    )
    defs = f'<linearGradient id="ib"><stop stop-color="{ORANGE}" stop-opacity="0"/><stop offset=".5" stop-color="{ORANGE}"/><stop offset="1" stop-color="{ORANGE}" stop-opacity="0"/></linearGradient>'
    (OUT / 'intro.svg').write_text(frame(W, H, 'I’m Faraz, a developer and product builder in Turin, Italy.',
                                         'Industrial interfaces by day. Independent experiments whenever an idea won’t leave me alone. '
                                         'I care about the system underneath, the interaction on top, and the details in between.',
                                         css, body, defs), encoding='utf-8')


def buttons():
    for label, name in [('01 / INREBUS', 'nav-inrebus'), ('02 / PROJECTS', 'nav-projects'),
                        ('03 / CONTROL ROOM', 'nav-control'), ('04 / TOOLKIT', 'nav-toolkit')]:
        pill(label, f'{name}.svg')


def nuts():
    """The one side project on the profile: a slim strip under the UniExamer card."""
    W, H, green = 1200, 128, '#3FB56B'
    face = base64.b64encode((SOURCE / 'nuts.png').read_bytes()).decode()
    css = '@keyframes bob{from{transform:translateY(2px)}to{transform:translateY(-3px)}}.bob{animation:bob 1.8s ease-in-out infinite alternate}'
    body = (
        f'<image class="bob" x="40" y="24" width="80" height="80" href="data:image/png;base64,{face}"/>'
        + text(150, 50, '02 / SIDE PROJECT / CHROME EXTENSION', MUTED, 15)
        + text(148, 96, 'NUTS', CREAM, 40, SANS, 900, -0.8)
        + text(280, 94, 'One switch that stops sites from opening ad tabs or swapping yours.', SOFT, 21, SANS)
        + text(1156, 50, 'VIEW CODE  ↗', green, 15, weight=700, extra=' text-anchor="end"')
    )
    (OUT / 'nuts.svg').write_text(frame(W, H, 'NUTS — No Unwanted Tabs or Swaps',
                                        'A Chrome extension with one switch that stops sites from opening ad tabs or swapping yours. The link opens its source code.',
                                        css, body), encoding='utf-8')


def footer():
    W, H = 1200, 220
    css = '@keyframes nudge{0%,100%{transform:translate(0,0)}50%{transform:translate(6px,-6px)}}.nudge{animation:nudge 2.4s ease-in-out infinite}'
    body = (
        text(32, 58, 'THE NEXT THING STARTS WITH A CONVERSATION.', ORANGE, 17)
        + text(30, 122, 'Build something worth using.', CREAM, 52, SANS, 700, -1.3)
        + f'<g class="nudge"><path d="M1080 126L1140 66M1092 66H1140V114" fill="none" stroke="{ORANGE}" stroke-width="4"/></g>'
        + f'<path d="M32 160H1168" stroke="{LINE}" fill="none"/>'
        + text(32, 194, 'FARAZ HAGHGOO  /  TURIN, ITALY', MUTED, 16, ls=1)
        + text(1168, 194, 'SAY HELLO ON LINKEDIN  ↗', CREAM, 16, weight=700, extra=' text-anchor="end"')
    )
    (OUT / 'footer.svg').write_text(frame(W, H, 'Build something worth using. The next thing starts with a conversation.',
                                          'Faraz Haghgoo, Turin, Italy. The link opens LinkedIn.', css, body), encoding='utf-8')


# ───────────────────────── professional work ─────────────────────────

def work_cards():
    cards = [
        ('work-hmi', '01 / INREBUS', 'Industrial HMI / Digital Twin',
         'We built operator interfaces for complex industrial systems, with a 3D digital twin, alarm handling, role-based access and scenario training.',
         'HMI DESIGN · 3D VISUALIZATION · ALARMS · SIMULATION'),
        ('work-inrebus', '02 / INREBUS', 'inRebus / Company website',
         'We redesigned the company’s website, from the design system to responsive pages, case studies and purposeful motion.',
         'DESIGN SYSTEMS · REACT · TYPESCRIPT · GSAP MOTION'),
    ]
    W, H = 1200, 356
    for name, label, title, desc, tags in cards:
        art, ah = embed(SOURCE / f'{name}.svg', 652, 0, 516, (12, 98, 556, 196))
        art = art.replace('y="0.0"', f'y="{(H - ah) / 2:.1f}"', 1)
        css = re.search(r'<style>(.*?)</style>', (SOURCE / f'{name}.svg').read_text(encoding='utf-8'), flags=re.S)
        body = (text(44, 56, label, MUTED, 15)
                + '<rect x="190" y="36" width="150" height="28" rx="6" fill="#322219"/>' + text(205, 56, 'PRIVATE WORK', '#FF9A6A', 14)
                + text(42, 116, title, CREAM, 40, SANS, 700, -0.8))
        for i, line in enumerate(wrap(desc, 52)):
            body += text(44, 162 + i * 30, line, SOFT, 22, SANS)
        body += (text(44, 262, 'EXPERIENCE IN', MUTED, 14, ls=1) + text(44, 288, tags, ORANGE, 16, ls=1)
                 + text(44, 324, 'PROFESSIONAL  /  PRIVATE REPOSITORY  /  CONCEPTUAL COVER', MUTED, 14) + art)
        (OUT / f'{name}-card.svg').write_text(
            frame(W, H, f'{title} — private professional work at inRebus', f'{desc} Experience in: {tags.lower()}. Conceptual cover artwork; source code remains private.',
                  css[1] if css else '', body), encoding='utf-8')


# ───────────────────────── the wide project cards ─────────────────────────

def wide_card(filename, label, title, tagline, accent, desc, stack, link, css, art, extra='', alt=''):
    W, H = 1200, 352
    body = (text(44, 56, label, MUTED, 15) + text(1156, 56, link + '  ↗', accent, 15, weight=700, extra=' text-anchor="end"')
            + text(40, 128, title, CREAM, 64, SANS, 900, -1.6)
            + text(44, 166, tagline, accent, 16, ls=1) + extra)
    for i, line in enumerate(wrap(desc, 54)):
        body += text(44, 210 + i * 29, line, SOFT, 21, SANS)
    body += text(44, 332, stack, MUTED, 14) + art
    (OUT / filename).write_text(frame(W, H, f'{title} — {tagline.lower()}', alt or desc, css, body), encoding='utf-8')


def uniexamer():
    teal = '#7CE0C3'
    x0, y0, w, h = 0, 0, 224, 176
    rows, widths, T = [66, 92, 118, 144], [96, 122, 84, 108], '9s'
    css = (
        f'@keyframes timer{{to{{stroke-dashoffset:69.12}}}}.timer{{animation:timer {T} linear infinite}}'
        '@keyframes hop{0%,14%{transform:translateY(0)}20%,36%{transform:translateY(26px)}42%,100%{transform:translateY(52px)}}'
        f'.hop{{transform:translateY(52px);animation:hop {T} cubic-bezier(.6,0,.2,1) infinite}}'
        '@keyframes pick{0%,44%{opacity:0}48%,94%{opacity:1}98%,100%{opacity:0}}'
        f'.pick{{animation:pick {T} ease-out infinite}}'
        '@keyframes cyc{0%,17%{opacity:1}20%,100%{opacity:0}}.ex{opacity:0;animation:cyc 10s linear infinite}.ex0{opacity:1}'
    )
    art = (
        f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="10" fill="{INSET}" stroke="{LINE}"/>'
        + text(x0 + 14, y0 + 24, 'Q 07 / 20', MUTED, 12)
        + f'<g transform="translate({x0 + w - 22},{y0 + 19}) rotate(-90)"><circle r="11" fill="none" stroke="#1D2531" stroke-width="3"/>'
          f'<circle class="timer" r="11" fill="none" stroke="{teal}" stroke-width="3" stroke-dasharray="69.12" stroke-linecap="round"/></g>'
        + f'<rect x="{x0 + 14}" y="{y0 + 36}" width="172" height="6" rx="3" fill="#3A4350"/>'
        + f'<rect x="{x0 + 14}" y="{y0 + 48}" width="118" height="6" rx="3" fill="#3A4350"/>'
    )
    for i, (ry, bw) in enumerate(zip(rows, widths)):
        art += (f'<rect x="{x0 + 12}" y="{ry}" width="{w - 24}" height="22" rx="6" fill="#121A26" stroke="{LINE}"/>'
                f'<circle cx="{x0 + 26}" cy="{ry + 11}" r="7" fill="none" stroke="{MUTED}" stroke-width="1.2"/>'
                + text(x0 + 26, ry + 14.5, 'ABCD'[i], MUTED, 10, extra=' text-anchor="middle"')
                + f'<rect x="{x0 + 42}" y="{ry + 8.5}" width="{bw}" height="5" rx="2.5" fill="#3A4350"/>')
    art += (
        f'<g class="hop"><rect x="{x0 + 12}" y="{rows[0]}" width="{w - 24}" height="22" rx="6" fill="{teal}" fill-opacity=".1" stroke="{teal}" stroke-width="1.5"/></g>'
        f'<g class="pick"><circle cx="{x0 + 26}" cy="{rows[2] + 11}" r="7" fill="{teal}"/>'
        + text(x0 + 26, rows[2] + 14.5, 'C', BG, 10, weight=700, extra=' text-anchor="middle"')
        + f'<path d="M{x0 + w - 36} {rows[2] + 11}l4 4l8-8" fill="none" stroke="{teal}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></g>'
    )
    extra = text(470, 92, 'PRACTICE FOR', MUTED, 15, ls=1)
    for k, name in enumerate(['BOCCONI', 'SAT', 'GMAT', 'TOLC-I', 'LSAT']):
        extra += text(470, 128, name, teal, 32, SANS, 900, 0.5, f' class="ex ex{k}" style="animation-delay:{2 * k}s"')
    wide_card('uniexamer.svg', '01 / LIVE WEBSITE / WITH AMIRAK-CODE', 'UniExamer', 'EXAM PRACTICE / EVERY RULE SOURCED', teal,
              'Practice for university admission tests: Bocconi, SAT, ACT, LSAT, GMAT, GRE, PoliTo TIL and CISIA TOLC. '
              'Every rule about how an exam works is checked against the test maker’s own pages, with the source and the date.',
              'NEXT.JS · TYPESCRIPT · SUPABASE · STRIPE · CLAUDE · CLOUDFLARE WORKERS', 'UNIEXAMER.COM', css,
              f'<g transform="translate(842,78) scale(1.4)">{art}</g>', extra)


# ───────────────────────── toolkit ─────────────────────────

def toolkit():
    W, H = 1200, 404
    icons, ih = embed(SOURCE / 'skill-icons.svg', 48, 34, 1104, (0, 0, 4456, 256))
    items = [('WEB', 'React + Next.js'), ('MOBILE', 'React Native + Expo'), ('DATA', 'PostgreSQL + Supabase'),
             ('MOTION', 'GSAP + Framer Motion'), ('REALTIME', 'Node.js + WebSocket'), ('EDGE', 'Cloudflare Workers'),
             ('TESTING', 'Vitest + Playwright'), ('3D', 'Three.js')]
    body = icons
    for i, (k, v) in enumerate(items):
        col, row = divmod(i, 4)
        x, y = 60 + col * 580, 156 + row * 40
        body += text(x, y, k, ORANGE, 17, ls=2) + text(x + 150, y, v, CREAM, 23, SANS)
    body += (f'<path d="M48 318H1152" stroke="{LINE}" fill="none"/>'
             + text(60, 352, 'CURIOUS ABOUT', MUTED, 16, ls=2)
             + text(230, 353, 'AI-native products · human–computer interaction · product architecture', SOFT, 21, SANS)
             + text(60, 386, 'UNDERSTAND → BUILD → REFINE → SHIP → REPEAT', ORANGE, 17, weight=700, ls=2))
    (OUT / 'toolkit.svg').write_text(frame(
        W, H, 'Toolkit: React, Next.js, TypeScript, Tailwind CSS, Node.js, PostgreSQL, Supabase, Prisma, Redis, Cloudflare, Docker, Vite, Vitest, Git and GitHub',
        'Web: React and Next.js. Mobile: React Native and Expo. Data: PostgreSQL and Supabase. Motion: GSAP and Framer Motion. '
        'Realtime: Node.js and WebSocket. Edge: Cloudflare Workers. Testing: Vitest and Playwright. 3D: Three.js. Curious about AI-native products, '
        'human–computer interaction and product architecture. Understand, build, refine, ship, repeat.', '', body), encoding='utf-8')


# ───────────────────────── marquee and section label ─────────────────────────

def marquee():
    W, H = 1200, 44
    names = [('UNIEXAMER', '#7CE0C3'), ('INDUSTRIAL HMI', ORANGE), ('DIGITAL TWIN', '#90DFFF'),
             ('DESIGN SYSTEMS', '#FFC857'), ('WEB MOTION', '#F29BD4'), ('NUTS', '#3FB56B')]
    slot = W / len(names)
    seg = ''
    for copy in range(2):
        for i, (n, c) in enumerate(names):
            x = copy * W + i * slot
            seg += text(round(x + slot / 2, 1), 28, n, c, 15, weight=700, ls=2, extra=' text-anchor="middle"')
            seg += f'<rect x="{x - 3:.1f}" y="19" width="6" height="6" fill="{LINE}" transform="rotate(45 {x:.1f} 22)"/>'
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">'
        '<title id="t">UniExamer, industrial HMI, digital twin, design systems, web motion, NUTS</title>'
        f'<style>@keyframes roll{{to{{transform:translateX(-{W}px)}}}}.roll{{animation:roll 38s linear infinite}}{RM}</style>'
        f'<defs><clipPath id="c"><rect width="{W}" height="{H}" rx="12"/></clipPath>'
        f'<linearGradient id="f"><stop stop-color="{BG}"/><stop offset=".1" stop-color="{BG}" stop-opacity="0"/>'
        f'<stop offset=".9" stop-color="{BG}" stop-opacity="0"/><stop offset="1" stop-color="{BG}"/></linearGradient></defs>'
        f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="{BG}"/><g class="roll">{seg}</g>'
        f'<rect width="{W}" height="{H}" fill="url(#f)"/></g>'
        f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="11.5" fill="none" stroke="{LINE}"/></svg>'
    )
    (OUT / 'marquee.svg').write_text(svg, encoding='utf-8')


SECTIONS = [('01', 'BUILDING AT INREBUS', 'professional'), ('02', "WHAT I'M BUILDING", 'projects'),
            ('03', 'CONTROL ROOM', 'control'), ('04', 'MY TOOLKIT', 'toolkit')]


def sections():
    """Section labels as dark bars, the same in both GitHub themes, with a dot running along the rule."""
    for num, title, slug in SECTIONS:
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="56" viewBox="0 0 800 56" role="img" aria-labelledby="t">'
            f'<title id="t">{num} — {title}</title>'
            f'<style>@keyframes run{{0%{{transform:translateX(0);opacity:0}}8%,88%{{opacity:1}}100%{{transform:translateX(326px);opacity:0}}}}'
            f'.run{{opacity:0;animation:run 4.5s ease-in-out infinite}}{RM}</style>'
            f'<rect x=".5" y=".5" width="799" height="55" rx="12" fill="{BG}" stroke="{LINE}"/>'
            + text(22, 36, num, ORANGE, 21, weight=700)
            + text(76, 36, title, CREAM, 22, SANS, 700, -0.5)
            + f'<path d="M452 28H778" stroke="{LINE}" stroke-width="1" fill="none"/>'
            + f'<circle class="run" cx="452" cy="28" r="3" fill="{ORANGE}"/></svg>'
        )
        (OUT / f'section-{slug}.svg').write_text(svg, encoding='utf-8')


if __name__ == '__main__':
    uniexamer()
    nuts()
    work_cards()
    intro()
    buttons()
    toolkit()
    footer()
    marquee()
    sections()
    print('done')
