//! Stub libsegaapi.dll that forwards SEGAAPI function calls to Rust implementations.
//! 
//! Build with: cargo build --release --manifest-path F:\InitialD5-Port\segaapi-dll\Cargo.toml
//! 
//! Place the resulting segaapi-dll.exe as libsegaapi.dll in the game directory.
//! When the game imports these functions from libsegaapi.dll, they will forward
//! to the Rust implementations in the loader, enabling the game to progress
//! past the entry point.

#![allow(unused)]

use std::sync::{Arc, Mutex};
use std::cell::Cell;

// === SegaApi struct and implementation (copied from loader) ===

const SRAM_SIZE: usize = 0x40000;

#[derive(Debug, Clone, Copy)]
#[allow(dead_code)]
pub enum SegaApiFunction {
    CreateBuffer,
    DestroyBuffer,
    UpdateBuffer,
    Play,
    PlayWithSetup,
    Stop,
    Pause,
    Reset,
    Exit,
    GetPlaybackPosition,
    SetPlaybackPosition,
    GetPlaybackStatus,
    GetLastStatus,
    SetLoopState,
    SetStartLoopOffset,
    SetEndLoopOffset,
    SetEndOffset,
    SetChannelVolume,
    SetGlobalEAXProperty,
    SetIOVolume,
    SetSendLevel,
    SetSendRouting,
    SetReleaseState,
    SetSynthParam,
    SetSynthParamMultiple,
    GetSynthParam,
    SetSampleRate,
    SetUserData,
    GetUserData,
    Init,
}

impl SegaApiFunction {
    pub fn name(&self) -> &'static str {
        match self {
            Self::CreateBuffer => "SEGAAPI_CreateBuffer",
            Self::DestroyBuffer => "SEGAAPI_DestroyBuffer",
            Self::UpdateBuffer => "SEGAAPI_UpdateBuffer",
            Self::Play => "SEGAAPI_Play",
            Self::PlayWithSetup => "SEGAAPI_PlayWithSetup",
            Self::Stop => "SEGAAPI_Stop",
            Self::Pause => "SEGAAPI_Pause",
            Self::Reset => "SEGAAPI_Reset",
            Self::Exit => "SEGAAPI_Exit",
            Self::GetPlaybackPosition => "SEGAAPI_GetPlaybackPosition",
            Self::SetPlaybackPosition => "SEGAAPI_SetPlaybackPosition",
            Self::GetPlaybackStatus => "SEGAAPI_GetPlaybackStatus",
            Self::GetLastStatus => "SEGAAPI_GetLastStatus",
            Self::SetLoopState => "SEGAAPI_SetLoopState",
            Self::SetStartLoopOffset => "SEGAAPI_SetStartLoopOffset",
            Self::SetEndLoopOffset => "SEGAAPI_SetEndLoopOffset",
            Self::SetEndOffset => "SEGAAPI_SetEndOffset",
            Self::SetChannelVolume => "SEGAAPI_SetChannelVolume",
            Self::SetGlobalEAXProperty => "SEGAAPI_SetGlobalEAXProperty",
            Self::SetIOVolume => "SEGAAPI_SetIOVolume",
            Self::SetSendLevel => "SEGAAPI_SetSendLevel",
            Self::SetSendRouting => "SEGAAPI_SetSendRouting",
            Self::SetReleaseState => "SEGAAPI_SetReleaseState",
            Self::SetSynthParam => "SEGAAPI_SetSynthParam",
            Self::SetSynthParamMultiple => "SEGAAPI_SetSynthParamMultiple",
            Self::GetSynthParam => "SEGAAPI_GetSynthParam",
            Self::SetSampleRate => "SEGAAPI_SetSampleRate",
            Self::SetUserData => "SEGAAPI_SetUserData",
            Self::GetUserData => "SEGAAPI_GetUserData",
            Self::Init => "SEGAAPI_Init",
        }
    }
}

/// SEGAAPI implementation - same as in loader
pub struct SegaApi {
    buffers: Arc<Mutex<std::collections::HashMap<u32, Vec<u8>>>>,
    next_buffer_id: Arc<Cell<u32>>,
}

impl SegaApi {
    pub fn new() -> Self {
        Self {
            buffers: Arc::new(Mutex::new(std::collections::HashMap::new())),
            next_buffer_id: Arc::new(Cell::new(1)),
        }
    }

    // Buffer management
    pub fn create_buffer(&self, size: u32, flags: u32) -> u32 {
        let id = self.next_buffer_id.get();
        self.next_buffer_id.set(id + 1);
        let mut buffers = self.buffers.lock().unwrap();
        buffers.insert(id, vec![0u8; size as usize]);
        id
    }

    pub fn destroy_buffer(&self, buffer_id: u32) -> i32 {
        let mut buffers = self.buffers.lock().unwrap();
        buffers.remove(&buffer_id);
        0
    }

    pub fn update_buffer(&self, buffer_id: u32, data: *const u8, size: u32) -> i32 {
        let mut buffers = self.buffers.lock().unwrap();
        if let Some(buf) = buffers.get_mut(&buffer_id) {
            let copy_size = (size as usize).min(buf.len());
            unsafe {
                std::ptr::copy_nonoverlapping(data, buf.as_mut_ptr(), copy_size);
            }
        }
        0
    }

    // Playback control
    pub fn play(&self, buffer_id: u32, flags: u32) -> i32 {
        0
    }

    pub fn play_with_setup(&self, buffer_id: u32, setup: *const (), flags: u32) -> i32 {
        0
    }

    pub fn stop(&self, buffer_id: u32) -> i32 {
        0
    }

    pub fn pause(&self, buffer_id: u32) -> i32 {
        0
    }

    pub fn reset(&self) -> i32 {
        0
    }

    pub fn exit(&self) -> i32 {
        0
    }

    // Position/Status
    pub fn get_playback_position(&self, buffer_id: u32, pos: *mut u32) -> i32 {
        unsafe { *pos = 0; }
        0
    }

    pub fn set_playback_position(&self, buffer_id: u32, pos: u32) -> i32 {
        0
    }

    pub fn get_playback_status(&self, buffer_id: u32, status: *mut u32) -> i32 {
        unsafe { *status = 0; }
        0
    }

    pub fn get_last_status(&self, status: *mut u32) -> i32 {
        unsafe { *status = 0; }
        0
    }

    // Loop control
    pub fn set_loop_state(&self, buffer_id: u32, state: u32) -> i32 {
        0
    }

    pub fn set_start_loop_offset(&self, buffer_id: u32, offset: u32) -> i32 {
        0
    }

    pub fn set_end_loop_offset(&self, buffer_id: u32, offset: u32) -> i32 {
        0
    }

    pub fn set_end_offset(&self, buffer_id: u32, offset: u32) -> i32 {
        0
    }

    // Volume/Level
    pub fn set_channel_volume(&self, buffer_id: u32, channel: u32, volume: f32) -> i32 {
        0
    }

    pub fn set_global_eax_property(&self, property: u32, value: f32) -> i32 {
        0
    }

    pub fn set_io_volume(&self, volume: f32) -> i32 {
        0
    }

    pub fn set_send_level(&self, buffer_id: u32, send: u32, level: f32) -> i32 {
        0
    }

    pub fn set_send_routing(&self, buffer_id: u32, routing: u32) -> i32 {
        0
    }

    pub fn set_release_state(&self, buffer_id: u32, state: u32) -> i32 {
        0
    }

    // Synth parameters
    pub fn set_synth_param(&self, buffer_id: u32, param: u32, value: f32) -> i32 {
        0
    }

    pub fn set_synth_param_multiple(&self, buffer_id: u32, params: *const (), count: u32) -> i32 {
        0
    }

    pub fn get_synth_param(&self, buffer_id: u32, param: u32, value: *mut f32) -> i32 {
        unsafe { *value = 0.0; }
        0
    }

    // Sample rate
    pub fn set_sample_rate(&self, rate: u32) -> i32 {
        0
    }

    // User data
    pub fn set_user_data(&self, buffer_id: u32, key: u32, data: *const ()) -> i32 {
        0
    }

    pub fn get_user_data(&self, buffer_id: u32, key: u32, data: *mut *const ()) -> i32 {
        unsafe { *data = std::ptr::null(); }
        0
    }

    // Init
    pub fn init(&self) -> i32 {
        0
    }

    // SRAM functions (same as loader)
    pub fn bc_sram_get_size(&self) -> u32 {
        SRAM_SIZE as u32
    }

    pub fn bc_sram_copy_from(&self, buf: *mut u8, sram_off: u32, len: u32) -> u32 {
        if (buf as usize) & 3 != 0 || sram_off & 3 != 0 || len & 3 != 0 {
            return 0xFFFFFFFF;
        }
        if sram_off as usize + len as usize > SRAM_SIZE {
            return 0xFFFFFFFF;
        }
        len
    }

    pub fn bc_sram_copy_to(&self, sram_off: u32, buf: *const u8, len: u32) -> u32 {
        if sram_off & 3 != 0 || (buf as usize) & 3 != 0 || len & 3 != 0 {
            return 0xFFFFFFFF;
        }
        if sram_off as usize + len as usize > SRAM_SIZE {
            return 0xFFFFFFFF;
        }
        len
    }
}

// === Global instance (same pattern as loader) ===

static mut SEGA_API_INSTANCE: Option<SegaApi> = None;

pub fn set_sega_api_instance(api: SegaApi) {
    unsafe {
        SEGA_API_INSTANCE = Some(api);
    }
}

pub fn get_sega_api_instance() -> Option<&'static SegaApi> {
    unsafe { SEGA_API_INSTANCE.as_ref() }
}

// === Exported SEGAAPI functions (25 functions) ===

/// Buffer management - CreateBuffer
#[no_mangle]
pub extern "system" fn SEGAAPI_CreateBuffer(size: u32, flags: u32) -> u32 {
    if let Some(api) = get_sega_api_instance() {
        api.create_buffer(size, flags)
    } else {
        0
    }
}

/// Buffer management - DestroyBuffer
#[no_mangle]
pub extern "system" fn SEGAAPI_DestroyBuffer(buffer_id: u32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.destroy_buffer(buffer_id)
    } else {
        0
    }
}

/// Buffer management - UpdateBuffer
#[no_mangle]
pub extern "system" fn SEGAAPI_UpdateBuffer(buffer_id: u32, data: *const u8, size: u32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.update_buffer(buffer_id, data, size)
    } else {
        0
    }
}

/// Playback control - Play
#[no_mangle]
pub extern "system" fn SEGAAPI_Play(buffer_id: u32, flags: u32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.play(buffer_id, flags)
    } else {
        0
    }
}

/// Playback control - PlayWithSetup
#[no_mangle]
pub extern "system" fn SEGAAPI_PlayWithSetup(buffer_id: u32, setup: *const (), flags: u32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.play_with_setup(buffer_id, setup, flags)
    } else {
        0
    }
}

/// Playback control - Stop
#[no_mangle]
pub extern "system" fn SEGAAPI_Stop(buffer_id: u32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.stop(buffer_id)
    } else {
        0
    }
}

/// Playback control - Pause
#[no_mangle]
pub extern "system" fn SEGAAPI_Pause(buffer_id: u32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.pause(buffer_id)
    } else {
        0
    }
}

/// Reset
#[no_mangle]
pub extern "system" fn SEGAAPI_Reset() -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.reset()
    } else {
        0
    }
}

/// Exit
#[no_mangle]
pub extern "system" fn SEGAAPI_Exit() -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.exit()
    } else {
        0
    }
}

/// Position/Status - GetPlaybackPosition
#[no_mangle]
pub extern "system" fn SEGAAPI_GetPlaybackPosition(buffer_id: u32, pos: *mut u32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.get_playback_position(buffer_id, pos)
    } else {
        0
    }
}

/// Position/Status - SetPlaybackPosition
#[no_mangle]
pub extern "system" fn SEGAAPI_SetPlaybackPosition(buffer_id: u32, pos: u32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.set_playback_position(buffer_id, pos)
    } else {
        0
    }
}

/// Position/Status - GetPlaybackStatus
#[no_mangle]
pub extern "system" fn SEGAAPI_GetPlaybackStatus(buffer_id: u32, status: *mut u32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.get_playback_status(buffer_id, status)
    } else {
        0
    }
}

/// Position/Status - GetLastStatus
#[no_mangle]
pub extern "system" fn SEGAAPI_GetLastStatus(status: *mut u32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.get_last_status(status)
    } else {
        0
    }
}

/// Loop control - SetLoopState
#[no_mangle]
pub extern "system" fn SEGAAPI_SetLoopState(buffer_id: u32, state: u32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.set_loop_state(buffer_id, state)
    } else {
        0
    }
}

/// Loop control - SetStartLoopOffset
#[no_mangle]
pub extern "system" fn SEGAAPI_SetStartLoopOffset(buffer_id: u32, offset: u32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.set_start_loop_offset(buffer_id, offset)
    } else {
        0
    }
}

/// Loop control - SetEndLoopOffset
#[no_mangle]
pub extern "system" fn SEGAAPI_SetEndLoopOffset(buffer_id: u32, offset: u32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.set_end_loop_offset(buffer_id, offset)
    } else {
        0
    }
}

/// Loop control - SetEndOffset
#[no_mangle]
pub extern "system" fn SEGAAPI_SetEndOffset(buffer_id: u32, offset: u32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.set_end_offset(buffer_id, offset)
    } else {
        0
    }
}

/// Volume/Level - SetChannelVolume
#[no_mangle]
pub extern "system" fn SEGAAPI_SetChannelVolume(buffer_id: u32, channel: u32, volume: f32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.set_channel_volume(buffer_id, channel, volume)
    } else {
        0
    }
}

/// EAX - SetGlobalEAXProperty
#[no_mangle]
pub extern "system" fn SEGAAPI_SetGlobalEAXProperty(property: u32, value: f32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.set_global_eax_property(property, value)
    } else {
        0
    }
}

/// Volume - SetIOVolume
#[no_mangle]
pub extern "system" fn SEGAAPI_SetIOVolume(volume: f32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.set_io_volume(volume)
    } else {
        0
    }
}

/// Level - SetSendLevel
#[no_mangle]
pub extern "system" fn SEGAAPI_SetSendLevel(buffer_id: u32, send: u32, level: f32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.set_send_level(buffer_id, send, level)
    } else {
        0
    }
}

/// Level - SetSendRouting
#[no_mangle]
pub extern "system" fn SEGAAPI_SetSendRouting(buffer_id: u32, routing: u32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.set_send_routing(buffer_id, routing)
    } else {
        0
    }
}

/// Release state - SetReleaseState
#[no_mangle]
pub extern "system" fn SEGAAPI_SetReleaseState(buffer_id: u32, state: u32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.set_release_state(buffer_id, state)
    } else {
        0
    }
}

/// Synth parameters - SetSynthParam
#[no_mangle]
pub extern "system" fn SEGAAPI_SetSynthParam(buffer_id: u32, param: u32, value: f32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.set_synth_param(buffer_id, param, value)
    } else {
        0
    }
}

/// Synth parameters - SetSynthParamMultiple
#[no_mangle]
pub extern "system" fn SEGAAPI_SetSynthParamMultiple(buffer_id: u32, params: *const (), count: u32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.set_synth_param_multiple(buffer_id, params, count)
    } else {
        0
    }
}

/// Synth parameters - GetSynthParam
#[no_mangle]
pub extern "system" fn SEGAAPI_GetSynthParam(buffer_id: u32, param: u32, value: *mut f32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.get_synth_param(buffer_id, param, value)
    } else {
        0
    }
}

/// Sample rate - SetSampleRate
#[no_mangle]
pub extern "system" fn SEGAAPI_SetSampleRate(rate: u32) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.set_sample_rate(rate)
    } else {
        0
    }
}

/// User data - SetUserData
#[no_mangle]
pub extern "system" fn SEGAAPI_SetUserData(buffer_id: u32, key: u32, data: *const ()) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.set_user_data(buffer_id, key, data)
    } else {
        0
    }
}

/// User data - GetUserData
#[no_mangle]
pub extern "system" fn SEGAAPI_GetUserData(buffer_id: u32, key: u32, data: *mut *const ()) -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.get_user_data(buffer_id, key, data)
    } else {
        0
    }
}

/// Init
#[no_mangle]
pub extern "system" fn SEGAAPI_Init() -> i32 {
    if let Some(api) = get_sega_api_instance() {
        api.init()
    } else {
        0
    }
}

// DLL entry point - called by loader to set the instance
#[no_mangle]
pub extern "system" fn SEGAAPI_set_instance(api: SegaApi) {
    set_sega_api_instance(api);
}