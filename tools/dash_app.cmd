@echo off
rem DASH-APP: the LT-FWD-01 / LT-FWD-02 operations page as a private local web page (127.0.0.1 only,
rem read-only, no performance values). Starts the server from this checkout's src and opens the browser with
rem the page URL and its access key (printed below too). Close this window or press Ctrl+C to stop it.
rem It installs nothing and writes nothing; set MONEYLAB_PYTHON to use another Python 3.14.
setlocal
cd /d "%~dp0.."
set "PYTHONPATH=%CD%\src"
set "PYTHONDONTWRITEBYTECODE=1"
if not defined MONEYLAB_PYTHON set "MONEYLAB_PYTHON=C:\MoneyLab\.venv\Scripts\python.exe"
if not defined MONEYLAB_DATA_DIR set "MONEYLAB_DATA_DIR=C:\MoneyLab\data"
if not defined MONEYLAB_LT_FWD_HASH_MIRROR set "MONEYLAB_LT_FWD_HASH_MIRROR=C:\MoneyLab-mirror"
if not defined MONEYLAB_LT_FWD2_HASH_MIRROR set "MONEYLAB_LT_FWD2_HASH_MIRROR=C:\MoneyLab-mirror-02"
"%MONEYLAB_PYTHON%" -m moneylab.dash.app --open %*
endlocal
