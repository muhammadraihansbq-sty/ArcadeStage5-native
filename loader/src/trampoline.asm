; Trampolines for 32-bit ELF -> 64-bit Rust calls
; This file is assembled as 32-bit COFF and linked into the Rust binary
; Uses stdcall calling convention (callee cleans stack, decorated names _name@N)
; Our Rust functions are extern "C" (cdecl on 32-bit Windows) without @N suffix
; Trampolines adapt: _SEGAAPI_Func@N -> _rust_SEGAAPI_Func (cdecl)

BITS 32

; ============================================================
; For COFF, we need to export decorated names properly
; Use section .text and global with proper names
; ============================================================

SECTION .text

; 0 args
global _SEGAAPI_Init@0
_SEGAAPI_Init@0:
    jmp _rust_SEGAAPI_Init

global _SEGAAPI_Exit@0
_SEGAAPI_Exit@0:
    jmp _rust_SEGAAPI_Exit

global _SEGAAPI_Reset@0
_SEGAAPI_Reset@0:
    jmp _rust_SEGAAPI_Reset

; 1 arg (4 bytes) - actually 2 args = 8 bytes
global _SEGAAPI_CreateBuffer@8
_SEGAAPI_CreateBuffer@8:
    jmp _rust_SEGAAPI_CreateBuffer

global _SEGAAPI_DestroyBuffer@4
_SEGAAPI_DestroyBuffer@4:
    jmp _rust_SEGAAPI_DestroyBuffer

global _SEGAAPI_Play@8
_SEGAAPI_Play@8:
    jmp _rust_SEGAAPI_Play

global _SEGAAPI_Stop@4
_SEGAAPI_Stop@4:
    jmp _rust_SEGAAPI_Stop

global _SEGAAPI_Pause@4
_SEGAAPI_Pause@4:
    jmp _rust_SEGAAPI_Pause

global _SEGAAPI_GetPlaybackStatus@8
_SEGAAPI_GetPlaybackStatus@8:
    jmp _rust_SEGAAPI_GetPlaybackStatus

global _SEGAAPI_GetLastStatus@4
_SEGAAPI_GetLastStatus@4:
    jmp _rust_SEGAAPI_GetLastStatus

global _SEGAAPI_SetLoopState@8
_SEGAAPI_SetLoopState@8:
    jmp _rust_SEGAAPI_SetLoopState

global _SEGAAPI_SetStartLoopOffset@8
_SEGAAPI_SetStartLoopOffset@8:
    jmp _rust_SEGAAPI_SetStartLoopOffset

global _SEGAAPI_SetEndLoopOffset@8
_SEGAAPI_SetEndLoopOffset@8:
    jmp _rust_SEGAAPI_SetEndLoopOffset

global _SEGAAPI_SetEndOffset@8
_SEGAAPI_SetEndOffset@8:
    jmp _rust_SEGAAPI_SetEndOffset

global _SEGAAPI_SetIOVolume@4
_SEGAAPI_SetIOVolume@4:
    jmp _rust_SEGAAPI_SetIOVolume

global _SEGAAPI_SetSampleRate@4
_SEGAAPI_SetSampleRate@4:
    jmp _rust_SEGAAPI_SetSampleRate

; 3 args = 12 bytes
global _SEGAAPI_UpdateBuffer@12
_SEGAAPI_UpdateBuffer@12:
    jmp _rust_SEGAAPI_UpdateBuffer

global _SEGAAPI_PlayWithSetup@12
_SEGAAPI_PlayWithSetup@12:
    jmp _rust_SEGAAPI_PlayWithSetup

; 2 args (8 bytes)
global _SEGAAPI_GetPlaybackPosition@8
_SEGAAPI_GetPlaybackPosition@8:
    jmp _rust_SEGAAPI_GetPlaybackPosition

global _SEGAAPI_SetPlaybackPosition@8
_SEGAAPI_SetPlaybackPosition@8:
    jmp _rust_SEGAAPI_SetPlaybackPosition

global _SEGAAPI_SetChannelVolume@12
_SEGAAPI_SetChannelVolume@12:
    jmp _rust_SEGAAPI_SetChannelVolume

global _SEGAAPI_SetSendLevel@12
_SEGAAPI_SetSendLevel@12:
    jmp _rust_SEGAAPI_SetSendLevel

global _SEGAAPI_SetSendRouting@8
_SEGAAPI_SetSendRouting@8:
    jmp _rust_SEGAAPI_SetSendRouting

global _SEGAAPI_SetReleaseState@8
_SEGAAPI_SetReleaseState@8:
    jmp _rust_SEGAAPI_SetReleaseState

global _SEGAAPI_SetSynthParam@12
_SEGAAPI_SetSynthParam@12:
    jmp _rust_SEGAAPI_SetSynthParam

global _SEGAAPI_GetSynthParam@12
_SEGAAPI_GetSynthParam@12:
    jmp _rust_SEGAAPI_GetSynthParam

global _SEGAAPI_SetUserData@12
_SEGAAPI_SetUserData@12:
    jmp _rust_SEGAAPI_SetUserData

global _SEGAAPI_GetUserData@12
_SEGAAPI_GetUserData@12:
    jmp _rust_SEGAAPI_GetUserData

; 3 args (12 bytes)
global _SEGAAPI_SetGlobalEAXProperty@8
_SEGAAPI_SetGlobalEAXProperty@8:
    jmp _rust_SEGAAPI_SetGlobalEAXProperty

global _SEGAAPI_SetSynthParamMultiple@12
_SEGAAPI_SetSynthParamMultiple@12:
    jmp _rust_SEGAAPI_SetSynthParamMultiple

; ============================================================
; SRAM Function Trampolines
; ============================================================

global _bcSramGetSize@0
_bcSramGetSize@0:
    jmp _rust_bcSramGetSize

global _bcSramCopyFrom@12
_bcSramCopyFrom@12:
    jmp _rust_bcSramCopyFrom

global _bcSramCopyTo@12
_bcSramCopyTo@12:
    jmp _rust_bcSramCopyTo

; ============================================================
; Export Rust function symbols (these must be defined in Rust with #[no_mangle])
; ============================================================

EXTERN _rust_SEGAAPI_CreateBuffer
EXTERN _rust_SEGAAPI_DestroyBuffer
EXTERN _rust_SEGAAPI_UpdateBuffer
EXTERN _rust_SEGAAPI_Play
EXTERN _rust_SEGAAPI_PlayWithSetup
EXTERN _rust_SEGAAPI_Stop
EXTERN _rust_SEGAAPI_Pause
EXTERN _rust_SEGAAPI_Reset
EXTERN _rust_SEGAAPI_Exit
EXTERN _rust_SEGAAPI_GetPlaybackPosition
EXTERN _rust_SEGAAPI_SetPlaybackPosition
EXTERN _rust_SEGAAPI_GetPlaybackStatus
EXTERN _rust_SEGAAPI_GetLastStatus
EXTERN _rust_SEGAAPI_SetLoopState
EXTERN _rust_SEGAAPI_SetStartLoopOffset
EXTERN _rust_SEGAAPI_SetEndLoopOffset
EXTERN _rust_SEGAAPI_SetEndOffset
EXTERN _rust_SEGAAPI_SetChannelVolume
EXTERN _rust_SEGAAPI_SetGlobalEAXProperty
EXTERN _rust_SEGAAPI_SetIOVolume
EXTERN _rust_SEGAAPI_SetSendLevel
EXTERN _rust_SEGAAPI_SetSendRouting
EXTERN _rust_SEGAAPI_SetReleaseState
EXTERN _rust_SEGAAPI_SetSynthParam
EXTERN _rust_SEGAAPI_SetSynthParamMultiple
EXTERN _rust_SEGAAPI_GetSynthParam
EXTERN _rust_SEGAAPI_SetSampleRate
EXTERN _rust_SEGAAPI_SetUserData
EXTERN _rust_SEGAAPI_GetUserData
EXTERN _rust_SEGAAPI_Init

EXTERN _rust_bcSramGetSize
EXTERN _rust_bcSramCopyFrom
EXTERN _rust_bcSramCopyTo