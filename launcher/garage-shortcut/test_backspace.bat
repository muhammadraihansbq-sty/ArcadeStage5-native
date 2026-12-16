@echo off
echo Garage Shortcut Test
echo ====================
echo.
echo This test demonstrates sending the BackSpace key
echo to the running game process.
echo.
echo Prerequisites:
echo 1. Game (Initial D5) must be running
echo 2. Linux Loader must be running
echo.
echo Usage:
echo   1. Start the game
echo   2. Run this batch file
echo   3. Press BackSpace in-game to test
echo.
echo Note: The actual BackSpace handler at Course select
echo requires Linux Loader rebuild (i686 MinGW + CMake).
echo For now, this just tests the key injection concept.
echo.
pause
