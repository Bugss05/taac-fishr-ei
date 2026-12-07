@echo off
REM ==== Passo 3: o MESMO pipeline da noite, com poucos exemplos, 4 trabalhos em paralelo na GPU (minutos) ====
REM Se acabar com tudo "feito", a noite pode comecar.
REM Resultados: results\noise_study_smoke\summary.md   Logs: logs\orchestrator_smoke.log, logs\jobs_smoke\
cd /d "%~dp0.."
if not "%~1"=="" set "ENV_NAME=%~1"
call "%~dp0_ativar.bat" || exit /b 1
python noise_study\orchestrate.py --smoke --workers 4
if errorlevel 1 (
    echo ===== TESTE RAPIDO COM FALHAS: ver logs\orchestrator_smoke.log e logs\jobs_smoke\ =====
    exit /b 1
)
echo ===== TESTE RAPIDO OK. Agora: noise_study\4_correr_noite.bat =====
exit /b 0
