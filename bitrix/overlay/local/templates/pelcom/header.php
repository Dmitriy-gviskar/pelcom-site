<?php if (!defined('B_PROLOG_INCLUDED') || B_PROLOG_INCLUDED !== true) die();
global $pelcomPage, $pelcomModel, $pelcomInterior, $pelcomPngShell;
$page = preg_match('/^[a-z0-9-]+$/D', $pelcomPage ?? '') ? $pelcomPage : 'pelcom-landing';
require_once __DIR__.'/site-refresh.php';
$pelcomInterior = pelcomUsesInteriorTheme($page);
$pelcomPngShell = $page !== 'pelcom-landing';
$infoTheme = in_array($page, ['software', 'pelcom-about', 'pelcom-service', 'contacts'], true)
    || str_starts_with($page, 'pelcom-software-');
$equipmentTheme = $page === 'products' || $page === 'pelcom-rugged-tablet' || !empty($pelcomModel)
    || $page === 'solutions' || str_starts_with($page, 'pelcom-solution-')
    || preg_match('~^/catalog(?:/|$)~', parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH) ?: '/');
if ($pelcomPngShell) {
    require_once __DIR__.'/png-shell.php';
}
$siteConfig=require $_SERVER['DOCUMENT_ROOT'].'/local/config/pelcom.php';
$origin=$siteConfig['origin'];
$canonical=$origin.(parse_url($_SERVER['REQUEST_URI'],PHP_URL_PATH) ?: '/');
?><!DOCTYPE html><html lang="ru"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title><?php $APPLICATION->ShowTitle(); ?></title><meta name="robots" content="<?= $siteConfig['indexing'] ? 'index,follow' : 'noindex,nofollow' ?>">
<meta property="og:type" content="website"><meta property="og:site_name" content="Pelcom"><meta property="og:locale" content="ru_RU">
<meta property="og:title" content="<?php $APPLICATION->AddBufferContent(static function() use ($APPLICATION) { return htmlspecialcharsbx($APPLICATION->GetTitle()); }); ?>">
<meta property="og:description" content="<?php $APPLICATION->AddBufferContent(static function() use ($APPLICATION) { return htmlspecialcharsbx($APPLICATION->GetPageProperty('description')); }); ?>">
<meta property="og:url" content="<?=htmlspecialcharsbx($canonical)?>"><meta property="og:image" content="<?=htmlspecialcharsbx($origin)?>/pelcom-share-20261202.png">
<meta property="og:image:width" content="1672"><meta property="og:image:height" content="941"><meta property="og:image:type" content="image/png"><meta property="og:image:alt" content="Логотип Pelcom"><meta name="twitter:image" content="<?=htmlspecialcharsbx($origin)?>/pelcom-share-20261202.png">
<meta name="twitter:card" content="summary_large_image"><link rel="canonical" href="<?=htmlspecialcharsbx($canonical)?>">
<?php $APPLICATION->ShowHead();
// pelcom-favicon-head: page fragments must not override the shared versioned icons.
ob_start();
require __DIR__.'/parts/'.$page.'-head.php';
$pelcomHead = ob_get_clean();
// Keep legacy structured data in page fragments consistent with the shared preview.
$pelcomHead = str_replace('/og-image.png', '/pelcom-share-20261202.png', $pelcomHead);
echo preg_replace('~<link\b(?=[^>]*\brel\s*=\s*(?:["\'](?:icon|shortcut icon|apple-touch-icon)["\']|(?:icon|apple-touch-icon)(?=[\s>])))[^>]*>~i', '', $pelcomHead);
?>
<link rel="icon" type="image/svg+xml" href="/favicon.svg?v=20261130">
<link rel="icon" type="image/x-icon" sizes="any" href="/favicon.ico?v=20261130">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png?v=20261130">
<link rel="apple-touch-icon" href="/apple-touch-icon.png?v=20261130">
<style>.hd,#hdr{top:var(--pelcom-admin-offset,0px)!important}.hero>.crumbs,.pg-hero>.crumbs{top:86px}.crumbs-i{flex-wrap:wrap}@media(max-width:640px){.hero>.crumbs,.pg-hero>.crumbs{top:80px}}@media(max-width:640px){section[style*="padding:100px"]{padding:48px 20px!important}.s-title{font-size:clamp(22px,6vw,32px);overflow-wrap:anywhere}.pelcom-model .gl{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.pelcom-model .st td{padding:12px 8px;overflow-wrap:anywhere}}@media(max-width:640px){.pg-h{font-size:clamp(30px,10vw,48px)}}</style>
<link rel="stylesheet" href="/pelcom-analytics.css?v=2">
<style id="pelcom-gallery-layout">
.hero-inner:has(.hero-media){grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
.hero-inner:has(.hero-media)>*{min-width:0}
.hero-media,.hero-media .media-view,.hero-media .spin360{width:100%;min-width:0}
.hero-media img{display:block;width:100%;height:auto;max-width:100%}
.hero-media .media-view[hidden]{display:none!important}
.hero-media .media-tabs{display:flex;gap:8px;margin-bottom:12px}
.hero-media .mt{border:1px solid #49628a;background:#20273d;color:#fff;border-radius:20px;padding:9px 18px;font:inherit;cursor:pointer}
.hero-media .mt.active{background:#1670ed;border-color:#1670ed}
.hero-media .spin360{position:relative;overflow:hidden;border-radius:18px;background:#eeeeec;cursor:grab;touch-action:pan-y;user-select:none}
.hero-media .spin360:active{cursor:grabbing}
.hero-media .spin360-hint{position:absolute;bottom:12px;left:50%;transform:translateX(-50%);background:#182139d9;color:#fff;border-radius:20px;padding:7px 16px;white-space:nowrap}
@media(max-width:900px){.hero-inner:has(.hero-media){grid-template-columns:minmax(0,1fr)}.hero:has(.hero-media){padding-top:210px!important}}
</style>
<style>
@media(max-width:640px){
  .pelcom-model .cta-band{padding-inline:20px}
  .pelcom-model .cta-band h2{font-size:clamp(22px,7vw,28px);overflow-wrap:anywhere}
}
</style>
<link rel="stylesheet" href="/ui-polish.css?v=20261109-6">
<?php if ($pelcomInterior): ?>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&amp;family=Montserrat:wght@600;700&amp;display=swap">
<link rel="stylesheet" href="/solutions-redesign.css?v=20261124-chrome">
<link rel="stylesheet" href="/site-refresh.css?v=20261124">
<?php endif; ?>
<?php if ($pelcomPngShell): ?>
<link rel="stylesheet" href="/png-shell.css?v=20261124">
<?php endif; ?>
<?php if ($equipmentTheme): ?>
<link rel="stylesheet" href="/equipment-theme.css?v=20261124">
<?php endif; ?>
<?php if ($infoTheme): ?>
<link rel="stylesheet" href="/info-theme.css?v=20261127">
<?php endif; ?>
<?php if ($pelcomPngShell): ?>
<link rel="stylesheet" href="/pelcom-readable.css?v=20261130-cutouts">
<?php if ($equipmentTheme): ?>
<link rel="stylesheet" href="/pelcom-gallery-cutouts.css?v=20261127">
<?php endif; ?>
<?php endif; ?>
</head><body class="pelcom-page-<?=htmlspecialcharsbx($page)?> <?= !empty($pelcomModel) ? 'pelcom-model' : '' ?><?= $pelcomInterior ? ' pelcom-refresh' : '' ?><?= $pelcomPngShell ? ' pelcom-png-shell' : '' ?><?= $equipmentTheme ? ' pelcom-equipment-theme' : '' ?><?= $infoTheme ? ' pelcom-info-theme' : '' ?>"><div id="panel"><?php $APPLICATION->ShowPanel(); ?></div>
<script>(function(){var p=document.getElementById('panel');if(!p)return;function sync(){document.documentElement.style.setProperty('--pelcom-admin-offset',Math.max(0,(document.getElementById('bx-panel')||p).getBoundingClientRect().bottom)+'px')}sync();window.addEventListener('scroll',sync,{passive:true});if(window.ResizeObserver)new ResizeObserver(sync).observe(p)})();</script>
<?php
if ($pelcomPngShell) {
    ob_start();
    require __DIR__.'/parts/'.$page.'-header.php';
    echo pelcomPngHeader($page, ob_get_clean());
} else {
    require __DIR__.'/parts/'.$page.'-header.php';
}
if ($pelcomInterior) {
    echo '<div class="pelcom-content'.(!empty($pelcomModel) ? ' equipment-detail' : '').'">';
}
?>
