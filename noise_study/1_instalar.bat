@echo off
REM ==== Passo 1: instala o que falta no ambiente conda (por defeito "rocm"), sem tocar no PyTorch ====
REM Uso: noise_study\1_instalar.bat   ou   noise_study\1_instalar.bat outro_env
cd /d "%~dp0.."
if not "%~1"=="" set "ENV_NAME=%~1"
call "%~dp0_ativar.bat" || exit /b 1
if not exist logs mkdir logs
echo [1/3] requirements (sem torch)
python -m pip install -r noise_study\requirements_noise.txt || goto :fail
echo [2/3] wilds sem dependencias (para nao trocar o PyTorch ROCm)
python -m pip install --no-deps wilds==2.0.0 || goto :fail
echo [3/3] verificacao
python -c "import torch,torchvision,wilds,transformers,gdown,sklearn,scipy,pandas,matplotlib; print('torch',torch.__version__,'| GPU',torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '')" || goto :fail
python -c "import torch,sys; sys.exit(0 if torch.cuda.is_available() else 1)" || (echo ERRO: o PyTorch deste ambiente nao ve a GPU & goto :fail)
echo ===== INSTALACAO OK =====
exit /b 0
:fail
echo ===== INSTALACAO FALHOU (ver acima) =====
exit /b 1
