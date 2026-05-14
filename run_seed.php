<?php
$key = $_GET['key'] ?? '';

if ($key !== 'hiera2026') {
    http_response_code(403);
    exit('Yetkisiz erişim');
}

require __DIR__ . '/database/seed_all_districts.php';