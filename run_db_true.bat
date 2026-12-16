@echo off
cd /d "F:\InitialD5-Port\linuxloader\runtime"
"F:\InitialD5-Port\linuxloader\runtime\linuxloader.exe" "F:\InitialD5-Port\original\id5.elf" -g "F:\InitialD5-Port\original" -c "F:\InitialD5-Port\linuxloader\linuxloader.ini" -o "F:\InitialD5-Port\linuxloader\controls.ini" > "F:\InitialD5-Port\linuxloader\db_true.out.log" 2> "F:\InitialD5-Port\linuxloader\db_true.err.log"
echo EXITCODE=%ERRORLEVEL%>> "F:\InitialD5-Port\linuxloader\db_true.out.log"
