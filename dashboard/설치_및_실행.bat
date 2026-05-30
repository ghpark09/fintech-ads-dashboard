@echo off
chcp 65001 > nul
echo.
echo ====================================
echo  ROAS 스트리밍 대시보드
echo ====================================
echo.

echo [1/2] 패키지 설치 중...
python -m pip install fastapi uvicorn pandas -q

echo.
echo [2/2] 서버 시작...
echo.
echo   브라우저: http://localhost:8765
echo   종료:    Ctrl+C
echo.

start http://localhost:8765
cd /d "%~dp0"
python -m uvicorn server:app --host 0.0.0.0 --port 8765

pause
