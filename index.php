<?php
// Sender index.html med delingstaggene satt etter dagens dato, så forhåndsvisningen
// (Facebook, Messenger, iMessage, Slack) viser like mange lys som siden.
// Samme regel som skriptet i index.html: xx før 1. søndag, 00–11 for 1.–4. søndag, 11 fra jul til 6. januar.
declare(strict_types=1);

$tz = new DateTimeZone('Europe/Oslo');
// ADVENT_TODAY (YYYY-MM-DD) brukes bare fra kommandolinjen, av deploy/test_index.sh
$fake = PHP_SAPI === 'cli' ? getenv('ADVENT_TODAY') : false;
$today = new DateTimeImmutable($fake ?: 'today', $tz);
$y = (int) $today->format('Y');
if ((int) $today->format('n') === 1 && (int) $today->format('j') <= 6) {
    $y--;
}
$christmas = new DateTimeImmutable("$y-12-25", $tz);
$dw = (int) $christmas->format('w');
$a4 = $christmas->modify('-' . ($dw === 0 ? 7 : $dw) . ' days');
$sundays = [$a4->modify('-21 days'), $a4->modify('-14 days'), $a4->modify('-7 days'), $a4];

if ($today < $sundays[0]) {
    $w = 0;
} elseif ($today >= $christmas) {
    $w = 4;
} else {
    $w = min(4, intdiv((int) $sundays[0]->diff($today)->days, 7) + 1);
}

$months = ['jan', 'feb', 'mar', 'apr', 'mai', 'jun', 'jul', 'aug', 'sep', 'okt', 'nov', 'des'];
if ($w === 0) {
    $state = 'xx';
    $d = $sundays[0];
    $description = 'Registeret venter på første klokkepuls, ' . $d->format('j') . '. ' . $months[$d->format('n') - 1] . '.';
    $alt = 'Kretskort med to slukkede telys, merket Q1 og Q0';
} else {
    $state = sprintf('%d%d', (($w - 1) >> 1) & 1, ($w - 1) & 1);
    $d = $sundays[$w - 1];
    $description = "Utgang $state: $w. søndag i advent, " . $d->format('j') . '. ' . $months[$d->format('n') - 1] . '.';
    $lit = ['ingen tente lys', 'Q0 tent', 'Q1 tent', 'begge lysene tent'][$w - 1];
    $alt = "Kretskort med to telys, $lit: $state, $w. søndag i advent";
}

$e = fn(string $s): string => htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
$html = file_get_contents(__DIR__ . '/index.html');
$html = preg_replace('~(<meta property="og:image" content=")[^"]*~', '${1}https://advent.teinum.no/og-' . $state . '.png', $html, 1);
$html = preg_replace('~(<meta property="og:image:alt" content=")[^"]*~', '${1}' . $e($alt), $html, 1);
$html = preg_replace('~(<meta property="og:description" content=")[^"]*~', '${1}' . $e($description), $html, 1);

header('Content-Type: text/html; charset=utf-8');
// Kort levetid: tilstanden skifter ved midnatt søndag
header('Cache-Control: public, max-age=600');
echo $html;
