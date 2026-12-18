& {
    $ErrorActionPreference = 'Stop'
    $model = 'qwen2.5:3b'
    $url = 'http://127.0.0.1:11434/api'
    $base = @('compose','-f','docker-compose.yml')
    $dc = $base + @('-f','docker-compose.gpu.yml')

    if (!(Test-Path docker-compose.yml)) { throw 'Run from the repository root' }
    if (!(Test-Path docker-compose.gpu.yml)) {
        Set-Content docker-compose.gpu.yml "services:`n  ollama:`n    gpus: all" -Encoding ascii
    }

    docker @dc config --quiet
    if ($LASTEXITCODE) { throw 'Invalid Compose configuration' }
    docker @dc pull ollama
    if ($LASTEXITCODE) { throw 'Ollama image download failed' }
    docker @dc up -d --wait --wait-timeout 180 ollama
    if ($LASTEXITCODE) {
        Write-Warning 'GPU startup failed. Retrying with the base CPU configuration.'
        $dc = $base
        docker @dc up -d --wait --wait-timeout 180 ollama
        if ($LASTEXITCODE) { throw 'Check Docker logs and port 11434' }
    }
    docker @dc exec -T ollama ollama pull $model
    if ($LASTEXITCODE) { throw 'Model download failed' }

    function Get-CopilotModel {
        $item = (Invoke-RestMethod "$url/tags" -TimeoutSec 30).models |
            Where-Object { $_.name -eq $model } | Select-Object -First 1
        if (!$item.digest -or !$item.details.quantization_level) { throw 'Missing model metadata' }
        return $item
    }

    function Request-CopilotCompletion($promptText, $schema) {
        $body = @{
            model = $model
            prompt = $promptText
            stream = $false
            keep_alive = '5m'
            options = @{ temperature = 0; num_ctx = 2048; num_predict = 96 }
        }
        if ($schema) { $body.format = $schema }
        $result = Invoke-RestMethod "$url/generate" -Method Post -ContentType 'application/json' -Body ($body | ConvertTo-Json -Depth 10) -TimeoutSec 180
        if (!$result.done -or !$result.response.Trim()) { throw 'Incomplete generation' }
        return $result.response.Trim()
    }

    $info = Get-CopilotModel
    $version = (Invoke-RestMethod "$url/version" -TimeoutSec 30).version
    $question = 'In one short sentence, explain what an order tracking number is.'
    $reply = Request-CopilotCompletion $question $null
    Write-Host "Completion: $reply"

    $schema = @{
        type = 'object'
        properties = @{
            tool = @{ type = 'string'; enum = @('lookup_order','create_ticket','escalate_to_human') }
            order_id = @{ type = 'string' }
        }
        required = @('tool','order_id')
        additionalProperties = $false
    }
    $raw = Request-CopilotCompletion 'Where is my order ORD-123? Return the correct tool and exact order_id as JSON.' $schema
    Write-Host "Structured output: $raw"
    $obj = $raw | ConvertFrom-Json
    if ($obj.tool -cne 'lookup_order' -or $obj.order_id -cne 'ORD-123' -or @($obj.PSObject.Properties).Count -ne 2) { throw 'Unexpected tool proposal' }

    $container = docker @dc ps -q ollama
    if (!$container) { throw 'Missing Ollama container' }
    $before = docker inspect --format '{{.State.StartedAt}}' $container
    docker @dc restart ollama
    if ($LASTEXITCODE) { throw 'Restart failed' }
    docker @dc up -d --wait --wait-timeout 180 ollama
    if ($LASTEXITCODE) { throw 'Ollama did not recover' }
    $after = docker inspect --format '{{.State.StartedAt}}' $container
    if (!$before -or !$after -or $before -eq $after) { throw 'Restart unverified' }
    if ((Get-CopilotModel).digest -ne $info.digest) { throw 'Model digest changed' }
    $again = Request-CopilotCompletion $question $null
    $loaded = (Invoke-RestMethod "$url/ps" -TimeoutSec 30).models |
        Where-Object { $_.name -eq $model } | Select-Object -First 1
    if (!$loaded) { throw 'Model missing from running models' }
    $report = [ordered]@{
        checked_utc = [DateTime]::UtcNow.ToString('o')
        ollama_version = $version
        model = $info.name
        digest = $info.digest
        parameters = $info.details.parameter_size
        quantization = $info.details.quantization_level
        context_requested = 2048
        vram_bytes = $loaded.size_vram
        completion = $reply
        proposal = $obj
        restart_verified = $true
        digest_preserved = $true
        after_restart = $again
    }
    $json = $report | ConvertTo-Json -Depth 5
    Set-Content docs/validation/step_17_ollama.json $json -Encoding utf8
    Write-Output $json
    Write-Host 'STEP 17 PASS' -ForegroundColor Green
}
