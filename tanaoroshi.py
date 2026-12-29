#!/usr/bin/env python3
"""いまの自社のホームページを読み、ページの一覧（棚卸し）を作る。読むだけで、サイトには何も書かない。

  python3 tanaoroshi.py https://www.example.co.jp/ shigoto
  python3 tanaoroshi.py https://www.example.co.jp/ shigoto --kensaku ページ.csv   Search Console の CSV を足す

できるもの: shigoto/tanaoroshi.csv（一覧）・shigoto/naiyou/（各ページの文）・shigoto/hikkoshi.csv（引っ越し先を書く表）"""
import argparse, csv, re, sys, time, urllib.error, urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit, unquote, quote

OKURANAI = re.compile(r'\.(?:jpe?g|png|gif|webp|svg|ico|css|js|zip|mp4|mp3|woff2?|xml|json|txt|docx?|xlsx?|pptx?)$', re.I)
KOUKOKU = re.compile(r'^(?:utm_\w+|gclid|fbclid|yclid|replytocom)=', re.I)


class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.t = self.h1 = self.d = self.c = ''; self.links = []; self.img = 0; self.form = self.noindex = False; self.bun = []; self.st = []
    def handle_starttag(self, k, a):
        a = {x: y or '' for x, y in a}
        if k == 'a' and a.get('href'): self.links.append(a['href'])
        elif k == 'img': self.img += 1
        elif k == 'form': self.form = self.form or a.get('role') != 'search'
        elif k == 'link' and 'canonical' in a.get('rel', '').lower().split(): self.c = a.get('href', '')
        elif k == 'meta':
            n = a.get('name', '').lower()
            if n == 'description': self.d = a.get('content', '').strip()
            if n in ('robots', 'googlebot') and re.search('noindex|none', a.get('content', ''), re.I): self.noindex = True
        if k in ('title', 'h1', 'script', 'style', 'nav', 'header', 'footer', 'noscript', 'svg'): self.st.append(k)
        if k in ('p', 'li', 'h1', 'h2', 'h3', 'h4', 'tr', 'br', 'div', 'dt', 'dd'): self.bun.append('\n' + {'h1': '# ', 'h2': '## ', 'h3': '### ', 'li': '- '}.get(k, ''))
        if k in ('td', 'th'): self.bun.append(' ')
    def handle_endtag(self, k):
        if k in self.st: del self.st[len(self.st) - 1 - self.st[::-1].index(k):]
    def handle_data(self, s):
        if 'title' in self.st and 'svg' not in self.st: self.t += s; return
        if 'h1' in self.st and not {'script', 'style'} & set(self.st): self.h1 += s
        if not {'script', 'style', 'nav', 'header', 'footer', 'noscript', 'svg'} & set(self.st): self.bun.append(re.sub(r'\s+', ' ', s))
    def honbun(self): return re.sub(r'\n(?:[ #-]*\n)+', '\n', ''.join(self.bun)).strip()


class Tomaru(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a): return None


def toru(u):
    """(番号, 種類, 中身, 転送先, X-Robots-Tag)。転送は追わずに、転送先を返す"""
    q = urllib.request.Request(u, headers={'User-Agent': 'khomepage-tanaoroshi/1.0'})
    try: r = urllib.request.build_opener(Tomaru).open(q, timeout=20)
    except urllib.error.HTTPError as e: r = e
    except (OSError, ValueError) as e: return 0, '', b'', str(e), ''
    with r:
        return r.status, r.headers.get('Content-Type', ''), r.read(5_000_000), urljoin(u, r.headers.get('Location', '')) if r.headers.get('Location') else '', r.headers.get('X-Robots-Tag', '')


def moji(b, typ):
    m = re.search(r'charset=["\']?([\w-]+)', typ) or re.search(rb'charset=["\']?([\w-]+)', b[:3000])
    e = m[1] if m else 'utf-8'; e = e.decode() if isinstance(e, bytes) else e
    e = {'shift_jis': 'cp932', 'x-sjis': 'cp932', 'sjis': 'cp932'}.get(e.lower(), e)
    try: return b.decode(e, 'replace')
    except LookupError: return b.decode('utf-8', 'replace')


def host(u): return re.sub(r'^www\.', '', urlsplit(u).netloc.lower())


def totonoeru(u, moto):
    """同じページを2回数えないように URL をそろえる。よそのサイトなら空"""
    s = urlsplit(urljoin(moto, u.strip()))
    if s.scheme not in ('http', 'https') or host(urlunsplit(s)) != host(moto) or OKURANAI.search(s.path): return ''
    q = '&'.join(x for x in s.query.split('&') if x and not KOUKOKU.match(x)); b = urlsplit(moto)
    return urlunsplit((b.scheme, b.netloc, quote(unquote(s.path or '/'), safe="/%:@!$&'()*+,;=~-._"), q, ''))


def main():
    a = argparse.ArgumentParser(description='ホームページの棚卸し'); a.add_argument('url'); a.add_argument('shigoto'); a.add_argument('--kensaku', metavar='CSV'); a.add_argument('--saidai', type=int, default=500); a.add_argument('--matsu', type=float, default=.5); a = a.parse_args()
    moto = a.url if '://' in a.url else 'https://' + a.url; out = Path(a.shigoto); (out / 'naiyou').mkdir(parents=True, exist_ok=True)
    s, _, _, saki, _ = toru(moto)
    if saki and host(saki) == host(moto): moto = saki
    if not s: sys.exit(f'開けません: {moto} {saki}')
    machi = [totonoeru(moto, moto)]; mita = {}; kara = {}; kensaku = {}
    if a.kensaku:
        with open(a.kensaku, encoding='utf-8-sig', newline='') as f:
            for r in csv.reader(f):
                if len(r) > 1 and r[0].startswith('http') and totonoeru(r[0], moto):
                    k = totonoeru(r[0], moto); kensaku[k] = kensaku.get(k, 0) + int(re.sub(r'\D', '', r[1]) or 0)
        machi += kensaku
    sm, sumi = [urljoin(moto, x) for x in ('/sitemap.xml', '/sitemap_index.xml', '/wp-sitemap.xml')], set()
    while sm and len(sumi) < 50:                    # サイトマップからも集める（どこからもリンクが無いページを見つけるため）
        u = sm.pop(0)
        if u in sumi: continue
        sumi.add(u); st, _, b, _, _ = toru(u)
        for x in re.findall(r'<loc>\s*(.*?)\s*</loc>', b.decode('utf-8', 'replace')) if st == 200 else []:
            x = x.replace('&amp;', '&')
            if x.endswith('.xml') and host(x) == host(moto): sm.append(x)
            elif totonoeru(x, moto): machi.append(totonoeru(x, moto))
    while machi and len(mita) < a.saidai:
        u = machi.pop(0)
        if not u or u in mita: continue
        if mita: time.sleep(a.matsu)
        st, typ, b, saki, rb = toru(u); p = P(); html = 'html' in typ and st == 200
        if html: p.feed(moji(b, typ))
        p.noindex = p.noindex or 'noindex' in rb.lower()
        mita[u] = (st, saki, p, typ.split(';')[0])
        for x in ([saki] if saki and st in (301, 302, 303, 307, 308) else p.links):
            x = totonoeru(x, u)
            if x: kara.setdefault(x, set()).add(u); machi.append(x)
        print(f'{len(mita):4d}  {st}  {unquote(u)}', flush=True)
    with open(out / 'tanaoroshi.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f); w.writerow(['URL', '番号', '転送先', '題名', '説明', '見出し', '字数', '写真', 'フォーム', 'noindex', 'リンク元', '検索からのクリック'])
        for i, (u, (st, saki, p, typ)) in enumerate(mita.items(), 1):
            h = p.honbun(); w.writerow([u, st, saki, p.t.strip(), p.d, re.sub(r'\s+', ' ', p.h1).strip(), len(re.sub(r'[\s#-]', '', h)), p.img, 'あり' if p.form else '', 'あり' if p.noindex else '', len(kara.get(u, set()) - {u}), kensaku.get(u, '')])
            if h: (out / 'naiyou' / f'{i:03d}.md').write_text(f'URL: {u}\n題名: {p.t.strip()}\n説明: {p.d}\n\n{h}\n', encoding='utf-8')
    hk = out / 'hikkoshi.csv'; aru = set()          # すでに書いた行は変えず、新しく見つかったページだけを下に足す
    if hk.exists():
        with open(hk, encoding='utf-8-sig', newline='') as f: aru = {r[0].strip() for r in csv.reader(f) if r}
    tasu = []
    for u, v in mita.items():
        s = urlsplit(u); k = s.path + ('?' + s.query if s.query else '')
        if v[0] == 200 and k not in aru: tasu.append([k, '' if s.query else s.path, '書く' if s.query else ''])
    owari = hk.read_bytes()[-1:] if hk.exists() else b'\n'
    with open(hk, 'a', encoding='utf-8' if hk.exists() else 'utf-8-sig', newline='') as f:
        if owari not in (b'\n', b''): f.write('\r\n')
        w = csv.writer(f)
        if not aru: w.writerow(['前のURL', '新しいURL', 'メモ'])
        w.writerows(tasu)
    if aru: print(f'hikkoshi.csv は書いた行をそのまま残し、{len(tasu)}行を足しました')
    if len(mita) >= a.saidai and machi: print(f'注意: {a.saidai}ページで止めました。--saidai で増やせます')
    ko = [u for u, v in mita.items() if v[0] == 200 and not kara.get(u, set()) - {u} and u != totonoeru(moto, moto)]
    print(f'できました: {out / "tanaoroshi.csv"}（{len(mita)}ページ・開けない {sum(v[0] >= 400 or not v[0] for v in mita.values())}・転送 {sum(300 <= v[0] < 400 for v in mita.values())}・どこからもリンクが無い {len(ko)}）')


if __name__ == '__main__': main()
