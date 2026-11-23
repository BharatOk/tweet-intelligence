@echo off
rem Durable D-092 adapter launcher (committed). Windows cannot exec a .py directly
rem as argv[0] (WinError 193), so Core's llm.agy_bin points here. Encoding is also
rem set inside the .py; this is belt-and-braces.
set PYTHONIOENCODING=utf-8:replace
python "%~dp0..\backend\tweet_intelligence\opencode_cli_adapter.py" %*
