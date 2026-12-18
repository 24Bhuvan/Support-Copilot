param([Parameter(Mandatory)][string]$Command, [string]$Project='support-copilot', [switch]$Online)
$ErrorActionPreference='Stop'
$image='ghcr.io/astral-sh/uv@sha256:7912fa31a978a2a88e440cac9342c3e3f0683323bd5d134ce3b05b456ff2c358'
$network = if ($Online) { 'bridge' } else { "${Project}_backend" }
$opts = @('--rm','--network',$network,'-v',"${PWD}:/work",'-w','/work',
    '-v',"${Project}-venv:/opt/venv",'-v','support-copilot-uv-cache:/root/.cache/uv',
    '-v','support-copilot-hf-cache:/hf','-e','HF_HOME=/hf','-e','UV_PROJECT_ENVIRONMENT=/opt/venv',
    '-e','PYTHONDONTWRITEBYTECODE=1','-e','OMP_NUM_THREADS=4','-e','WINDOWS_BIND=1','-e','MYPY_CACHE_DIR=/opt/venv/mypy-cache')
if (!$Online) { $opts += @('-e','HF_HUB_OFFLINE=1','-e','UV_OFFLINE=1') }
docker run @opts $image sh -ec ('export PATH=/opt/venv/bin:$PATH; ' + $Command)
if ($LASTEXITCODE) { throw "Development command failed ($LASTEXITCODE)" }
