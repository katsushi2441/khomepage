<?php
// 問い合わせを受けてメールで送る。サーバーには内容を残さない。設定は toiawase_config.php（PHP 7.4 以上）
declare(strict_types=1);
mb_internal_encoding('UTF-8');
header('X-Content-Type-Options: nosniff'); header('X-Robots-Tag: noindex'); header('Cache-Control: no-store');
$c = is_file(__DIR__ . '/toiawase_config.php') ? require __DIR__ . '/toiawase_config.php' : null;
$h = fn(string $s): string => htmlspecialchars($s, ENT_QUOTES, 'UTF-8');
$owari = function (int $code, string $midashi, array $bun) use ($h): void {
    http_response_code($code);
    echo '<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' . $h($midashi) . '</title><link rel="stylesheet" href="/style.css"><main><h1>' . $h($midashi) . '</h1>';
    foreach ($bun as $b) { echo '<p>' . $h($b) . '</p>'; }
    echo '<p><a href="/contact/" onclick="if(history.length>1){history.back();return false}">入力に戻る</a></p></main></html>'; exit;
};
if (!is_array($c) || !filter_var($c['okurisaki'] ?? '', FILTER_VALIDATE_EMAIL) || !filter_var($c['sashidashi'] ?? '', FILTER_VALIDATE_EMAIL)) { $owari(503, 'いまは送れません', ['お手数ですが、お電話でお問い合わせください。']); }
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') { header('Location: /contact/', true, 302); exit; }
$denwa = 'お急ぎのときは、お電話（' . ($c['denwa'] ?? '') . '）でお問い合わせください。';
// よそのページに置かれたフォームからは受けない
$o = $_SERVER['HTTP_ORIGIN'] ?? '';
if ($o !== '' && strcasecmp((string)preg_replace('#^https?://#', '', $o), (string)($_SERVER['HTTP_HOST'] ?? '')) !== 0) { $owari(403, '送れませんでした', [$denwa]); }
$v = [];
foreach (['name' => 50, 'email' => 100, 'tel' => 20, 'body' => 3000, 'website' => 100] as $k => $n) {
    $x = $_POST[$k] ?? ''; $x = is_string($x) && mb_check_encoding($x, 'UTF-8') ? trim($x) : '';
    if ($k !== 'body') { $x = (string)preg_replace('/[\x00-\x1f\x7f]+/', ' ', $x); }   // 件名や差出人に改行を入れさせない
    if (mb_strlen($x) > $n) { $owari(400, '入力を確かめてください', ['文字が多すぎる欄があります。']); }
    $v[$k] = $x;
}
if ($v['website'] !== '') { header('Location: /contact/kanryou/', true, 303); exit; }   // 人には見えない欄。自動の書き込みは、ここを埋める
$e = [];
if ($v['name'] === '') { $e[] = 'お名前を書いてください。'; }
if (!filter_var($v['email'], FILTER_VALIDATE_EMAIL)) { $e[] = 'メールアドレスを確かめてください。'; }
if ($v['body'] === '') { $e[] = 'ご相談の内容を書いてください。'; }
if (($_POST['doui'] ?? '') !== '1') { $e[] = '個人情報の扱いを読み、同意にチェックしてください。'; }
if ($e) { $owari(400, '入力を確かめてください', $e); }
// 同じ所から1時間に5通まで。残すのは、元に戻せない印と時刻だけ
$f = sys_get_temp_dir() . '/toiawase_' . hash_hmac('sha256', (string)($_SERVER['REMOTE_ADDR'] ?? ''), __DIR__ . $c['okurisaki']);
$fp = @fopen($f, 'c+');
if ($fp && flock($fp, LOCK_EX)) {
    $t = array_filter(array_map('intval', explode(',', (string)stream_get_contents($fp))), fn(int $x): bool => $x > time() - 3600);
    if (count($t) >= 5) { $owari(429, 'しばらくしてからお送りください', [$denwa]); }
    $t[] = time(); ftruncate($fp, 0); rewind($fp); fwrite($fp, implode(',', $t)); fclose($fp);
}
mb_language('uni');
$b = "ホームページから問い合わせがありました。\n\nお名前: {$v['name']}\nメール: {$v['email']}\n電話: {$v['tel']}\n\n{$v['body']}\n";
if (!mb_send_mail($c['okurisaki'], ($c['kenmei'] ?? 'ホームページからの問い合わせ') . '（' . $v['name'] . '様）', $b, ['From' => $c['sashidashi'], 'Reply-To' => $v['email']], '-f' . $c['sashidashi'])) { $owari(500, '送れませんでした', [$denwa]); }
header('Location: /contact/kanryou/', true, 303);
