@echo off
REM ==========================================================================
REM  Prepara tudo para o estudo de ruido (correr UMA vez, com a pessoa a ver).
REM    1. instala o pacote wilds sem mexer no PyTorch ROCm
REM    2. Waterbirds: descarrega (~1 GB) e extrai features, se ainda nao houver
REM    3. CelebA: descarrega (~1.3 GB) e extrai features (~200 mil imagens)
REM    4. verifica GPU e dados
REM    5. teste rapido do pipeline (2 seeds, grelha minima, ~2 min)
REM  Uso:  noise_study\setup_datasets.bat            (ambiente conda "rocm")
REM        noise_study\setup_datasets.bat outro_env
REM ==========================================================================
setlocal EnableExtensions
cd /d "%~dp0.."
set "ENV_NAME=rocm"
if not "%~1"=="" set "ENV_NAME=%~1"
set PYTHONUTF8=1
set PYTHONUNBUFFERED=1
if not exist logs mkdir logs

call :activate || goto :fail

echo.
echo [1/5] Pacotes (wilds sem dependencias, para nao trocar o PyTorch ROCm)
python -c "import wilds" 2>nul
if errorlevel 1 (
    pip install --no-deps wilds==2.0.0 || goto :fail
)
pip install outdated pytz tqdm pandas scipy matplotlib scikit-learn || goto :fail
python -c "import torch,sys; print('torch', torch.__version__, 'GPU:', torch.cuda.is_available()); sys.exit(0 if torch.cuda.is_available() else 1)"
if errorlevel 1 (
    echo ERRO: o PyTorch deste ambiente nao ve a GPU. Confirma que e o ambiente com o ROCm.
    goto :fail
)

echo.
echo [2/5] Waterbirds
if exist data\waterbirds_feats\test_g.npy (
    echo   features ja existem, a saltar
) else (
    if not exist data\waterbirds_v1.0\metadata.csv (
        python waterbirds\download_data.py || goto :fail
    )
    python waterbirds\extract_features.py --workers 4 || goto :fail
)

echo.
echo [3/5] CelebA (download ~1.3 GB + features; 15 a 40 min)
if exist data\celebA_feats\test_g.npy (
    echo   features ja existem, a saltar
) else (
    python noise_study\extract_features.py --dataset celebA || goto :fail
)

echo.
echo [4/5] Verificacao
python noise_study\check_data.py || goto :fail

echo.
echo [5/5] Teste rapido do pipeline (Waterbirds, ruido 0.10, 2 seeds)
python noise_study\run_noise.py --dataset waterbirds --noise 0.10 --quick || goto :fail

echo.
echo ===== SETUP OK. Agora: noise_study\run_overnight.bat =====
exit /b 0

:fail
echo.
echo ===== SETUP FALHOU (ver a mensagem acima) =====
exit /b 1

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
