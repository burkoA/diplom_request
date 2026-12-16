@echo off
setlocal

if not defined PYTHON set "PYTHON=py -3"

pushd "%~dp0.."
if errorlevel 1 exit /b 1

%PYTHON% 02_Normalized_Data\parse_logs.py
if errorlevel 1 goto failed
%PYTHON% 03_Summary_Tables\summarize.py
if errorlevel 1 goto failed
%PYTHON% 03_Summary_Tables\run_level_analysis.py
if errorlevel 1 goto failed
%PYTHON% 04_Figures\plot_figures.py
if errorlevel 1 goto failed
%PYTHON% 04_Figures\plot_distributions.py
if errorlevel 1 goto failed
%PYTHON% 07_Full_Pipeline\verify.py
if errorlevel 1 goto failed

echo.
echo PASS: Rebuilt normalized data, Tables 6/7, run-level CIs, and all 7 figures.
popd
exit /b 0

:failed
echo.
echo FAIL: Pipeline stopped after an unsuccessful step.
popd
exit /b 1
