@echo off
setlocal
cd /d "%~dp0"

where pdflatex >nul 2>&1
if errorlevel 1 (
    echo pdflatex was not found. Install MiKTeX or TeX Live and add it to PATH.
    pause
    exit /b 1
)

pdflatex -interaction=nonstopmode -halt-on-error cover.tex
if errorlevel 1 goto :failed
pdflatex -interaction=nonstopmode -halt-on-error cover.tex
if errorlevel 1 goto :failed

echo.
echo Build successful: %~dp0cover.pdf
pause
exit /b 0

:failed
echo.
echo Build failed. See cover.log for details.
pause
exit /b 1
