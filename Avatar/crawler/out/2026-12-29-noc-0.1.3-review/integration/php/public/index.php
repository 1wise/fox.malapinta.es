<?php
declare(strict_types=1);
header('Content-Type: text/html; charset=UTF-8');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');
$root = dirname(__DIR__);
require $root . '/vendor/autoload.php';
$twig = new \Twig\Environment(new \Twig\Loader\FilesystemLoader($root . '/templates'), ['autoescape'=>'html', 'strict_variables'=>true]);
$path = '/var/lib/fox-ask-jeeves/public/status.json';
$state = null;
if (is_readable($path) && filesize($path) <= 65536) {
    try {
        $candidate = json_decode(file_get_contents($path), true, 32, JSON_THROW_ON_ERROR);
        if (is_array($candidate) && ($candidate['schemaVersion'] ?? null) === 1 &&
            is_int($candidate['enabledSources'] ?? null) &&
            is_int($candidate['proposalsPending'] ?? null) &&
            is_int($candidate['successfulFetches'] ?? null) &&
            is_int($candidate['suspendedSources'] ?? null)) $state = $candidate;
    } catch (Throwable $e) { /* fail closed; no private diagnostics sent to clients */ }
}
$template = ($_GET['view'] ?? '') === 'text' ? 'terminal.html.twig' : 'index.html.twig';
echo $twig->render($template, ['state'=>$state]);
