@echo off
rem From the book "AI Agents, Step by Step", Volume 1
rem by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
rem What Windows Task Scheduler actually starts (Section 17.6).
rem
rem A scheduler runs a command, not a Python program, and the command
rem it runs inherits almost nothing: no console, no current folder you
rem chose, and whatever PATH the service hands it. So this file sets
rem the folder itself, calls the launcher by name, and appends both
rem streams to a log with the time in front of them. Without the
rem redirect there is nothing at all to read in the morning, because
rem a scheduled task's console is nobody's console.
setlocal
cd /d "%~dp0"
echo ---- %DATE% %TIME% starting >> outputs\ch17\scheduled.log
py -X utf8 ch17_pipeline.py "%USERPROFILE%\ch17\slides" --approve >> outputs\ch17\scheduled.log 2>&1
echo ---- %DATE% %TIME% exit %ERRORLEVEL% >> outputs\ch17\scheduled.log
endlocal
