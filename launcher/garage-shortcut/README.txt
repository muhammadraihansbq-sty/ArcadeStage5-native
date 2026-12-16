Garage Shortcut - Initial D5 PC Port
===================================

STATUS: LAUNCHER-SIDE ONLY
--------------------------
The actual in-game BackSpace/Service key handling requires
a Linux Loader rebuild (needs i686 MinGW + CMake).

This folder contains launcher-side resources for the garage shortcut feature.

CONTENTS:
---------
- game_step.ps1  : Probe/resume harness for sending keys to game
- controls.ini   : Current keyboard bindings (includes BackSpace)
- this README    : You are here

WHAT THIS PROVIDES:
-------------------
1. game_step.ps1  : Can resume game process and send key events
   Usage: .\game_step.ps1 -action step -keys "KEY_Backspace" -waitms 500
   
2. controls.ini   : Current friendly key layout
   BackSpace mapped as P1_Service in Common section

WHAT STILL NEEDS LOADER REBUILD:
-------------------------------
To make BackSpace/Service actually navigate from Course select
back to the car upgrade menu, the Linux Loader (linuxloader.exe)
must be rebuilt with:

1. i686 MinGW compiler
2. CMake build system
3. Add back key handler in menu state machine for Course select

CODE CHANGES NEEDED IN LINUX LOADER:
-------------------------------------
(See linuxloader source code for exact locations)

The Course select menu state needs a back key handler that:
- Traps KEY_Backspace or KEY_Service when at Course select
- Returns to the previous menu (car upgrade/tuning menu)
- Falls through to default behavior in other menu states

ONCE REBUILT:
------------
After rebuilding linuxloader.exe with the back key handler:
1. Replace linuxloader.exe in the port folder
2. The game will respond to BackSpace/Service at Course select
3. Pressing BackSpace will return to car upgrade menu
4. Verify with: .\game_step.ps1 -action step -keys "KEY_Backspace"

FOR FULL DETAILS:
---------------
See: temp/game_step.ps1, launcher/launcher.py
     controls.ini linuxloader/
     README_PORT.md - Controls section

===================================