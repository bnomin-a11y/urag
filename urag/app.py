import base64, html, json, re, uuid
from pathlib import Path
from urllib.parse import quote

import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title='УРАГ', page_icon='🌳', layout='wide')
ROOT = Path(__file__).parent
tree_component = components.declare_component('urag_tree', path=str(ROOT / 'tree_component'))

# ───────────────────────── Theme ─────────────────────────
THEMES = {
    'personal': dict(ac='#2e6b4d', acd='#1d4a35', acl='#dcebdd', card='#dbe8d8', border='#86ad94',
                     art='personal.webp', sub='Гэр бүл, удмынхаа модыг өөрөө зурж үлдээгээрэй'),
    'history': dict(ac='#9a3f2e', acd='#6b2a1e', acl='#f6dfd0', card='#f7e5d3', border='#cf9a79',
                    art='history.webp', sub='Түүхэн хүмүүсийн хөрөг, угсаа холбоо · Wikidata ба Wikipedia'),
}

st.sidebar.markdown('<div class="brand">🌳 УРАГ<span>Монголын өв</span></div>', unsafe_allow_html=True)
mode = st.sidebar.radio('Хэсэг', ['🌿 Миний ураг', '🏛️ Түүхэн удам'], label_visibility='collapsed')
history = mode.endswith('Түүхэн удам')
T = THEMES['history' if history else 'personal']


def art_b64(name):
    try:
        return base64.b64encode((ROOT / 'assets' / name).read_bytes()).decode()
    except Exception:
        return ''


ART = art_b64(T['art'])

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root{--ac:@AC@;--acd:@ACD@;--acl:@ACL@;--ink:#23231b;}
.stApp{background:#f7f2e6;}
.stApp::before{content:"";position:fixed;inset:0;background:url(data:image/webp;base64,@ART@) center/cover;opacity:.18;pointer-events:none;z-index:0;}
.stApp>header{background:transparent;}
.block-container{padding-top:1.3rem;max-width:1500px;position:relative;z-index:1;}
.stApp,.stApp p,.stApp li,.stApp label,.stApp input,.stApp textarea,.stApp button,.stApp [data-baseweb]{font-family:'Manrope',system-ui,sans-serif;}
.stApp p,.stApp li,.stApp label,.stApp [data-testid="stWidgetLabel"] p,[data-testid="stSidebar"] *{color:var(--ink);}
.stApp [data-testid="stCaptionContainer"] *{color:#55533f!important;font-size:.88rem;}
.stApp h1,.stApp h2,.stApp h3{font-family:'Playfair Display',Georgia,serif!important;color:var(--acd)!important;font-weight:700!important;}
[data-testid="stSidebar"]{background:#efe6cf;border-right:1px solid #d9ceb0;}
[data-testid="stSidebar"] [role="radiogroup"] label{background:#fff;border:2px solid #d8ccae;border-radius:14px;padding:.6rem .9rem;margin-bottom:.45rem;width:100%;font-weight:700;}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){border-color:var(--ac);background:var(--acl);}

/* hero */
.hero{height:210px;border-radius:22px;margin-bottom:1.1rem;display:flex;align-items:center;padding:0 2.4rem;
 background:linear-gradient(90deg,@ACD@f5 0%,@ACD@d9 34%,@ACD@00 78%),url(data:image/webp;base64,@ART@) center 30%/cover;
 box-shadow:0 8px 22px rgba(40,30,10,.25);}
.stApp .hero h1{color:#fff!important;font-size:3rem;margin:0;padding:0;letter-spacing:.04em;}
.stApp .hero p{color:#fdf6e3!important;font-size:1.1rem;margin:.35rem 0 0 0;font-weight:600;max-width:520px;}

/* panels */
[class*="st-key-card_"]{background:#fffdf6;border:1.5px solid #ddd2b4;border-radius:20px;padding:1.1rem 1.3rem;box-shadow:0 4px 14px rgba(60,45,10,.10);}
[data-testid="stForm"]{background:#fff;border:1.5px solid #d9ceb0;border-radius:16px;padding:1rem;}
[data-testid="stExpander"]{background:#fff;border:1.5px solid #d9ceb0;border-radius:16px;}
[data-testid="stExpander"] summary,[data-testid="stExpander"] summary *{color:var(--acd)!important;font-weight:800;}

/* inputs */
.stApp input,.stApp textarea{background:#fff!important;color:var(--ink)!important;}
.stApp [data-baseweb="input"],.stApp [data-baseweb="textarea"],.stApp [data-baseweb="select"]>div{background:#fff!important;border:1.5px solid #c9bb97!important;border-radius:12px!important;}
.stApp [data-baseweb="select"] *{color:var(--ink)!important;}
ul[role="listbox"]{background:#fff!important;} ul[role="listbox"] li{color:var(--ink)!important;}
[data-testid="stFileUploaderDropzone"]{background:#fff!important;border:2px dashed var(--ac)!important;border-radius:14px;}
[data-testid="stFileUploaderDropzone"] *{color:var(--ink)!important;}

/* buttons */
.stApp .stButton>button,.stApp [data-testid="stDownloadButton"]>button,.stApp [data-testid="stFormSubmitButton"]>button,.stApp [data-testid^="stBaseLinkButton"]{
 background:#fff;color:var(--acd)!important;border:2px solid var(--ac);border-radius:12px;font-weight:800;padding:.5rem 1.1rem;
 box-shadow:0 3px 0 var(--ac);transition:transform .12s,background .12s;}
.stApp .stButton>button:hover,.stApp [data-testid="stDownloadButton"]>button:hover,.stApp [data-testid="stFormSubmitButton"]>button:hover,.stApp [data-testid^="stBaseLinkButton"]:hover{background:var(--acl);transform:translateY(-1px);}
.stApp button[kind="primary"],.stApp button[data-testid="stBaseButton-primary"],.stApp button[data-testid="stBaseButton-primaryFormSubmit"]{background:var(--ac)!important;color:#fff!important;border-color:var(--acd)!important;box-shadow:0 3px 0 var(--acd)!important;}
.stApp button[kind="primary"]:hover,.stApp button[data-testid="stBaseButton-primary"]:hover,.stApp button[data-testid="stBaseButton-primaryFormSubmit"]:hover{background:var(--acd)!important;}
.stApp button p,.stApp a p{color:inherit!important;}

/* person panel */
.avatar{width:150px;height:150px;border-radius:50%;overflow:hidden;margin:.2rem auto .7rem auto;border:5px solid #fff;box-shadow:0 0 0 3px var(--ac),0 6px 14px rgba(0,0,0,.2);background:var(--acl);display:flex;align-items:center;justify-content:center;font:700 56px 'Playfair Display',serif;color:var(--acd);}
.avatar img{width:100%;height:100%;object-fit:cover;}
.pname{font:700 1.45rem 'Playfair Display',serif;color:var(--acd);text-align:center;}
.pmeta{text-align:center;font-weight:600;font-size:.93rem;line-height:1.45;color:#5a5842;margin:.15rem 0 .6rem 0;}
iframe{border:0;}

.brand{font:700 1.7rem 'Playfair Display',serif;color:var(--acd);margin:.2rem 0 1rem 0;line-height:1.1;}
.brand span{display:block;font:600 .85rem 'Manrope',sans-serif;color:#6a6850;margin-top:.2rem;letter-spacing:.02em;}
.stApp [data-testid="stWidgetLabel"] p{font-weight:800;font-size:.9rem;color:var(--acd);margin-bottom:.1rem;}
.stApp input,.stApp textarea{font-size:1rem!important;font-weight:600!important;padding:.55rem .8rem!important;}
.stApp input::placeholder,.stApp textarea::placeholder{color:#9a9577!important;font-weight:500;}
.stApp [data-baseweb="input"]:focus-within,.stApp [data-baseweb="textarea"]:focus-within,.stApp [data-baseweb="select"]>div:focus-within{border-color:var(--ac)!important;box-shadow:0 0 0 4px var(--acl)!important;}
.stApp [data-baseweb="select"] *{font-weight:700!important;}
.rel{margin:.4rem 0;font-size:.93rem;line-height:1.7;color:var(--ink);}
.tag{display:inline-block;padding:1px 10px;border-radius:999px;color:#fff;font-weight:800;font-size:.76rem;margin-right:6px;white-space:nowrap;}
.t-blue{background:#1e66d0}.t-purple{background:#7b3fe4}.t-teal{background:#2a8a8a}
</style>
"""
for k, v in {'@AC@': T['ac'], '@ACD@': T['acd'], '@ACL@': T['acl'], '@ART@': ART}.items():
    CSS = CSS.replace(k, v)
st.markdown(CSS, unsafe_allow_html=True)

title = 'Түүхэн удам' if history else 'Миний ураг'
st.markdown(f'<div class="hero"><div><h1>УРАГ · {title}</h1><p>{T["sub"]}</p></div></div>', unsafe_allow_html=True)

# ───────────────────────── Graph + layout ─────────────────────────
CW, CH, GIN, GU = 170, 196, 28, 56
PAL = ['#c62828', '#e53935', '#d81b60', '#bf360c', '#ff5252', '#a31545']   # spouse colours by marriage order


# Extra relatives. Stored as links [a, b, 'x:<label>'] meaning «a is <label> of b».
# The number is the generation of a relative to b (-2 = two generations above), used only to place cards on the right row.
EXT = [('Өвөө / эмээ', 'grandparent', -2), ('Ач / зээ', 'grandchild', 2), ('Авга / нагац', 'aunt / uncle', -1),
       ('Жиян', 'niece / nephew', 1), ('Үеэл', 'cousin', 0)]
EXT_D = {n: d for n, _, d in EXT}
INV = {'Эцэг / эх': 'Хүүхэд', 'Хүүхэд': 'Эцэг / эх', 'Өвөө / эмээ': 'Ач / зээ', 'Ач / зээ': 'Өвөө / эмээ',
       'Авга / нагац': 'Жиян', 'Жиян': 'Авга / нагац'}


def kind(rel):
    if rel.startswith('x:'):
        return 'other'
    if rel == 'Хань':
        return 'partner'
    if rel in ('Ах / дүү', 'Ах дүү'):
        return 'sibling'
    return 'parent'          # Эцэг / эх, Хүүхэд, Эцэг, Эх  (a = parent, b = child)


def is_concubine(p):
    return 'concubine' in (p.get('bio') or '').lower()


def build_graph(people, links, root=None, meta=None, hord=None):
    """parents (a->b), siblings and ORDERED partner edges (first wife first, concubines last)."""
    meta, hord = meta or {}, hord or {}
    par, sibs, pairs, pmap, seenp, extra = [], set(), [], {}, set(), []
    for a, b, r in links:
        if a == b or a not in people or b not in people:
            continue
        k = kind(r)
        if k == 'parent':
            if (a, b) not in par:
                par.append((a, b))
        elif k == 'sibling':
            sibs.add(frozenset((a, b)))
        elif k == 'other':
            lab = r[2:].strip()
            if lab and not any(o['a'] == a and o['b'] == b for o in extra):
                extra.append(dict(t='other', a=a, b=b, label=lab, d=EXT_D.get(lab, 0)))
        else:
            fs = frozenset((a, b))
            if fs in seenp:
                continue
            seenp.add(fs); pairs.append((a, b))
            pmap.setdefault(a, []).append(b); pmap.setdefault(b, []).append(a)
    owned = {}
    for a, b in pairs:
        ca, cb = len(pmap[a]), len(pmap[b])
        owner = a if ca > cb else b if cb > ca else (b if b == root and a != root else a)
        owned.setdefault(owner, []).append(b if owner == a else a)

    def key(o, x, idx):
        m = meta.get((o, x)) or meta.get((x, o)) or {}
        nm = (people[x].get('name') or '').lower()
        borte = o == 'Q720' and nm.startswith(('бөртэ', 'börte', 'borte'))
        return (is_concubine(people[x]), not borte, m.get('ord') if m.get('ord') is not None else 999,
                m.get('start') or '9999', m.get('idx', idx), idx)
    partners = []
    for o, others in owned.items():
        order = sorted(others, key=lambda x: key(o, x, others.index(x)))
        if set(hord.get(o, [])) == set(order):
            order = list(hord[o])
        for rank, x in enumerate(order):
            sx, conc = people[x].get('sex'), is_concubine(people[x])
            word = 'хатан' if sx == 'f' else 'нөхөр' if sx == 'm' else 'хань'
            n = len(order)
            if n == 1:
                label = 'Хань'
            elif conc:
                label = 'Бага эхнэр'
            elif rank == 0:
                label = 'Анхны ' + word
            else:
                label = f'{rank + 1}-р {word}'
            partners.append(dict(t='partner', a=o, b=x, rank=rank, count=n, label=label,
                                 kind='concubine' if conc else 'wife', color=PAL[rank % len(PAL)], dashed=conc, cur='Хань'))
    return dict(par=par, sibs=sibs, partners=partners, others=extra)


def byear(p):
    if p.get('by') is not None:
        return p['by']
    m = re.match(r'\D*(\d{3,4})', p.get('birth') or '')
    return int(m.group(1)) if m else None


def layout(people, G, root):
    ids = list(people)
    side = [(e['a'], e['b']) for e in G['partners']] + [tuple(s) for s in G['sibs']]
    lvl = {i: 0 for i in ids}
    for _ in range(10):
        moved = False
        for a, b in G['par']:
            if lvl[b] < lvl[a] + 1:
                lvl[b] = lvl[a] + 1; moved = True
        for a, b in side:
            m = max(lvl[a], lvl[b])
            if lvl[a] != m or lvl[b] != m:
                lvl[a] = lvl[b] = m; moved = True
        for o in G['others']:                       # aunt / grandparent / cousin ... keep the right generation gap
            a, b, d = o['a'], o['b'], o['d']
            if d < 0 and lvl[b] < lvl[a] - d:
                lvl[b] = lvl[a] - d; moved = True
            elif d > 0 and lvl[a] < lvl[b] + d:
                lvl[a] = lvl[b] + d; moved = True
            elif d == 0 and lvl[a] != lvl[b]:
                lvl[a] = lvl[b] = max(lvl[a], lvl[b]); moved = True
        if not moved:
            break
    ranks = {v: i for i, v in enumerate(sorted(set(lvl.values())))}
    lvl = {i: ranks[v] for i, v in lvl.items()}
    top = max(lvl.values(), default=0)
    parents = {i: [] for i in ids}
    for a, b in G['par']:
        parents[b].append(a)
    nP = {i: [] for i in ids}; nS = {i: [] for i in ids}
    for e in G['partners']:
        nP[e['a']].append((e['rank'], e['b'])); nP[e['b']].append((0, e['a']))
    for a, b in [tuple(s) for s in G['sibs']]:
        nS[a].append(b); nS[b].append(a)
    maxrank = {}
    for e in G['partners']:
        maxrank[lvl[e['a']]] = max(maxrank.get(lvl[e['a']], 0), e['rank'])
    arc = {L: (0 if maxrank.get(L, 0) < 1 else 64) for L in range(top + 1)}     # room for the spouse rails above a row
    for o in G['others']:
        if o['d'] == 0:
            arc[lvl[o['a']]] = 64
    ytop, y = {}, 24 + arc[0]
    for L in range(top + 1):
        if L > 0:
            y += CH + 104 + arc[L]
        ytop[L] = y
    x, cx = {}, {}
    for L in range(top + 1):
        members = [i for i in ids if lvl[i] == L]
        seen, units = set(), []
        for m in members:
            if m in seen:
                continue
            comp, q = {m}, [m]
            while q:
                n = q.pop()
                for v in [v for _, v in nP[n]] + nS[n]:
                    if v not in comp and lvl[v] == L:
                        comp.add(v); q.append(v)
            start = max(comp, key=lambda n: (len(nP[n]), n == root))
            order, stack, loc = [], [start], set()
            while stack:
                n = stack.pop()
                if n in loc:
                    continue
                loc.add(n); order.append(n)
                nb = [v for _, v in sorted(nP[n])] + nS[n]
                stack.extend(reversed([v for v in nb if v not in loc and lvl[v] == L]))
            seen |= comp
            pcs = [cx[p] for n in order for p in parents[n] if p in cx]
            units.append((sum(pcs) / len(pcs) if pcs else None, order))
        def uby(order):
            ys = [byear(people[n]) for n in order if byear(people[n]) is not None]
            return min(ys) if ys else 99999
        units.sort(key=lambda u: (u[0] is None, round(u[0] or 0, 1), uby(u[1])))
        groups = []                                  # children of the same parents sit together, centred under them
        for d, order in units:
            if d is not None and groups and groups[-1][0] is not None and abs(groups[-1][0] - d) < 1:
                groups[-1][1].append(order)
            else:
                groups.append([d, [order]])
        cursor = 0
        for d, orders in groups:
            ws = [len(o) * CW + (len(o) - 1) * GIN for o in orders]
            tw = sum(ws) + GIN * (len(orders) - 1)
            left = cursor if d is None else max(cursor, d - tw / 2)
            for order, w in zip(orders, ws):
                for j, n in enumerate(order):
                    x[n] = left + j * (CW + GIN); cx[n] = x[n] + CW / 2
                left += w + GIN
            cursor = left - GIN + GU
    shift = 24 - min(x.values(), default=24)
    return {n: (x[n] + shift, ytop[lvl[n]]) for n in ids}


def render_tree(people, links, G, sel, overrides, editable, key, height=660, zoom=0.85):
    auto = layout(people, G, sel)
    nodes = []
    for n, p in people.items():
        px, py = overrides.get(n) or auto[n]
        nodes.append(dict(id=n, name=p.get('name') or '?', photo=p.get('photo'), birth=p.get('birth') or '',
                          bio=(p.get('bio') or '')[:120], x=px, y=py))
    edges = [dict(t='parent', a=a, b=b) for a, b in G['par']] + \
            [dict(t='sibling', a=tuple(s)[0], b=tuple(s)[1]) for s in G['sibs']] + G['partners'] + G['others']
    return tree_component(nodes=nodes, edges=edges, selected=sel, theme=dict(ac=T['ac'], acd=T['acd'], acl=T['acl'], card=T['card'], border=T['border']),
                          editable=editable, ext=[dict(rel=n, en=e) for n, e, _ in EXT], inv=INV,
                          height=height, zoom=zoom, focus=f'{sel}', key=key, default=None)


def relatives_html(k, people, G):
    rows = []
    ps = [a for a, b in G['par'] if b == k]
    kids = [b for a, b in G['par'] if a == k]
    sib = {tuple(s)[0] if tuple(s)[1] == k else tuple(s)[1] for s in G['sibs'] if k in s}
    for p in ps:
        sib |= {b for a, b in G['par'] if a == p and b != k}
    nm = lambda ids: ', '.join(html.escape(people[i]['name']) for i in ids[:10]) + (f' …+{len(ids) - 10}' if len(ids) > 10 else '')
    if ps:
        rows.append(f'<div class="rel"><span class="tag t-blue">Эцэг эх</span>{nm(ps)}</div>')
    sp = sorted([e for e in G['partners'] if k in (e['a'], e['b'])], key=lambda e: (e['a'] != k, e['rank']))
    for e in sp:
        o = e['b'] if e['a'] == k else e['a']
        lab = e['label'] if e['a'] == k else 'Хань'
        rows.append(f'<div class="rel"><span class="tag" style="background:{e["color"]}">{lab}</span>{html.escape(people[o]["name"])}</div>')
    if kids:
        rows.append(f'<div class="rel"><span class="tag t-blue">Хүүхэд</span>{nm(kids)}</div>')
    if sib:
        rows.append(f'<div class="rel"><span class="tag t-purple">Ах дүү</span>{nm(sorted(sib))}</div>')
    ext = {}
    for o in G.get('others', []):
        if o['a'] == k:
            ext.setdefault(INV.get(o['label'], o['label']), []).append(o['b'])
        elif o['b'] == k:
            ext.setdefault(o['label'], []).append(o['a'])
    for lab, ids in ext.items():
        rows.append(f'<div class="rel"><span class="tag t-teal">{html.escape(lab)}</span>{nm(ids)}</div>')
    return ''.join(rows)


def avatar(photo, name):
    inner = (f'<img src="{html.escape(photo, quote=True)}" alt="">' if photo
             else html.escape((name or '?')[:1].upper()))
    return f'<div class="avatar">{inner}</div>'


# ───────────────────────── Wikidata helpers ─────────────────────────
LANGS = ['mn', 'en', 'mul', 'ru', 'zh', 'fr', 'de', 'tr', 'fa', 'ar', 'ja']
CODE = re.compile(r'^[QPL]\d+$')
HEAD = {'User-Agent': 'UragStudentGenealogy/2.0 (educational Streamlit application)'}


@st.cache_data(ttl=86400)
def api(params):
    r = requests.get('https://www.wikidata.org/w/api.php', params={'format': 'json', **params}, headers=HEAD, timeout=25)
    r.raise_for_status()
    return r.json()


@st.cache_data(ttl=86400)
def entities(ids):
    out = {}
    for i in range(0, len(ids), 40):
        out.update(api({'action': 'wbgetentities', 'ids': '|'.join(ids[i:i + 40]),
                        'props': 'labels|claims|sitelinks|descriptions', 'languages': '|'.join(LANGS),
                        'sitefilter': 'mnwiki|enwiki'})['entities'])
    return out


@st.cache_data(ttl=86400)
def resolve(title):
    r = requests.get('https://en.wikipedia.org/w/api.php',
                     params={'action': 'query', 'prop': 'pageprops', 'titles': title, 'redirects': 1, 'format': 'json'},
                     headers=HEAD, timeout=20)
    r.raise_for_status()
    return next(iter(r.json()['query']['pages'].values())).get('pageprops', {}).get('wikibase_item')


def vals(e, p):
    return [s['mainsnak']['datavalue']['value'] for s in e.get('claims', {}).get(p, [])
            if s.get('rank') != 'deprecated' and 'datavalue' in s['mainsnak']]


def label(e):
    """Real name only. Returns None when Wikidata has no name (never the raw Q-code)."""
    for l in LANGS:
        v = (e.get('labels', {}).get(l) or {}).get('value', '').strip()
        if v and not CODE.match(v):
            return v
    return None


def year_of(e, prop):
    for v in vals(e, prop):
        m = re.match(r'([+-])(\d+)', v.get('time', '') if isinstance(v, dict) else '')
        if m and int(m.group(2)):
            return int(m.group(2)) * (-1 if m.group(1) == '-' else 1)
    return None


def life(e):
    b, d = year_of(e, 'P569'), year_of(e, 'P570')
    return (f'{b or "?"} – {d or "?"}' if (b or d) else ''), b


def portrait(e):
    v = vals(e, 'P18')
    return 'https://commons.wikimedia.org/wiki/Special:FilePath/' + quote(v[0]) + '?width=160' if v else None


def desc(e):
    d = e.get('descriptions', {})
    return (d.get('mn') or d.get('en') or {}).get('value', '')


def sex_of(e):
    v = vals(e, 'P21')
    if v and isinstance(v[0], dict):
        return {'Q6581072': 'f', 'Q6581097': 'm'}.get(v[0].get('id'))
    return None


def spouse_meta(e):
    out = {}
    for idx, st_ in enumerate(e.get('claims', {}).get('P26', [])):
        if st_.get('rank') == 'deprecated' or 'datavalue' not in st_['mainsnak']:
            continue
        v = st_['mainsnak']['datavalue']['value']
        if not isinstance(v, dict) or 'id' not in v:
            continue
        q = st_.get('qualifiers', {})

        def first(p):
            a = q.get(p)
            return a[0]['datavalue']['value'] if a and 'datavalue' in a[0] else None
        o, t = first('P1545'), first('P580')
        out[v['id']] = {'idx': idx, 'ord': int(o) if str(o).isdigit() else None,
                        'start': t.get('time') if isinstance(t, dict) else None}
    return out


def fetch_family(q, depth):
    seen, links, frontier, meta = {}, set(), {q}, {}
    for level in range(depth + 1):
        batch = entities(sorted(frontier)[:100])
        seen.update(batch)
        nxt = set()
        if level == depth:
            break
        for k, e in batch.items():
            for j, m in spouse_meta(e).items():
                meta[(k, j)] = m
            for prop, t in [('P22', 'Эцэг / эх'), ('P25', 'Эцэг / эх'), ('P26', 'Хань'), ('P40', 'Хүүхэд'), ('P3373', 'Ах / дүү')]:
                for v in vals(e, prop):
                    if not isinstance(v, dict) or 'id' not in v:
                        continue
                    j = v['id']; nxt.add(j)
                    links.add((j, k, t) if prop in ('P22', 'P25') else (k, j, t))
        frontier = nxt - set(seen)
        if not frontier:
            break
    return seen, [list(l) for l in links], meta


PRESETS = {'Чингис хаан': 'Genghis Khan', 'Бөртэ үжин': 'Börte', 'Өэлүн эх': 'Hoelun', 'Есүхэй баатар': 'Yesugei',
           'Зүчи': 'Jochi', 'Цагадай': 'Chagatai Khan', 'Өгэдэй хаан': 'Ögedei Khan', 'Тулуй': 'Tolui',
           'Сорхугтани хатан': 'Sorghaghtani Beki', 'Мөнх хаан': 'Möngke Khan', 'Хубилай хаан': 'Kublai Khan',
           'Хүлэгү хаан': 'Hulagu Khan', 'Бат хаан': 'Batu Khan', 'Д. Сүхбаатар': 'Damdin Sükhbaatar',
           'Даян хаан': 'Dayan Khan', 'Мандухай сэцэн хатан': 'Mandukhai'}


# ───────────────────────── Түүхэн удам ─────────────────────────
if history:
    st.session_state.setdefault('hpos', {})
    st.session_state.setdefault('hord', {})
    with st.container(key='card_search'):
        c1, c2, c3 = st.columns([1.2, 1.6, .7])
        choice = c1.selectbox('Түүхэн хүн сонгох', list(PRESETS))
        term = c2.text_input('Эсвэл нэрээр хайх (Монгол / English)', placeholder='Жишээ: Хубилай, Temüjin…')
        c3.markdown('<div style="height:1.9rem"></div>', unsafe_allow_html=True)
        do_search = c3.button('🔍 Хайх', use_container_width=True)
        if do_search and term.strip():
            try:
                res = api({'action': 'wbsearchentities', 'search': term.strip(), 'language': 'mn', 'uselang': 'mn', 'limit': 10})['search']
                if not res:
                    res = api({'action': 'wbsearchentities', 'search': term.strip(), 'language': 'en', 'limit': 10})['search']
                st.session_state.results = res
            except Exception as e:
                st.error('Хайлт амжилтгүй: ' + str(e))
        results = st.session_state.get('results', [])
        d1, d2, d3 = st.columns([2, 1.2, 1])
        pick = d1.selectbox('Хайлтын үр дүн', [-1] + list(range(len(results))),
                            format_func=lambda i: '— (дээрх жагсаалтаас сонгосон хүнийг ашиглах)' if i < 0
                            else f"{results[i]['label']} · {results[i].get('description', '')}")
        depth = d2.slider('Үеийн гүн', 1, 3, 1)
        d3.markdown('<div style="height:1.9rem"></div>', unsafe_allow_html=True)
        go = d3.button('🌳 Удмыг харах', type='primary', use_container_width=True)

    if go:
        try:
            q = results[pick]['id'] if pick >= 0 else ('Q720' if choice == 'Чингис хаан' else resolve(PRESETS[choice]))
            if not q:
                raise ValueError('Эх сурвалж олдсонгүй')
            with st.spinner('Бодит мэдээлэл татаж байна…'):
                seen, links, meta = fetch_family(q, depth)
            st.session_state.hist = (q, seen, links, meta)
            st.session_state.hpos = {}
            st.session_state.hsel = q
        except Exception as e:
            st.error('Мэдээлэл татаж чадсангүй: ' + str(e))

    if 'hist' not in st.session_state:
        st.info('Дээрээс түүхэн хүн сонгоод **Удмыг харах** товчийг дарна уу. Эхлэхдээ «Үеийн гүн = 1» нь хамгийн ойлгомжтой.')
    else:
        q, seen, links, meta = st.session_state.hist
        everyone = {}
        for k_, e_ in seen.items():
            nm_ = label(e_)
            if not nm_:
                continue                       # nameless Wikidata entries are hidden, never shown as a Q-code
            lf, by_ = life(e_)
            everyone[k_] = {'name': nm_, 'photo': portrait(e_), 'bio': desc(e_), 'sex': sex_of(e_), 'birth': lf, 'by': by_}
        if q not in everyone:
            st.error('Энэ хүний нэр Wikidata-д байхгүй байна.')
            st.stop()
        people = everyone
        if 'pending_hsel' in st.session_state:
            st.session_state.hsel = st.session_state.pop('pending_hsel')
        if st.session_state.get('hsel') not in people:
            st.session_state.hsel = q
        left, right = st.columns([1, 2.7])
        with left, st.container(key='card_person'):
            k = st.selectbox('Хүн сонгох', list(people), format_func=lambda i: people[i]['name'], key='hsel')
            focus = st.toggle('Зөвхөн ойр ургийг харуулах', key='hfocus',
                              help='Сонгосон хүн, түүний эцэг эх, хань, хүүхэд, ах дүүг л үзүүлж модыг цэвэрхэн болгоно.')
            e = seen[k]
            if focus:
                par_ = {a for a, b, r in links if b == k and kind(r) == 'parent'}
                sp_ = {(b if a == k else a) for a, b, r in links if k in (a, b) and kind(r) == 'partner'}
                keep = {k} | {(b if a == k else a) for a, b, r in links if k in (a, b)}
                keep |= {b for a, b, r in links if a in par_ | sp_ and kind(r) == 'parent'}
                people = {i: p for i, p in people.items() if i in keep}
            G = build_graph(people, links, k, meta, st.session_state.hord)
            st.markdown(avatar(people[k]['photo'], people[k]['name']) + f'<div class="pname">{html.escape(people[k]["name"])}</div>'
                        f'<div class="pmeta">{html.escape(people[k].get("birth") or "")}</div>', unsafe_allow_html=True)
            if people[k]['bio']:
                st.markdown(f'<div class="pmeta">{html.escape(people[k]["bio"])}</div>', unsafe_allow_html=True)
            st.markdown(relatives_html(k, people, G), unsafe_allow_html=True)
            owned = [x for x in G['partners'] if x['a'] == k]
            if len(owned) > 1:
                with st.expander('↕ Хатдын дарааллыг засах'):
                    st.caption('Дараалал Wikidata-гийн огноо/дугаараас гарна. Буруу бол ▲▼ товчоор засна.')
                    order = [x['b'] for x in owned]
                    for i, x in enumerate(owned):
                        a1, a2, a3 = st.columns([5, 1, 1])
                        a1.write(f"{i + 1}. {people[x['b']]['name']} — {x['label']}")
                        if a2.button('▲', key=f'up_{k}_{i}') and i > 0:
                            order[i - 1], order[i] = order[i], order[i - 1]
                            st.session_state.hord[k] = order; st.rerun()
                        if a3.button('▼', key=f'dn_{k}_{i}') and i < len(order) - 1:
                            order[i + 1], order[i] = order[i], order[i + 1]
                            st.session_state.hord[k] = order; st.rerun()
            st.link_button('Wikidata эх сурвалж', 'https://www.wikidata.org/wiki/' + k, use_container_width=True)
            for site, lang in [('mnwiki', 'mn'), ('enwiki', 'en')]:
                if site in e.get('sitelinks', {}):
                    st.link_button('Wikipedia · ' + lang, 'https://' + lang + '.wikipedia.org/wiki/' + quote(e['sitelinks'][site]['title'].replace(' ', '_')), use_container_width=True)
            if portrait(e):
                st.link_button('Хөргийн эх сурвалж / лиценз', 'https://commons.wikimedia.org/wiki/File:' + quote(vals(e, 'P18')[0]), use_container_width=True)
        with right, st.container(key='card_tree'):
            st.subheader('Ургийн мод')
            ev = render_tree(people, links, G, k, st.session_state.hpos, False, 'htree', height=700, zoom=0.75)
            st.caption('Хатдыг гэрлэсэн дарааллаар нь нэг улаан шугамаас салаалуулж, дугаар болон шошготой тэмдэглэв. Бага эхнэр тасархай шугамтай. Хүүхдүүд нь төрсөн оноор эцэг эхийнхээ доор эгнэнэ.')
        if ev and ev.get('nonce') != st.session_state.get('hnonce'):
            st.session_state.hnonce = ev['nonce']
            if ev['type'] == 'select' and ev['id'] in people:
                st.session_state.pending_hsel = ev['id']
            elif ev['type'] == 'move':
                st.session_state.hpos[ev['id']] = [ev['x'], ev['y']]
            elif ev['type'] == 'reset':
                st.session_state.hpos = {}
            st.rerun()
        st.caption('Холбоосууд нь Wikidata-д бүртгэгдсэн мэдэгдэл; бүрэн эсвэл бие даан баталгаажсан угийн бичиг биш. Хатдын дараалал нь Wikidata-д огноо/дугаар байвал түүгээр, үгүй бол ойролцоо тооцоолол. Нэг үе тутам 100 хүртэл бүртгэл.')
        st.link_button('Чингис хаан — Уг гарал', 'https://mn.wikipedia.org/wiki/Чингис_хаан#Уг_гарал')

# ───────────────────────── Миний ураг ─────────────────────────
else:
    st.session_state.setdefault('people', {})
    st.session_state.setdefault('links', [])
    people, links = st.session_state.people, st.session_state.links

    def rels_of(k):
        G0 = build_graph(people, links, k)
        return ([a for a, b in G0['par'] if b == k],
                [e['b'] if e['a'] == k else e['a'] for e in G0['partners'] if k in (e['a'], e['b'])])

    def connect(k, anchor, rel):
        """k is <rel> of anchor"""
        ps, pt = rels_of(anchor)
        if rel == 'Эцэг / эх':
            links.append([k, anchor, rel])
            if len(ps) == 1:
                links.append([k, ps[0], 'Хань'])
        elif rel == 'Хүүхэд':
            links.append([anchor, k, rel])
            if len(pt) == 1:
                links.append([pt[0], k, rel])
        elif rel == 'Хань':
            links.append([anchor, k, rel])
        elif rel.startswith('x:'):              # aunt / uncle / cousin / grandparent / custom: k is <label> of anchor
            links.append([k, anchor, rel])
        else:
            links.append([anchor, k, rel])
            for p_ in ps:
                links.append([p_, k, 'Эцэг / эх'])

    if 'pending_sel' in st.session_state:
        st.session_state.sel = st.session_state.pop('pending_sel')
    if st.session_state.get('sel') not in people:
        st.session_state.sel = next(iter(people), '')

    left, right = st.columns([1, 2.7])
    with left:
        with st.container(key='card_person'):
            if people:
                anchor = st.selectbox('Хүн сонгох', list(people), format_func=lambda i: people[i]['name'], key='sel')
                p = people[anchor]
                st.markdown(avatar(p.get('photo'), p['name']) + f'<div class="pname">{html.escape(p["name"])}</div>'
                            f'<div class="pmeta">{html.escape(p.get("birth") or "")}</div>', unsafe_allow_html=True)
                if p.get('bio'):
                    st.markdown(f'<div class="pmeta">{html.escape(p["bio"])}</div>', unsafe_allow_html=True)
                st.markdown(relatives_html(anchor, people, build_graph(people, links, anchor)), unsafe_allow_html=True)
            else:
                anchor = ''
                st.markdown('### Эхлэцгээе 🌱')
                st.write('Эхлээд **өөрийнхөө** нэрийг оруулаарай. Дараа нь эцэг эх, хань, хүүхэд, ах дүүгээ нэмнэ.')

        with st.container(key='card_add'):
            st.subheader('Хүн нэмэх')
            if anchor:
                st.caption(f'Шинэ хүн «{people[anchor]["name"]}»-тай холбогдоно.')
            with st.form('add', clear_on_submit=True):
                name = st.text_input('Нэр', placeholder='Жишээ: Болд')
                birth = st.text_input('Төрсөн он / огноо', placeholder='Жишээ: 1965')
                bio = st.text_area('Товч намтар', height=90)
                photo = st.file_uploader('Зураг', type=['png', 'jpg', 'jpeg', 'webp'])
                rel_opts = ['Хамааралгүй', 'Эцэг / эх', 'Хүүхэд', 'Хань', 'Ах / дүү'] + [n for n, _, _ in EXT]
                rel = st.selectbox('Сонгосон хүнд хэн болох вэ?', rel_opts, index=1 if anchor else 0)
                submit = st.form_submit_button('➕ Хүн нэмэх', type='primary', use_container_width=True)
            if submit:
                if not name.strip():
                    st.error('Нэрээ оруулна уу.')
                elif rel != 'Хамааралгүй' and not anchor:
                    st.error('Эхлээд мод дотроос хүн сонгоно уу.')
                else:
                    k = uuid.uuid4().hex
                    people[k] = {'name': name.strip(), 'birth': birth, 'bio': bio,
                                 'photo': ('data:' + photo.type + ';base64,' + base64.b64encode(photo.getvalue()).decode()) if photo else None}
                    if anchor and rel != 'Хамааралгүй':
                        connect(k, anchor, 'x:' + rel if rel in EXT_D else rel)
                    st.session_state.pending_sel = k
                    st.rerun()
            if anchor and st.button('🗑️ Сонгосон хүнийг устгах', use_container_width=True):
                del people[anchor]
                st.session_state.links = [x for x in links if anchor not in x[:2]]
                st.rerun()

        with st.expander('💾 Хадгалах / нээх'):
            st.download_button('Ургийн мод хадгалах', json.dumps({'people': people, 'links': links}, ensure_ascii=False),
                               'urag.json', 'application/json', use_container_width=True)
            upload = st.file_uploader('Хадгалсан мод нээх', type=['json'])
            if upload and st.button('Нээх', use_container_width=True):
                try:
                    d = json.load(upload)
                    assert isinstance(d['people'], dict) and isinstance(d['links'], list)
                    st.session_state.people, st.session_state.links = d['people'], d['links']
                    st.session_state.pending_sel = next(iter(d['people']), '')
                    st.rerun()
                except Exception:
                    st.error('Файл буруу байна')

    with right, st.container(key='card_tree'):
        st.subheader('Ургийн мод')
        if people:
            G = build_graph(people, links, anchor)
            over = {k_: v['pos'] for k_, v in people.items() if v.get('pos')}
            ev = render_tree(people, links, G, anchor, over, True, 'ptree')
            st.caption('Картыг чирж хүссэн газраа тавь. Шугам эсвэл түүн дээрх тэмдэг дээр дарж холбоог засна (эцэг эх, хүүхэд, хань, ах дүү, авга/нагац, үеэл, өвөө/эмээ г.м). Хэн нэгний карт дээр тавивал ч холбоо тогтооно.')
            if ev and ev.get('nonce') != st.session_state.get('pnonce'):
                st.session_state.pnonce = ev['nonce']
                t = ev.get('type')
                if t == 'select' and ev['id'] in people:
                    st.session_state.pending_sel = ev['id']
                elif t == 'move' and ev['id'] in people:
                    people[ev['id']]['pos'] = [ev['x'], ev['y']]
                elif t == 'reset':
                    for v in people.values():
                        v.pop('pos', None)
                elif t == 'relate' and ev['a'] in people and ev['b'] in people:
                    a_, b_ = ev['a'], ev['b']
                    st.session_state.links[:] = [l for l in links if {l[0], l[1]} != {a_, b_}]
                    rel_ = str(ev['rel'])[:32]
                    if rel_ != 'remove' and (rel_.startswith('x:') and rel_[2:].strip() or rel_ in ('Эцэг / эх', 'Хүүхэд', 'Хань', 'Ах / дүү')):
                        connect(a_, b_, rel_)
                    people[a_].pop('pos', None)
                    st.session_state.pending_sel = a_
                st.rerun()
        else:
            st.info('Мод хоосон байна. Зүүн талд өөрийн нэрийг оруулаад **Хүн нэмэх** товчийг дарна уу.')
    st.caption('Мэдээлэл энэ сессэд хадгалагдана. JSON нөөцөө хувийн орчинд хадгална уу. Бусдын зураг, мэдээллийг зөвшөөрөлтэй ашиглана уу.')
