@echo off
cd /d "%~dp0"

echo 1 - Inspiron-3847
echo 2 - ROCm2
echo 3 - X8DTL-5670

choice /c 123 /m "Select destination"

if errorlevel 3 goto X8DTL
if errorlevel 2 goto ROCM
if errorlevel 1 goto INSPIRON

:INSPIRON
set HOST=Inspiron-3847
goto COPY

:ROCM
set HOST=ROCm2
goto COPY

:X8DTL
set HOST=X8DTL-5670
goto COPY

:COPY
echo Converting line endings to Unix LF for system %HOST%

powershell -NoProfile -Command ^
  "$p = 'MakeTable.py'; $s = [System.IO.File]::ReadAllText($p); [System.IO.File]::WriteAllText($p, $s.Replace(\"`r`n\", \"`n\"), [System.Text.UTF8Encoding]::new($false))"

if errorlevel 1 (
    echo Line ending conversion FAILED
    pause
    exit /b 1
)

scp MakeTable.py jstateson@%HOST%:~/bt_bin/

if errorlevel 1 (
    echo Transfer MakeTable FAILED
) else (
    echo Transfer successful
)

powershell -NoProfile -Command ^
  "$p = 'FetchTemps.py'; $s = [System.IO.File]::ReadAllText($p); [System.IO.File]::WriteAllText($p, $s.Replace(\"`r`n\", \"`n\"), [System.Text.UTF8Encoding]::new($false))"

if errorlevel 1 (
    echo Line ending conversion FAILED
    pause
    exit /b 1
)

scp FetchTemps.py jstateson@%HOST%:~/bt_bin/

if errorlevel 1 (
    echo Transfer FetchTemps FAILED
) else (
    echo Transfer successful
)

powershell -NoProfile -Command ^
  "$p = 'UpdateTemps.sh'; $s = [System.IO.File]::ReadAllText($p); [System.IO.File]::WriteAllText($p, $s.Replace(\"`r`n\", \"`n\"), [System.Text.UTF8Encoding]::new($false))"

if errorlevel 1 (
    echo Line ending conversion FAILED
    pause
    exit /b 1
)

scp UpdateTemps.sh jstateson@%HOST%:~/bt_bin/

if errorlevel 1 (
    echo Transfer FetchTemps FAILED
) else (
    echo Transfer successful
)


scp "CheckGPUs.sh" jstateson@%HOST%:~/bt_bin/
ssh jstateson@%HOST% "sed -i 's/\r$//' ~/bt_bin/CheckGPUs.sh && chmod +x ~/bt_bin/CheckGPUs.sh && bash -n ~/bt_bin/CheckGPUs.sh"
pause