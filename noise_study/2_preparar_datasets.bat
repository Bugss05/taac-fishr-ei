@echo off
REM ==== Passo 2: descarrega os datasets e extrai as features (Waterbirds, CelebA, CivilComments, PACS, VLCS) ====
REM Cada dataset falha sozinho sem parar os outros. Pode-se correr de novo: salta o que ja esta feito.
REM Log: logs\prepare.log      Uso: noise_study\2_preparar_datasets.bat [env]
cd /d "%~dp0.."
if not "%~1"=="" set "ENV_NAME=%~1"
call "%~dp0_ativar.bat" || exit /b 1
if not exist logs mkdir logs
python noise_study\prepare.py
echo.
echo Se algum dataset falhou (ver RESUMO acima), corre outra vez este .bat: retoma.
exit /b 0
