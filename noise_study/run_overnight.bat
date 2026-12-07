@echo off
REM ==========================================================================
REM  Corre o estudo de ruido durante a noite, por ordem de prioridade.
REM  Cada trabalho grava cada seed quando acaba (pode-se parar e voltar a correr:
REM  retoma onde ficou). Depois de cada trabalho atualiza o resumo.
REM
REM  Ordem (as mais importantes primeiro):
REM    1. waterbirds 0.10   o dataset onde funcionou, com ruido injetado
REM    2. waterbirds 0.25
REM    3. celebA     0.00   outro dataset real sem ruido injetado
REM    4. celebA     0.10
REM    5. waterbirds 0.05
REM    6. waterbirds 0.00   controlo: deve reproduzir a grelha principal
REM
REM  Logs:       logs\overnight.log (resumo) e logs\<dataset>_<ruido>.log
REM  Resultados: results\noise_study\  (summary.md, wga_vs_noise.png, ...)
REM  Uso:  noise_study\run_overnight.bat            (ambiente conda "rocm")
REM        noise_study\run_overnight.bat outro_env
REM  Para acelerar ~15%%: set EIIL_MODE=long antes de correr (so o candidato 10000/1e-3).
REM ==========================================================================
setlocal EnableExtensions
cd /d "%~dp0.."
set "ENV_NAME=rocm"
if not "%~1"=="" set "ENV_NAME=%~1"
if not defined EIIL_MODE set "EIIL_MODE=both"
set PYTHONUTF8=1
set PYTHONUNBUFFERED=1
if not exist logs mkdir logs

call :activate || exit /b 1
python noise_study\check_data.py > logs\check_data.log 2>&1
if errorlevel 1 (
    type logs\check_data.log
    echo ERRO: a verificacao falhou. Corre primeiro noise_study\setup_datasets.bat
    exit /b 1
)

echo %date% %time% INICIO (EIIL_MODE=%EIIL_MODE%) >> logs\overnight.log
echo Inicio %date% %time%. Acompanhar: logs\overnight.log e results\noise_study\*\run.log

for %%J in (waterbirds:0.10 waterbirds:0.25 celebA:0.00 celebA:0.10 waterbirds:0.05 waterbirds:0.00) do call :job %%J

echo %date% %time% FIM >> logs\overnight.log
echo Fim %date% %time%. Resumo em results\noise_study\summary.md
exit /b 0

:job
for /f "tokens=1,2 delims=:" %%a in ("%~1") do (
    set "DS=%%a"
    set "NZ=%%b"
)
if not exist data\%DS%_feats\test_g.npy (
    echo %date% %time% SALTADO %DS% %NZ% sem features >> logs\overnight.log
    echo Saltado %DS% %NZ% ^(sem features^)
    exit /b 0
)
echo %date% %time% COMECA %DS% %NZ% >> logs\overnight.log
echo [%time%] %DS% ruido %NZ% ...
python noise_study\run_noise.py --dataset %DS% --noise %NZ% --resume --eiil %EIIL_MODE% >> logs\%DS%_%NZ%.log 2>&1
if errorlevel 1 (
    echo %date% %time% FALHOU %DS% %NZ% ^(ver logs\%DS%_%NZ%.log^) >> logs\overnight.log
    echo   FALHOU: ver logs\%DS%_%NZ%.log
) else (
    echo %date% %time% ACABOU %DS% %NZ% >> logs\overnight.log
    echo   acabou
)
python noise_study\summarize.py > logs\summary.log 2>&1
exit /b 0

:activate
if /i "%CONDA_DEFAULT_ENV%"=="%ENV_NAME%" exit /b 0
set "CONDA_BAT="
for %%P in ("%USERPROFILE%\miniconda3" "%USERPROFILE%\anaconda3" "%USERPROFILE%\miniforge3" "%LOCALAPPDATA%\miniconda3" "%LOCALAPPDATA%\anaconda3" "%ProgramData%\miniconda3" "%ProgramData%\anaconda3" "C:\miniconda3" "C:\anaconda3") do (
    if exist "%%~P\condabin\conda.bat" if not defined CONDA_BAT set "CONDA_BAT=%%~P\condabin\conda.bat"
)
if not defined CONDA_BAT for /f "delims=" %%C in ('where conda.bat 2^>nul') do if not defined CONDA_BAT set "CONDA_BAT=%%C"
if not defined CONDA_BAT (
    echo ERRO: nao encontrei o conda. Abre o "Anaconda Prompt", faz "conda activate %ENV_NAME%" e corre este .bat dai.
    exit /b 1
)
call "%CONDA_BAT%" activate %ENV_NAME%
if errorlevel 1 (
    echo ERRO: nao consegui ativar o ambiente conda "%ENV_NAME%".
    exit /b 1
)
exit /b 0
