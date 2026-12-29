#!/usr/bin/env python3
"""前のURLを1つずつ開き、新しいホームページで正しく着くかを確かめる。
  python3 kakunin.py mihon https://www.example.co.jp/
  python3 kakunin.py mihon https://tameshi.example.co.jp/ --tameshi   試しに置いた所（noindex が付いているのが正しい）"""
import csv, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from tanaoroshi import toru, moji, P


def main():
    tameshi = '--tameshi' in sys.argv
    if tameshi: sys.argv.remove('--tameshi')
    if len(sys.argv) != 3: sys.exit('使い方: python3 kakunin.py フォルダ 新しいホームページのURL')
    R, base = Path(sys.argv[1]), sys.argv[2]; ng = 0
    with open(R / 'hikkoshi.csv', encoding='utf-8-sig', newline='') as f: ls = [(r[0].strip(), r[1].strip()) for r in list(csv.reader(f))[1:] if r and r[0].strip()]
    moto = {}
    if (R / 'tanaoroshi.csv').exists():
        with open(R / 'tanaoroshi.csv', encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f): s = urlsplit(r['URL']); moto[s.path + ('?' + s.query if s.query else '')] = r
    def miru(x):
        a, b = x; u = urljoin(base, a); st, typ, body, saki, rb = toru(u); kai = 0; ban = []
        while saki and 300 <= st < 400 and kai < 5: ban.append(st); kai += 1; u = saki; st, typ, body, saki, rb = toru(u)
        m = []
        if b == 'なし': return a, b, st, ban, ([] if st in (404, 410) else [f'「なし」のはずが {st} です'])
        if st != 200: m.append(f'着いた先が {st} です')
        s = urlsplit(u)
        if s.path != urlsplit(b).path or s.netloc != urlsplit(base).netloc: m.append(f'違う所に着きました: {u}')
        if kai > 1: m.append(f'{kai}回転送されています')
        if st == 200 and 'html' in typ:
            p = P(); p.feed(moji(body, typ))
            nashi = p.noindex or 'noindex' in rb.lower()
            if nashi and not tameshi: m.append('noindex が付いています')
            if tameshi and not nashi: m.append('試しの場所なのに noindex がありません')
            k = moto.get(a, {})
            if a == b and k.get('題名') and k['題名'] != p.t.strip(): m.append(f'【題名】{k["題名"]} → {p.t.strip()}')
        return a, b, st, ban, m
    with ThreadPoolExecutor(4) as ex: kekka = list(ex.map(miru, ls))
    for a, b, st, ban, m in kekka:
        dame = [x for x in m if not x.startswith('【題名】')]; ng += bool(dame)
        print('NG' if dame else ('見' if m else 'OK'), a, '→', b, f'({"/".join(map(str, ban))})' if ban else '', '・'.join(m))
    print(f'前のURL {len(ls)}件のうち、直す所があるのは {ng}件。「見」は題名が変わったページです。わざと変えたかを確かめてください'); sys.exit(1 if ng else 0)


if __name__ == '__main__': main()
