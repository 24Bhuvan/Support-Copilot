$ErrorActionPreference='Stop'
$os=Get-CimInstance Win32_OperatingSystem
$cpu=Get-CimInstance Win32_Processor
$dir='docs/benchmarks/tmp'
New-Item -ItemType Directory -Force $dir | Out-Null
$gpu=Get-Command nvidia-smi -ErrorAction SilentlyContinue
function Get-ResourceSample {
    $mem=Get-CimInstance Win32_OperatingSystem
    $sample=@{utc=[datetime]::UtcNow.ToString('o'); used_KiB=$mem.TotalVisibleMemorySize-$mem.FreePhysicalMemory; cpu_pct=(Get-CimInstance Win32_Processor).LoadPercentage}
    if ($gpu) {
        $values=(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader,nounits) -split ', '
        $sample.vram_MiB=[int]$values[0]
        $sample.gpu_pct=[int]$values[1]
    }
    return $sample
}
$inventory=@{os=$os.Caption; cpu=$cpu.Name; cores=$cpu.NumberOfCores; threads=$cpu.NumberOfLogicalProcessors
    ram_KiB=$os.TotalVisibleMemorySize; available_KiB=$os.FreePhysicalMemory
    disk_free_bytes=(Get-PSDrive -Name $PWD.Drive.Name).Free
    docker=(docker version --format '{{.Server.Version}}'); compose=(docker compose version --short)
    gpu='Unavailable (no nvidia-smi)'}
if ($gpu) { $inventory.gpu=nvidia-smi --query-gpu=name,driver_version,memory.total,memory.free --format=csv }
$samples=@(Get-ResourceSample)
$job=Start-Job -ArgumentList "$PWD" -ScriptBlock {
    param($root)
    Set-Location -LiteralPath $root
    & ./scripts/dev.ps1 'python -m scripts.benchmark_hardware 2>&1'
}
try {
    while ($job.State -in 'Running','NotStarted') {
        Start-Sleep -Milliseconds 500
        $samples+=Get-ResourceSample
    }
    Receive-Job $job -ErrorAction Stop
    if ($job.State -ne 'Completed') { throw 'Benchmark failed' }
    @{inventory=$inventory;samples=$samples} | ConvertTo-Json -Depth 6 | Set-Content "$dir/host.json" -Encoding utf8
    & ./scripts/dev.ps1 'python -m scripts.benchmark_hardware --report'
} finally { Remove-Job $job -Force }
