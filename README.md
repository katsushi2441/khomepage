# Kurage ホームページ（khomepage）

会社のホームページを作り直すときに、いまのページを調べ、見本から作り、前の URL を引き継ぐためのシステムです。
Python だけで動き、できあがるのはふつうの HTML です。Apache のレンタルサーバーに置けます。

| ファイル | すること |
|---|---|
| `tanaoroshi.py` | いまのホームページを読み、ページの一覧・文・引っ越しの表を作る |
| `tsukuru.py` | 文と写真から、公開するホームページと転送の設定を作る |
| `kakunin.py` | 前の URL を1つずつ開き、新しいページに正しく着くかを確かめる |
| `mihon/` | 見本のホームページ（見本工務店・架空の会社）。写して使う |

## 使い方

```bash
cp -r mihon shigoto
python3 tanaoroshi.py https://いまのホームページ/ shigoto
# shigoto/hikkoshi.csv に新しい URL を書き、shigoto/kaisha.json と pages/ を自社の内容に直す
python3 tsukuru.py shigoto
python3 kakunin.py shigoto https://新しいホームページ/
```

- `pages/` の場所が、そのまま URL になります。お知らせは `oshirase/2026-12-29-名前.md` を足します
- 転送は 302（一時的）で始まります。本番で確かめてから、`kaisha.json` の `tensou` を 301 にします
- `python3 tsukuru.py shigoto --tameshi` は、試しに置く分を、検索に出さない印つきで作ります。ページのリンクは `/` から始まるので、サブドメインなど、いちばん上のフォルダに置いてください
- 問い合わせは `toiawase.php`（PHP 7.4 以上）がメールで送ります。`toiawase_config.php.example` を写して設定します。内容はサーバーに残しません

必要なもの: Python 3.9 以上（追加の部品は要りません）。公開する側は Apache（mod_rewrite・試しに置くときは mod_headers）と PHP。
確かめたのは Ubuntu 22.04 の Python 3.10 と、Apache 2.4 の Docker です。

試験: `python3 tests/test_all.py`（Docker と Playwright が要ります）

MIT License / 株式会社エクスブリッジ
