"""引っ越し前のホームページの見本（架空）。番号のURL・古い .html・Shift_JIS のページ・リンクの無いページ・切れたリンクが混ざる"""
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
W = '<!doctype html><html><head><meta charset="%s"><title>%s</title><meta name="description" content="%s"></head><body><header><a href="/">見本工務店</a> <a href="/company/">会社案内</a> <a href="/?page_id=12">料金</a> <a href="/works/2019/toilet.html">施工例</a> <a href="/contact/">問い合わせ</a></header><h1>%s</h1>%s</body></html>'
D = {'/': ('見本市のリフォーム・修理なら見本工務店', 'トップ', '<p>家の修理を承ります。</p><a href="/kowareta/">古いリンク</a><a href="/old/">前の案内</a><a href="https://example.com/">よそ</a><a href="/?utm_source=x">広告</a>'),
     '/company/': ('会社案内｜見本工務店', '会社案内', '<table><tr><th>電話</th><td>000-000-0000</td></tr></table>'),
     '/?page_id=12': ('料金｜見本工務店', '料金', '<p>トイレの交換 165,000円から</p>'),
     '/works/2019/toilet.html': ('トイレ交換の例｜見本工務店', 'トイレ交換', '<p>1日で終わりました。</p><img src="/a.jpg">'),
     '/contact/': ('問い合わせ｜見本工務店', '問い合わせ', '<form method="post"></form>'),
     '/%E6%96%BD%E5%B7%A5%E4%BE%8B/%E5%8F%B0%E6%89%80/': ('台所の施工例｜見本工務店', '台所', '<p>4日で入れ替えました。</p>'),
     '/campaign2018/': ('2018年の催し｜見本工務店', '催し', '<p>終わりました。</p>')}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        p = self.path; b = b''
        if p == '/old/': self.send_response(302); self.send_header('Location', '/company/'); self.end_headers(); return
        if p == '/sitemap.xml': b = ('<urlset>' + ''.join(f'<url><loc>http://{self.headers["Host"]}{x}</loc></url>' for x in ('/', '/campaign2018/', '/%E6%96%BD%E5%B7%A5%E4%BE%8B/%E5%8F%B0%E6%89%80/')) + '</urlset>').encode(); t = 'text/xml'
        elif p in D: a = D[p]; sj = p == '/company/'; b = (W % ('Shift_JIS' if sj else 'utf-8', a[0], a[1] + 'の説明', a[1], a[2])).encode('cp932' if sj else 'utf-8'); t = 'text/html'
        else: self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header('Content-Type', t); self.end_headers(); self.wfile.write(b)
if __name__ == '__main__':
    s = HTTPServer(('127.0.0.1', 0), H); print(s.server_port, flush=True); s.serve_forever()
