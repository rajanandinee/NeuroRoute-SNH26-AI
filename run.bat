@echo off
cd /d "%~dp0"
echo ===== NeuroRoute =====
if "%GROQ_API_KEY%"=="" set /p GROQ_API_KEY=Paste your Groq API key and press Enter: 
echo Installing packages (first time only)...
python -m pip install -q requests streamlit pandas matplotlib
echo.
echo   1 = Run benchmark (fixed vs NeuroRoute)
echo   2 = Open live demo dashboard
echo   3 = List models available on your key
echo.
set /p C=Choose 1, 2 or 3 and press Enter: 
if "%C%"=="1" python benchmark.py
if "%C%"=="2" python -m streamlit run app.py
if "%C%"=="3" python list_models.py
echo.
pause
