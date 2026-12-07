@echo off
REM Ativa o ambiente conda (por defeito "rocm"). Chamado pelos outros .bat; sem setlocal de propósito.
if "%ENV_NAME%"=="" set "ENV_NAME=rocm"
if "%TAAC_DATA%"=="" (
    echo ERRO: define primeiro onde ficam os dados, fora do disco C. Exemplo:  set TAAC_DATA=D:\taac_data
    exit /b 1
)
if not exist "%TAAC_DATA%" mkdir "%TAAC_DATA%"
REM caches de modelos e do pip tambem fora do C
set "HF_HOME=%TAAC_DATA%\cache\huggingface"
set "TORCH_HOME=%TAAC_DATA%\cache\torch"
set "PIP_CACHE_DIR=%TAAC_DATA%\cache\pip"
if /i "%CONDA_DEFAULT_ENV%"=="%ENV_NAME%" exit /b 0
set "CONDA_BAT="
for %%P in ("%USERPROFILE%\miniconda3" "%USERPROFILE%\anaconda3" "%USERPROFILE%\miniforge3" "%LOCALAPPDATA%\miniconda3" "%LOCALAPPDATA%\anaconda3" "%ProgramData%\miniconda3" "%ProgramData%\anaconda3" "C:\miniconda3" "C:\anaconda3") do (
    if exist "%%~P\condabin\conda.bat" if not defined CONDA_BAT set "CONDA_BAT=%%~P\condabin\conda.bat"
)
if not defined CONDA_BAT for /f "delims=" %%C in ('where conda.bat 2^>nul') do if not defined CONDA_BAT set "CONDA_BAT=%%C"
if not defined CONDA_BAT (
    echo ERRO: nao encontrei o conda. Abre o "Anaconda Prompt", faz "conda activate %ENV_NAME%" e corre o .bat dai.
    exit /b 1
)
call "%CONDA_BAT%" activate %ENV_NAME%
if /i not "%CONDA_DEFAULT_ENV%"=="%ENV_NAME%" (
    echo ERRO: nao consegui ativar o ambiente conda "%ENV_NAME%".
    exit /b 1
)
set PYTHONUTF8=1
set PYTHONUNBUFFERED=1
REM limita as threads do BLAS por processo (evita "OpenBLAS: Memory allocation failed" com varios processos)
if "%OPENBLAS_NUM_THREADS%"=="" set OPENBLAS_NUM_THREADS=4
if "%OMP_NUM_THREADS%"=="" set OMP_NUM_THREADS=4
if "%MKL_NUM_THREADS%"=="" set MKL_NUM_THREADS=4
exit /b 0
