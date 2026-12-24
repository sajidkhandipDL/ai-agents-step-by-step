@echo off
rem From the book "AI Agents, Step by Step", Volume 1
rem by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
rem Project 2's scheduled job: a render and nothing else, so the task
rem needs no mailbox and no model. Same three habits as the pipeline's
rem wrapper: set the folder, call the launcher by name, and append both
rem streams to a log, because a scheduled task's console is nobody's.
setlocal
cd /d "%~dp0"
echo ---- %DATE% %TIME% starting >> outputs\ch17\scheduled_render.log
py -X utf8 ch17_render.py "%USERPROFILE%\ch17\slides" "%USERPROFILE%\ch17\scheduled.mp4" --seconds 2 >> outputs\ch17\scheduled_render.log 2>&1
echo ---- %DATE% %TIME% exit %ERRORLEVEL% >> outputs\ch17\scheduled_render.log
endlocal
