@echo off
REM ==== Passo 4: a noite toda. 18 trabalhos por prioridade; cada um retoma onde ficou; o resumo e refeito no fim de cada um ====
REM Progresso: logs\orchestrator.log e logs\status.json   Por trabalho: logs\jobs\<trabalho>.log
REM Resultados: results\noise_study\summary.md (+ figuras)  Parar: Ctrl+C (correr de novo retoma)
REM O Windows nao suspende enquanto um trabalho corre (pedido do proprio processo; nada fica alterado).
cd /d "%~dp0.."
if not "%~1"=="" set "ENV_NAME=%~1"
call "%~dp0_ativar.bat" || exit /b 1
python noise_study\orchestrate.py --workers 1
echo ===== FIM. Resumo em results\noise_study\summary.md =====
exit /b 0
