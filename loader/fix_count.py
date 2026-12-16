with open('F:/InitialD5-Port/loader/src/main.rs', 'r') as f:
    content = f.read()

# Fix 1: Replace the stub_addrs array with exactly 25 elements (removed SetSampleRate)
old_addrs = """    let stub_addrs: [usize; 25] = [
        stub_CreateBuffer,
        stub_DestroyBuffer,
        stub_UpdateBuffer,
        stub_Play,
        stub_PlayWithSetup,
        stub_Stop,
        stub_Pause,
        stub_Exit,
        stub_GetPlaybackPosition,
        stub_SetPlaybackPosition,
        stub_GetPlaybackStatus,
        stub_GetLastStatus,
        stub_SetLoopState,
        stub_SetStartLoopOffset,
        stub_SetEndLoopOffset,
        stub_SetEndOffset,
        stub_SetChannelVolume,
        stub_SetGlobalEAXProperty,
        stub_SetIOVolume,
        stub_SetSendLevel,
        stub_SetSendRouting,
        stub_SetReleaseState,
        stub_SetSynthParam,
        stub_SetSynthParamMultiple,
        stub_GetSynthParam,
        stub_SetSampleRate,
    ];"""

new_addrs = """    let stub_addrs: [usize; 25] = [
        stub_CreateBuffer,
        stub_DestroyBuffer,
        stub_UpdateBuffer,
        stub_Play,
        stub_PlayWithSetup,
        stub_Stop,
        stub_Pause,
        stub_Exit,
        stub_GetPlaybackPosition,
        stub_SetPlaybackPosition,
        stub_GetPlaybackStatus,
        stub_GetLastStatus,
        stub_SetLoopState,
        stub_SetStartLoopOffset,
        stub_SetEndLoopOffset,
        stub_SetEndOffset,
        stub_SetChannelVolume,
        stub_SetGlobalEAXProperty,
        stub_SetIOVolume,
        stub_SetSendLevel,
        stub_SetSendRouting,
        stub_SetReleaseState,
        stub_SetSynthParam,
        stub_SetSynthParamMultiple,
        stub_GetSynthParam,
    ];"""

content = content.replace(old_addrs, new_addrs)

# Fix 2: Replace func_names to match (removed SetSampleRate)
old_names = """    let func_names = [
        "CreateBuffer", "DestroyBuffer", "UpdateBuffer", "Play", "PlayWithSetup",
        "Stop", "Pause", "Exit", "GetPlaybackPosition", "SetPlaybackPosition",
        "GetPlaybackStatus", "GetLastStatus", "SetLoopState", "SetStartLoopOffset",
        "SetEndLoopOffset", "SetEndOffset", "SetChannelVolume", "SetGlobalEAXProperty",
        "SetIOVolume", "SetSendLevel", "SetSendRouting", "SetReleaseState",
        "SetSynthParam", "SetSynthParamMultiple", "GetSynthParam", "SetSampleRate",
    ];"""

new_names = """    let func_names = [
        "CreateBuffer", "DestroyBuffer", "UpdateBuffer", "Play", "PlayWithSetup",
        "Stop", "Pause", "Exit", "GetPlaybackPosition", "SetPlaybackPosition",
        "GetPlaybackStatus", "GetLastStatus", "SetLoopState", "SetStartLoopOffset",
        "SetEndLoopOffset", "SetEndOffset", "SetChannelVolume", "SetGlobalEAXProperty",
        "SetIOVolume", "SetSendLevel", "SetSendRouting", "SetReleaseState",
        "SetSynthParam", "SetSynthParamMultiple", "GetSynthParam",
    ];"""

content = content.replace(old_names, new_names)

with open('F:/InitialD5-Port/loader/src/main.rs', 'w') as f:
    f.write(content)
print('Fixed 25-element array and func_names')