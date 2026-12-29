"""通しの試験。前のサイト（tests/mae）を棚卸し → 引っ越し先を書く → 作る → Apache と PHP（Docker の wordpress イメージ）で前のURLをたどる → フォームを送る"""
import csv, os, re, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R)); ng = 0
def ok(n, c, x=''):
    global ng; ng += not c; print('OK ' if c else 'NG ', n, x if not c else '', flush=True)
def run(*a): return subprocess.run([sys.executable, *map(str, a)], cwd=R, capture_output=True, text=True)
class N(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a): return None
def get(u, d=None, **h):
    try: r = urllib.request.build_opener(N).open(urllib.request.Request(u, data=urllib.parse.urlencode(d).encode() if d else None, headers=h), timeout=15)
    except urllib.error.HTTPError as e: r = e
    return r.status, r.headers.get('Location', ''), r.read().decode('utf-8', 'replace')
t = Path(tempfile.mkdtemp()); t.chmod(0o755); F = t / 'shigoto'; shutil.copytree(R / 'mihon', F, ignore=shutil.ignore_patterns('koukai*')); cid = ''
s = subprocess.Popen([sys.executable, 'tests/mae/server.py'], cwd=R, stdout=subprocess.PIPE, text=True)
try:
    mae = f'http://127.0.0.1:{int(s.stdout.readline())}/'
    (t / 'k.csv').write_text(f'上位のページ,クリック数,表示回数\n{mae}works/2019/toilet.html,"1,234",9000\n{mae}?page_id=12,56,700\n')
    r = run('tanaoroshi.py', mae, F, '--kensaku', t / 'k.csv', '--matsu', '0'); d = {urllib.parse.unquote(x['URL'][len(mae) - 1:]): x for x in csv.DictReader(open(F / 'tanaoroshi.csv', encoding='utf-8-sig'))}
    ok('9つのURLを数え、よそのサイトと広告用のURLは入れない', len(d) == 9 and not any('utm' in x or 'example' in x for x in d), list(d))
    ok('Shift_JIS のページの題名が化けない', d['/company/']['題名'] == '会社案内｜見本工務店', d['/company/'])
    ok('切れたリンク・転送・リンクの無いページが分かる', d['/kowareta/']['番号'] == '404' and d['/old/']['転送先'].endswith('/company/') and d['/campaign2018/']['リンク元'] == '0' and 'どこからもリンクが無い 2' in r.stdout, r.stdout)
    ok('検索からのクリックが付く', d['/works/2019/toilet.html']['検索からのクリック'] == '1234' and d['/?page_id=12']['検索からのクリック'] == '56')
    ok('ページの文が取れている', any('165,000円から' in p.read_text() for p in (F / 'naiyou').glob('*.md')))
    h = list(csv.reader(open(F / 'hikkoshi.csv', encoding='utf-8-sig'))); ok('引っ越しの表に、開けた7ページだけが入る', len(h) == 8, h)
    r = run('tsukuru.py', F); ok('行き先を書いていないと作らない', r.returncode != 0 and '新しいURLが空' in r.stderr, r.stderr)
    for x in h[1:]: x[1] = {'/?page_id=12': '/reform/', '/works/2019/toilet.html': '/works/toilet/', '/campaign2018/': 'なし'}.get(x[0], '/works/kitchen/' if '%' in x[0] else x[0])
    def kaku(): csv.writer(open(F / 'hikkoshi.csv', 'w', encoding='utf-8-sig', newline='')).writerows(h)
    kaku(); tx = (F / 'hikkoshi.csv').read_text(encoding='utf-8-sig').splitlines(); (F / 'hikkoshi.csv').write_text('\n'.join(tx[:-1]), encoding='utf-8-sig'); r = run('tanaoroshi.py', mae, F, '--matsu', '0'); h2 = list(csv.reader(open(F / 'hikkoshi.csv', encoding='utf-8-sig')))
    ok('もう一度読むと、書いた行は残り、無い行だけが足される', '1行を足しました' in r.stdout and h2[:-1] == h[:-1] and h2[-1][0] == h[-1][0], (r.stdout[-200:], h2))
    kaku(); r = run('tsukuru.py', F); ok('作れる（転送4件）', '転送 4件' in r.stdout, r.stdout + r.stderr)
    (F / 'koukai/toiawase_config.php').write_text("<?php return ['okurisaki'=>'info@example.co.jp','sashidashi'=>'web@example.co.jp','denwa'=>'000-000-0000'];")
    (t / 'm.ini').write_text('sendmail_path = "/okuru.sh"\n'); (t / 'okuru.sh').write_text('#!/bin/sh\necho "ARGS $*" >> /tmp/mail.txt\ncat >> /tmp/mail.txt\n'); (t / 'okuru.sh').chmod(0o755); subprocess.run(['chmod', '-R', 'a+rX', t])
    cid = subprocess.run(['docker', 'run', '-d', '--rm', '-p', '127.0.0.1::80', '-v', f'{F / "koukai"}:/var/www/html:ro', '-v', f'{t / "m.ini"}:/usr/local/etc/php/conf.d/m.ini:ro', '-v', f'{t / "okuru.sh"}:/okuru.sh:ro', '--entrypoint', 'apache2-foreground', 'wordpress:latest'], capture_output=True, text=True).stdout.strip()
    new = 'http://' + subprocess.run(['docker', 'port', cid, '80'], capture_output=True, text=True).stdout.split()[0] + '/'
    for _ in range(40):
        try: get(new); break
        except OSError: time.sleep(.3)
    r = run('kakunin.py', F, new, '--tameshi'); ok('試しの場所の検査は、noindex が無いと知らせる', r.returncode == 1 and 'noindex がありません' in r.stdout, r.stdout)
    r = run('tsukuru.py', F, '--tameshi'); hta = (F / 'koukai-tameshi/.htaccess').read_text(); ok('試しに置く分だけに noindex が付く', 'X-Robots-Tag' in hta and 'X-Robots-Tag' not in (F / 'koukai/.htaccess').read_text(), r.stdout + r.stderr)
    honban = (F / 'koukai/.htaccess').read_text(); (F / 'koukai/.htaccess').write_text(hta); subprocess.run(['docker', 'exec', cid, 'sh', '-c', 'a2enmod headers && apache2ctl graceful'], capture_output=True); time.sleep(1)
    r = run('kakunin.py', F, new); r2 = run('kakunin.py', F, new, '--tameshi'); ok('本番に noindex が残っていたら見つける', r.stdout.count('noindex が付いています') == 6 and r2.returncode == 0, r.stdout + r2.stdout); (F / 'koukai/.htaccess').write_text(honban)
    r = run('kakunin.py', F, new); ok('前のURL 7件が、全部正しい所に着く', r.returncode == 0 and '直す所があるのは 0件' in r.stdout, r.stdout + r.stderr); print(r.stdout)
    ok('番号のURLは前の文字を付けずに転送', get(new + '?page_id=12')[:2] in ((302, new + 'reform/'), (302, '/reform/')), get(new + '?page_id=12')[:2])
    ok('なくしたページは 410・無いページは 404 の案内', get(new + 'campaign2018/')[0] == 410 and get(new + 'x/')[0] == 404 and 'お探しのページ' in get(new + 'x/')[2])
    ok('設定のファイルは外から開けない', get(new + 'toiawase_config.php')[0] == 403)
    m = {'name': '山田 太郎', 'email': 'taro@example.com', 'tel': '', 'body': 'トイレの相談です\n2行目', 'website': '', 'doui': '1'}; P = new + 'toiawase.php'
    mail = lambda: subprocess.run(['docker', 'exec', cid, 'cat', '/tmp/mail.txt'], capture_output=True, text=True).stdout
    ok('フォームが送れて、お礼のページへ', get(P, m)[:2] == (303, '/contact/kanryou/') and 'Reply-To: taro@example.com' in mail() and 'ARGS -fweb@example.co.jp' in mail(), (mail(), subprocess.run(['docker','logs','--tail','5',cid],capture_output=True,text=True).stderr))
    n = len(mail()); ok('見えない欄を埋めた書き込みは送らない', get(P, {**m, 'website': 'x'})[0] == 303 and len(mail()) == n)
    ok('同意なし・メールの間違い・よそのフォームは断る', get(P, {**m, 'doui': ''})[0] == 400 and get(P, {**m, 'email': 'a@b\r\nBcc: x@example.com'})[0] == 400 and get(P, m, Origin='https://evil.example')[0] == 403 and len(mail()) == n)
    get(P, {**m, 'name': 'A\r\nBcc: x@example.com'}); ok('名前に改行を入れても宛先は増えない', not re.search(r'(?m)^Bcc:', mail()), mail())
    for _ in range(3): get(P, m)
    ok('1時間に6通目は止まる', get(P, m)[0] == 429)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(); g = b.new_page(); er = []; g.on('pageerror', lambda e: er.append(str(e))); haba = []
        for w in (390, 1280):
            g.set_viewport_size({'width': w, 'height': 900})
            for u in ('', 'company/', 'reform/', 'works/', 'works/toilet/', 'news/nenmatsu/', 'contact/', 'privacy/', 'x'):
                g.goto(new + u); haba.append((w, u, g.evaluate('document.documentElement.scrollWidth')))
                if u in ('', 'contact/'): g.screenshot(path=R / 'tests' / f'{w}-{u.strip("/") or "top"}.png')
        ok('スマホとパソコンで横にはみ出さない', all(a >= c for a, _, c in haba) and not er, (haba, er)); b.close()
    h[1][1] = '/x/'; h.append(['/x/', '/company/', '']); kaku(); mt = (F / 'koukai/index.html').stat().st_mtime; r = run('tsukuru.py', F)
    ok('2回転送される表は止め、公開用のフォルダは前のまま', r.returncode != 0 and '2回転送' in r.stderr and (F / 'koukai/index.html').stat().st_mtime == mt, r.stderr)
finally:
    s.terminate(); s.wait()
    if cid: subprocess.run(['docker', 'stop', '-t', '1', cid], capture_output=True)
    shutil.rmtree(t, ignore_errors=True)
print('NG', ng); sys.exit(ng)
