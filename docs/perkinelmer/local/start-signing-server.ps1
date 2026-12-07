# Local web server for the PM checklist signing page (no installation needed).
# Serves the files of this folder on http://localhost:8765/  (or the whole network with -Lan).
param([int]$Port = 8765, [switch]$Lan)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$web = Join-Path $root 'web'
$rootFull = [IO.Path]::GetFullPath($web).TrimEnd('\') + '\'
$mime = @{
  '.html' = 'text/html; charset=utf-8'; '.js' = 'application/javascript; charset=utf-8'
  '.json' = 'application/json; charset=utf-8'; '.pdf' = 'application/pdf'
  '.jpg' = 'image/jpeg'; '.png' = 'image/png'; '.css' = 'text/css; charset=utf-8'
}
if ($Lan) { $prefix = "http://+:$Port/" } else { $prefix = "http://localhost:$Port/" }
$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add($prefix)
try { $listener.Start() } catch {
  Write-Host "Impossible de demarrer le serveur sur $prefix : $($_.Exception.Message)" -ForegroundColor Red
  if ($Lan) { Write-Host "Mode reseau : lancez d'abord 'autoriser-acces-reseau.bat' en tant qu'administrateur." }
  else { Write-Host "Le serveur tourne peut-etre deja (port $Port occupe)." }
  Start-Sleep -Seconds 8; exit 1
}
Write-Host "Serveur de signature demarre : $prefix  (fermez cette fenetre pour l'arreter)" -ForegroundColor Green
while ($listener.IsListening) {
  $ctx = $listener.GetContext(); $req = $ctx.Request; $res = $ctx.Response
  try {
    $rel = [Uri]::UnescapeDataString($req.Url.AbsolutePath.TrimStart('/'))
    if ($rel -eq '') { $rel = 'index.html' }
    if ($rel -eq 'sign') { $rel = 'sign.html' }
    $path = [IO.Path]::GetFullPath((Join-Path $web $rel))
    if (-not $path.StartsWith($rootFull, [StringComparison]::OrdinalIgnoreCase) -or -not (Test-Path -LiteralPath $path -PathType Leaf)) {
      $res.StatusCode = 404; $bytes = [Text.Encoding]::UTF8.GetBytes('Not found'); $res.ContentType = 'text/plain'
    } else {
      $bytes = [IO.File]::ReadAllBytes($path)
      $ext = [IO.Path]::GetExtension($path).ToLower()
      if ($mime.ContainsKey($ext)) { $res.ContentType = $mime[$ext] } else { $res.ContentType = 'application/octet-stream' }
    }
    $res.Headers.Add('Cache-Control', 'no-store')
    $res.ContentLength64 = $bytes.Length
    $res.OutputStream.Write($bytes, 0, $bytes.Length)
  } catch { Write-Host "Erreur : $($_.Exception.Message)" -ForegroundColor Yellow }
  finally { $res.Close() }
}
