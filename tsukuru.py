#!/usr/bin/env python3
"""文と写真から、公開するホームページを作る。  python3 tsukuru.py mihon   → mihon/koukai/
  python3 tsukuru.py mihon --tameshi   試しに置く分（検索に出さない印つき）→ mihon/koukai-tameshi/
pages/ の場所が、そのまま URL になる（pages/company/index.html → /company/）。"""
import csv, html, json, re, shutil, sys
from datetime import date
from pathlib import Path
from urllib.parse import unquote


def mae(p):
    """先頭の「題名: 」「説明: 」の行と、本文に分ける"""
    s = p.read_text(encoding='utf-8-sig').replace('\r\n', '\n'); a, _, b = s.partition('\n\n'); m = {}
    for l in a.splitlines():
        k = re.match(r'(題名|説明|見出し|検索に出さない)\s*[:：]\s*(.*)', l)
        if not k: sys.exit(f'{p}: 先頭に「題名:」「説明:」を書き、1行空けて本文を始めてください')
        m[k[1]] = k[2].strip()
    if not m.get('題名'): sys.exit(f'{p}: 題名がありません')
    return m, b.strip()


def md(s):
    """お知らせの文に使う、かんたんな書き方（## 見出し・- 箇条書き・[文字](URL)・![説明](写真)）"""
    def naka(x):
        x = html.escape(x)
        def l(m): return m[0] if not re.match(r'(?:https?://|/|tel:|mailto:)', m[2]) else (f'<img src="{m[2]}" alt="{m[1]}" loading="lazy">' if m[0][0] == '!' else f'<a href="{m[2]}">{m[1]}</a>')
        return re.sub(r'!?\[([^\]]*)\]\(([^)\s]+)\)', l, x)
    out = []
    for b in re.split(r'\n\s*\n', s):
        ls = b.strip().splitlines()
        if not ls: continue
        if ls[0].startswith('## '): out.append(f'<h2>{naka(ls.pop(0)[3:])}</h2>')
        if ls and all(x.startswith('- ') for x in ls): out.append('<ul>' + ''.join(f'<li>{naka(x[2:])}</li>' for x in ls) + '</ul>')
        elif ls: out.append('<p>' + '<br>'.join(map(naka, ls)) + '</p>')
    return '\n'.join(out)


def tensou(f, ban):
    """hikkoshi.csv から .htaccess の転送を作る。前と新しいが同じ行は、転送が要らないので書かない"""
    out, mita = [], {}
    if not f.exists(): return out
    with open(f, encoding='utf-8-sig', newline='') as h:
        for n, r in enumerate(csv.reader(h), 1):
            if n == 1 or not r or not r[0].strip(): continue
            a, b = r[0].strip(), (r[1].strip() if len(r) > 1 else '')
            if a == b: continue
            if not b: sys.exit(f'{f} の {n}行目: 「{a}」の新しいURLが空です。残さないページは「なし」と書いてください')
            if not a.startswith('/') or not (b == 'なし' or re.fullmatch(r'/[^\s"\\]*', b)): sys.exit(f'{f} の {n}行目: URL は / から書いてください')
            if a in mita: sys.exit(f'{f} の {n}行目: 「{a}」が2回あります')
            mita[a] = b; p, _, q = a.partition('?')
            if re.search(r'[\s"\\]', unquote(p)): sys.exit(f'{f} の {n}行目: 使えない文字があります')
            out.append(f'RewriteCond %{{QUERY_STRING}} ^{re.escape(q)}$' if q else 'RewriteCond %{QUERY_STRING} ^$')
            saki = '- [G,L]' if b == 'なし' else f'{b.replace("%", chr(92) + "%")} [R={ban},L,NE,QSD]'
            out.append(f'RewriteRule ^{re.escape(unquote(p)[1:])}$ {saki}')
    for a, b in mita.items():
        if b in mita: sys.exit(f'{f}: {a} → {b} → {mita[b]} と、2回転送されます。最後の行き先を直接書いてください')
    return out


def main():
    tameshi = '--tameshi' in sys.argv
    if tameshi: sys.argv.remove('--tameshi')
    if len(sys.argv) != 2: sys.exit('使い方: python3 tsukuru.py フォルダ')
    R = Path(sys.argv[1]); K = json.loads((R / 'kaisha.json').read_text(encoding='utf-8-sig')); kata = (R / 'katachi.html').read_text(encoding='utf-8-sig'); base = K['url'].rstrip('/')
    if K.get('tensou', 302) not in (301, 302): sys.exit('kaisha.json の tensou は 302 か 301 です')
    out = R / ('koukai-tameshi' if tameshi else 'koukai'); new = R / 'koukai.tsukuri'
    if new.exists(): shutil.rmtree(new)
    if (R / 'sozai').exists(): shutil.copytree(R / 'sozai', new)
    else: new.mkdir()
    e = html.escape; pg = []; news = []
    for p in sorted((R / 'oshirase').glob('*.md')) if (R / 'oshirase').exists() else []:
        m = re.fullmatch(r'(\d{4}-\d\d-\d\d)-([a-z0-9-]+)\.md', p.name)
        if not m: sys.exit(f'{p}: お知らせのファイル名は「2026-12-29-nenmatsu.md」の形にしてください')
        h, b = mae(p); d = date.fromisoformat(m[1]); news.append((d, f'/news/{m[2]}/', h)); pg.append((f'news/{m[2]}/index.html', h, f'<p class="hi"><time datetime="{d}">{d.year}年{d.month}月{d.day}日</time></p>\n' + md(b), str(d)))
    news.sort(key=lambda x: x[0], reverse=True)
    li = lambda n: '<ul class="news">' + ''.join(f'<li><time datetime="{d}">{d.year}年{d.month}月{d.day}日</time><a href="{u}">{e(h["題名"])}</a></li>' for d, u, h in news[:n]) + '</ul>'
    for p in sorted((R / 'pages').rglob('*.html')): h, b = mae(p); pg.append((p.relative_to(R / 'pages').as_posix(), h, b.replace('{{お知らせ}}', li(5)).replace('{{お知らせ全部}}', li(None)), ''))
    ld = json.dumps({'@context': 'https://schema.org', '@type': K.get('shurui', 'LocalBusiness'), 'name': K['name'], 'url': base + '/', 'telephone': K['tel'], 'address': K['juusho']}, ensure_ascii=False).replace('<', '\\u003c')
    urls, dai = [], {}
    for path, h, b, hi in pg:
        u = '/' + re.sub(r'(^|/)index\.html$', r'\1', path); top = u == '/'
        if h['題名'] in dai: print(f'注意: 題名が同じです: {dai[h["題名"]]} と {u}')
        dai[h['題名']] = u
        if not h.get('説明') and not h.get('検索に出さない'): print(f'注意: 説明がありません: {u}')
        atama = f'<title>{e(h["題名"] if top else h["題名"] + "｜" + K["name"])}</title>\n<meta name="description" content="{e(h.get("説明", ""))}">\n' + ('<meta name="robots" content="noindex">' if h.get('検索に出さない') else f'<link rel="canonical" href="{e(base + u)}">') + (f'\n<script type="application/ld+json">{ld}</script>' if top else '')
        x = kata.replace('{{頭}}', atama)
        for k, v in {'見出し': h.get('見出し') or h['題名'], '会社名': K['name'], '電話': K['tel'], '住所': K['juusho'], '受付': K['uketsuke']}.items(): b = b.replace('{{%s}}' % k, e(v)); x = x.replace('{{%s}}' % k, e(v))
        x = x.replace('{{本文}}', b); nokori = re.findall(r'\{\{[^}]*\}\}|【[^】]*】', x)
        if nokori: print(f'注意: {u} に埋まっていない所があります: {"・".join(sorted(set(nokori)))}')
        f = new / path
        if f.exists(): sys.exit(f'同じ場所に2つあります: {path}')
        f.parent.mkdir(parents=True, exist_ok=True); f.write_text(x, encoding='utf-8')
        if not h.get('検索に出さない'): urls.append((u, hi))
    (new / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{e(base + u)}</loc>{f"<lastmod>{d}</lastmod>" if d else ""}</url>\n' for u, d in urls) + '</urlset>\n', encoding='utf-8')
    (new / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {base}/sitemap.xml\n')
    t = tensou(R / 'hikkoshi.csv', K.get('tensou', 302))
    (new / '.htaccess').write_text(('Header always set X-Robots-Tag "noindex"\n' if tameshi else '') + 'ErrorDocument 404 /404.html\n<Files "toiawase_config.php">\nRequire all denied\n</Files>\nRewriteEngine On\n' + '\n'.join(t) + '\n', encoding='utf-8')
    naka = {'/' + re.sub(r'(^|/)index\.html$', r'\1', f.relative_to(new).as_posix()) for f in new.rglob('*') if f.is_file()}; ng = 0
    for path, *_ in pg:
        for x in re.findall(r'(?:href|src|action)="(/[^"#?]*)', (new / path).read_text(encoding='utf-8')):
            if html.unescape(x) not in naka: ng += 1; print(f'リンク切れ: /{path} → {x}')
    if ng: sys.exit(f'リンク切れが {ng}件あるので、{out.name} は前のままです')
    if out.exists(): shutil.rmtree(out)
    new.rename(out); print(f'できました: {out}（{len(pg)}ページ・転送 {sum(x.startswith("RewriteRule") for x in t)}件・転送の番号 {K.get("tensou", 302)}）')


if __name__ == '__main__': main()
