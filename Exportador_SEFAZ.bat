@echo off
REM ==========================================================
REM  Abre a tela do Exportador SEFAZ-MT com um clique.
REM  IMPORTANTE: deixe este .bat na MESMA pasta do sefaz_gui.py
REM  (a pasta ...\CRIPTS\Consultas).
REM ==========================================================
cd /d "%~dp0"
start "" pythonw "sefaz_gui.py"