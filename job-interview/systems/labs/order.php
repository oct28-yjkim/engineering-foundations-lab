<?php
$wait = $_SERVER['LAB_WAIT'] ?? '';
if ($wait === 'slow') { usleep(550000); }
if ($wait === 'busy') { usleep(1500000); }
echo '3 18000';
