@echo off
REM Mo link https cong khai toi server (cong 8000) bang Cloudflare Quick Tunnel chay trong Docker.
REM Chay run_server.bat truoc (cua so khac), roi chay file nay. Link doi moi lan khoi dong lai tunnel.
cd /d "%~dp0"
docker compose --profile tunnel up -d --force-recreate tunnel || (echo Khong chay duoc tunnel. Hay mo Docker Desktop. & pause & exit /b 1)
echo Dang cho Cloudflare cap link...
powershell -NoProfile -Command "$u=$null; for($i=0; $i -lt 30 -and -not $u; $i++){ Start-Sleep 1; $m = docker compose logs tunnel 2>&1 | Select-String -Pattern 'https://[a-z0-9-]+\.trycloudflare\.com' | Select-Object -Last 1; if($m){ $u = $m.Matches[0].Value } }; if($u){ Write-Host ''; Write-Host ('Link cong khai: ' + $u) -ForegroundColor Green; Write-Host 'Nhap link nay vao app: Cai dat -> Dia chi server.'; Write-Host ('Muon link trong tin Telegram dung duoc tu xa: dat PUBLIC_BASE_URL=' + $u + ' trong .env roi chay lai run_server.bat') } else { Write-Host 'Chua lay duoc link. Xem: docker compose logs tunnel' -ForegroundColor Yellow }"
echo.
echo Tat tunnel: docker compose --profile tunnel stop tunnel
pause
