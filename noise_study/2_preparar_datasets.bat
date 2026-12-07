@echo off
REM ==== Passo 2: descarrega os datasets e extrai as features (Waterbirds, CelebA, CivilComments, PACS, VLCS) ====
REM Cada dataset falha sozinho sem parar os outros. Pode-se correr de novo: salta o que ja esta feito.
REM Log: logs\prepare.log      Uso: noise_study\2_preparar_datasets.bat [env]
cd /d "%~dp0.."
if not "%~1"=="" set "ENV_NAME=%~1"
call "%~dp0_ativar.bat" || exit /b 1
if not exist logs mkdir logs
REM os processos que leem imagens nao precisam de BLAS: 1 thread cada (poupa memoria)
set OPENBLAS_NUM_THREADS=1
set OMP_NUM_THREADS=1
set MKL_NUM_THREADS=1
python noise_study\prepare.py --workers 4
echo.
echo Se algum dataset falhou (ver RESUMO acima), corre outra vez este .bat: retoma.
exit /b 0
