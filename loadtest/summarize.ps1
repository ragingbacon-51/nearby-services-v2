param([Parameter(Mandatory)][string]$Path)

$m = (Get-Content $Path -Raw | ConvertFrom-Json).metrics
function Val($metric, $name) { $v = $metric.$name; if ($null -eq $v) { return '' } else { return [math]::Round($v, 1) } }

$all = $m.http_req_duration
$reqs = $m.http_reqs
"requests: $($reqs.count)  rate: $([math]::Round($reqs.rate, 1))/s  failed: $([math]::Round($m.http_req_failed.value * 100, 2))%  throttled(429): $($m.throttled_429.count)"
"overall  avg $(Val $all 'avg')ms  p90 $(Val $all 'p(90)')ms  p95 $(Val $all 'p(95)')ms  max $(Val $all 'max')ms"
"{0,-16} {1,9} {2,9} {3,9}" -f 'endpoint', 'avg ms', 'p95 ms', 'max ms'
foreach ($e in 'nearby', 'bookings', 'notifications', 'categories', 'messages', 'reviews', 'booking_create') {
    $x = $m."http_req_duration{endpoint:$e}"
    if ($x) { "{0,-16} {1,9} {2,9} {3,9}" -f $e, (Val $x 'avg'), (Val $x 'p(95)'), (Val $x 'max') }
}
