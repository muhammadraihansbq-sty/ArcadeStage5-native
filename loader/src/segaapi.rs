use anyhow::Result;
use log::{debug, info};
use std::collections::HashMap;
use std::sync::{Arc, Mutex};

use crate::imports::ImportResolver;

/// SRAM size (256KB) - matches amOsinfoGetBaseBoardSramSize
const SRAM_SIZE: usize = 0x40000;

/// Sega API function signatures - matched from id5_info.txt imports
#[derive(Debug, Clone, Copy)]
pub enum SegaApiFunction {
    // Buffer management
    CreateBuffer,
    DestroyBuffer,
    UpdateBuffer,

    // Playback control
    Play,
    PlayWithSetup,
    Stop,
    Pause,
    Reset,
    Exit,

    // Position/Status
    GetPlaybackPosition,
    SetPlaybackPosition,
    GetPlaybackStatus,
    GetLastStatus,

    // Loop control
    SetLoopState,
    SetStartLoopOffset,
    SetEndLoopOffset,
    SetEndOffset,

    // Volume/Level
    SetChannelVolume,
    SetGlobalEAXProperty,
    SetIOVolume,
    SetSendLevel,
    SetSendRouting,
    SetReleaseState,

    // Synth parameters
    SetSynthParam,
    SetSynthParamMultiple,
    GetSynthParam,

    // Sample rate
    SetSampleRate,

    // User data
    SetUserData,
    GetUserData,

    // Init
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

    pub fn all() -> Vec<Self> {
        vec![
            Self::CreateBuffer,
            Self::DestroyBuffer,
            Self::UpdateBuffer,
            Self::Play,
            Self::PlayWithSetup,
            Self::Stop,
            Self::Pause,
            Self::Reset,
            Self::Exit,
            Self::GetPlaybackPosition,
            Self::SetPlaybackPosition,
            Self::GetPlaybackStatus,
            Self::GetLastStatus,
            Self::SetLoopState,
            Self::SetStartLoopOffset,
            Self::SetEndLoopOffset,
            Self::SetEndOffset,
            Self::SetChannelVolume,
            Self::SetGlobalEAXProperty,
            Self::SetIOVolume,
            Self::SetSendLevel,
            Self::SetSendRouting,
            Self::SetReleaseState,
            Self::SetSynthParam,
            Self::SetSynthParamMultiple,
            Self::GetSynthParam,
            Self::SetSampleRate,
            Self::SetUserData,
            Self::GetUserData,
            Self::Init,
        ]
    }
}

/// SEGAAPI implementation - stubs that log calls
pub struct SegaApi {
    buffers: Arc<Mutex<HashMap<u32, Vec<u8>>>>,
    next_buffer_id: Arc<Mutex<u32>>,
}

impl SegaApi {
    pub fn new() -> Self {
        Self {
            buffers: Arc::new(Mutex::new(HashMap::new())),
            next_buffer_id: Arc::new(Mutex::new(1)),
        }
    }

    pub fn register_all(&self, resolver: &mut ImportResolver) -> Result<()> {
        info!("Registering SEGAAPI functions...");

        // Register all SEGAAPI functions with the import resolver
        // so that when the game calls these function names,
        // the resolver redirects to our Rust stubs
        for func in SegaApiFunction::all() {
            let name = func.name();
            // Get the address of the corresponding _rust_SEGAAPI_* function
            let addr = match func {
                SegaApiFunction::CreateBuffer => _rust_SEGAAPI_CreateBuffer as u32,
                SegaApiFunction::DestroyBuffer => _rust_SEGAAPI_DestroyBuffer as u32,
                SegaApiFunction::UpdateBuffer => _rust_SEGAAPI_UpdateBuffer as u32,
                SegaApiFunction::Play => _rust_SEGAAPI_Play as u32,
                SegaApiFunction::PlayWithSetup => _rust_SEGAAPI_PlayWithSetup as u32,
                SegaApiFunction::Stop => _rust_SEGAAPI_Stop as u32,
                SegaApiFunction::Pause => _rust_SEGAAPI_Pause as u32,
                SegaApiFunction::Exit => _rust_SEGAAPI_Exit as u32,
                SegaApiFunction::GetPlaybackPosition => _rust_SEGAAPI_GetPlaybackPosition as u32,
                SegaApiFunction::SetPlaybackPosition => _rust_SEGAAPI_SetPlaybackPosition as u32,
                SegaApiFunction::GetPlaybackStatus => _rust_SEGAAPI_GetPlaybackStatus as u32,
                SegaApiFunction::GetLastStatus => _rust_SEGAAPI_GetLastStatus as u32,
                SegaApiFunction::SetLoopState => _rust_SEGAAPI_SetLoopState as u32,
                SegaApiFunction::SetStartLoopOffset => _rust_SEGAAPI_SetStartLoopOffset as u32,
                SegaApiFunction::SetEndLoopOffset => _rust_SEGAAPI_SetEndLoopOffset as u32,
                SegaApiFunction::SetEndOffset => _rust_SEGAAPI_SetEndOffset as u32,
                SegaApiFunction::SetChannelVolume => _rust_SEGAAPI_SetChannelVolume as u32,
                SegaApiFunction::SetGlobalEAXProperty => _rust_SEGAAPI_SetGlobalEAXProperty as u32,
                SegaApiFunction::SetIOVolume => _rust_SEGAAPI_SetIOVolume as u32,
                SegaApiFunction::SetSendLevel => _rust_SEGAAPI_SetSendLevel as u32,
                SegaApiFunction::SetSendRouting => _rust_SEGAAPI_SetSendRouting as u32,
                SegaApiFunction::SetReleaseState => _rust_SEGAAPI_SetReleaseState as u32,
                SegaApiFunction::SetSynthParam => _rust_SEGAAPI_SetSynthParam as u32,
                SegaApiFunction::SetSynthParamMultiple => _rust_SEGAAPI_SetSynthParamMultiple as u32,
                SegaApiFunction::GetSynthParam => _rust_SEGAAPI_GetSynthParam as u32,
                SegaApiFunction::SetSampleRate => _rust_SEGAAPI_SetSampleRate as u32,
                SegaApiFunction::SetUserData => _rust_SEGAAPI_SetUserData as u32,
                SegaApiFunction::GetUserData => _rust_SEGAAPI_GetUserData as u32,
                SegaApiFunction::Init => _rust_SEGAAPI_Init as u32,
                SegaApiFunction::Reset => _rust_SEGAAPI_Reset as u32,
            };
            // register_manual takes FARPROC (*mut c_void), cast the function address
            resolver.register_manual(name, addr as *mut std::ffi::c_void);
            debug!("Registered SEGAAPI {} at 0x{:08x}", name, addr);
        }

        // Register SRAM functions (these are already handled by the loader's SRAM allocation)
        // bcSramGetSize etc. are handled separately through the sram buffer in the loader

        Ok(())
    }

    // SEGAAPI function implementations (called from trampolines)
    pub fn create_buffer(&self, size: u32, flags: u32) -> u32 {
        let mut next_id = self.next_buffer_id.lock().unwrap();
        let id = *next_id;
        *next_id += 1;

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

    pub fn play(&self, buffer_id: u32, flags: u32) -> i32 {
        info!("SEGAAPI_Play(id={}, flags=0x{:x})", buffer_id, flags);
        0
    }

    pub fn play_with_setup(&self, buffer_id: u32, setup: *const (), flags: u32) -> i32 {
        info!("SEGAAPI_PlayWithSetup(id={}, flags=0x{:x})", buffer_id, flags);
        0
    }

    pub fn stop(&self, buffer_id: u32) -> i32 {
        info!("SEGAAPI_Stop(id={})", buffer_id);
        0
    }

    pub fn pause(&self, buffer_id: u32) -> i32 {
        info!("SEGAAPI_Pause(id={})", buffer_id);
        0
    }

    pub fn reset(&self) -> i32 {
        info!("SEGAAPI_Reset()");
        0
    }

    pub fn exit(&self) -> i32 {
        info!("SEGAAPI_Exit()");
        0
    }

    pub fn get_playback_position(&self, buffer_id: u32, pos: *mut u32) -> i32 {
        debug!("SEGAAPI_GetPlaybackPosition(id={})", buffer_id);
        unsafe { *pos = 0; }
        0
    }

    pub fn set_playback_position(&self, buffer_id: u32, pos: u32) -> i32 {
        info!("SEGAAPI_SetPlaybackPosition(id={}, pos={})", buffer_id, pos);
        0
    }

    pub fn get_playback_status(&self, buffer_id: u32, status: *mut u32) -> i32 {
        debug!("SEGAAPI_GetPlaybackStatus(id={})", buffer_id);
        unsafe { *status = 0; }
        0
    }

    pub fn get_last_status(&self, status: *mut u32) -> i32 {
        debug!("SEGAAPI_GetLastStatus()");
        unsafe { *status = 0; }
        0
    }

    pub fn set_loop_state(&self, buffer_id: u32, state: u32) -> i32 {
        info!("SEGAAPI_SetLoopState(id={}, state={})", buffer_id, state);
        0
    }

    pub fn set_start_loop_offset(&self, buffer_id: u32, offset: u32) -> i32 {
        info!("SEGAAPI_SetStartLoopOffset(id={}, offset={})", buffer_id, offset);
        0
    }

    pub fn set_end_loop_offset(&self, buffer_id: u32, offset: u32) -> i32 {
        info!("SEGAAPI_SetEndLoopOffset(id={}, offset={})", buffer_id, offset);
        0
    }

    pub fn set_end_offset(&self, buffer_id: u32, offset: u32) -> i32 {
        info!("SEGAAPI_SetEndOffset(id={}, offset={})", buffer_id, offset);
        0
    }

    pub fn set_channel_volume(&self, buffer_id: u32, channel: u32, volume: f32) -> i32 {
        info!("SEGAAPI_SetChannelVolume(id={}, channel={}, volume={})", buffer_id, channel, volume);
        0
    }

    pub fn set_global_eax_property(&self, property: u32, value: f32) -> i32 {
        info!("SEGAAPI_SetGlobalEAXProperty(prop={}, value={})", property, value);
        0
    }

    pub fn set_io_volume(&self, volume: f32) -> i32 {
        info!("SEGAAPI_SetIOVolume(volume={})", volume);
        0
    }

    pub fn set_send_level(&self, buffer_id: u32, send: u32, level: f32) -> i32 {
        info!("SEGAAPI_SetSendLevel(id={}, send={}, level={})", buffer_id, send, level);
        0
    }

    pub fn set_send_routing(&self, buffer_id: u32, routing: u32) -> i32 {
        info!("SEGAAPI_SetSendRouting(id={}, routing={})", buffer_id, routing);
        0
    }

    pub fn set_release_state(&self, buffer_id: u32, state: u32) -> i32 {
        info!("SEGAAPI_SetReleaseState(id={}, state={})", buffer_id, state);
        0
    }

    pub fn set_synth_param(&self, buffer_id: u32, param: u32, value: f32) -> i32 {
        info!("SEGAAPI_SetSynthParam(id={}, param={}, value={})", buffer_id, param, value);
        0
    }

    pub fn set_synth_param_multiple(&self, buffer_id: u32, params: *const (), count: u32) -> i32 {
        info!("SEGAAPI_SetSynthParamMultiple(id={}, count={})", buffer_id, count);
        0
    }

    pub fn get_synth_param(&self, buffer_id: u32, param: u32, value: *mut f32) -> i32 {
        debug!("SEGAAPI_GetSynthParam(id={}, param={})", buffer_id, param);
        unsafe { *value = 0.0; }
        0
    }

    pub fn set_sample_rate(&self, rate: u32) -> i32 {
        info!("SEGAAPI_SetSampleRate(rate={})", rate);
        0
    }

    pub fn set_user_data(&self, buffer_id: u32, key: u32, data: *const ()) -> i32 {
        info!("SEGAAPI_SetUserData(id={}, key={})", buffer_id, key);
        0
    }

    pub fn get_user_data(&self, buffer_id: u32, key: u32, data: *mut *const ()) -> i32 {
        debug!("SEGAAPI_GetUserData(id={}, key={})", buffer_id, key);
        unsafe { *data = std::ptr::null(); }
        0
    }

    pub fn init(&self) -> i32 {
        info!("SEGAAPI_Init()");
        0
    }

    // SRAM functions
    pub fn bc_sram_get_size(&self) -> u32 {
        debug!("bcSramGetSize() = {}", SRAM_SIZE);
        SRAM_SIZE as u32
    }

    pub fn bc_sram_copy_from(&self, buf: *mut u8, sram_off: u32, len: u32) -> u32 {
        debug!("bcSramCopyFrom(buf={:p}, sram_off={}, len={})", buf, sram_off, len);
        if (buf as usize) & 3 != 0 || sram_off & 3 != 0 || len & 3 != 0 {
            return 0xFFFFFFFF;
        }
        if sram_off as usize + len as usize > SRAM_SIZE {
            return 0xFFFFFFFF;
        }
        // Note: In real implementation, this would copy from actual SRAM
        // For now, just return success
        len
    }

    pub fn bc_sram_copy_to(&self, sram_off: u32, buf: *const u8, len: u32) -> u32 {
        debug!("bcSramCopyTo(sram_off={}, buf={:p}, len={})", sram_off, buf, len);
        if sram_off & 3 != 0 || (buf as usize) & 3 != 0 || len & 3 != 0 {
            return 0xFFFFFFFF;
        }
        if sram_off as usize + len as usize > SRAM_SIZE {
            return 0xFFFFFFFF;
        }
        len
    }
}

// ============================================================
// Extern "C" functions called from trampoline.asm
// These must match the EXTERN declarations in trampoline.asm
// Use #[used] to prevent LTO from stripping them (called from assembly)
// ============================================================

#[export_name = "rust_SEGAAPI_CreateBuffer"]
pub unsafe extern "C" fn _rust_SEGAAPI_CreateBuffer(size: u32, flags: u32) -> u32 {
    // This will be called from the trampoline
    // We need access to the SegaApi instance - use a global or thread-local
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().create_buffer(size, flags) }
}

#[export_name = "rust_SEGAAPI_DestroyBuffer"]
pub unsafe extern "C" fn _rust_SEGAAPI_DestroyBuffer(buffer_id: u32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().destroy_buffer(buffer_id) }
}

#[export_name = "rust_SEGAAPI_UpdateBuffer"]
pub unsafe extern "C" fn _rust_SEGAAPI_UpdateBuffer(buffer_id: u32, data: *const u8, size: u32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().update_buffer(buffer_id, data, size) }
}

#[export_name = "rust_SEGAAPI_Play"]
pub unsafe extern "C" fn _rust_SEGAAPI_Play(buffer_id: u32, flags: u32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().play(buffer_id, flags) }
}

#[export_name = "rust_SEGAAPI_PlayWithSetup"]
pub unsafe extern "C" fn _rust_SEGAAPI_PlayWithSetup(buffer_id: u32, setup: *const (), flags: u32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().play_with_setup(buffer_id, setup, flags) }
}

#[export_name = "rust_SEGAAPI_Stop"]
pub unsafe extern "C" fn _rust_SEGAAPI_Stop(buffer_id: u32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().stop(buffer_id) }
}

#[export_name = "rust_SEGAAPI_Pause"]
pub unsafe extern "C" fn _rust_SEGAAPI_Pause(buffer_id: u32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().pause(buffer_id) }
}

#[export_name = "rust_SEGAAPI_Reset"]
pub unsafe extern "C" fn _rust_SEGAAPI_Reset() -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().reset() }
}

#[export_name = "rust_SEGAAPI_Exit"]
pub unsafe extern "C" fn _rust_SEGAAPI_Exit() -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().exit() }
}

#[export_name = "rust_SEGAAPI_GetPlaybackPosition"]
pub unsafe extern "C" fn _rust_SEGAAPI_GetPlaybackPosition(buffer_id: u32, pos: *mut u32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().get_playback_position(buffer_id, pos) }
}

#[export_name = "rust_SEGAAPI_SetPlaybackPosition"]
pub unsafe extern "C" fn _rust_SEGAAPI_SetPlaybackPosition(buffer_id: u32, pos: u32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().set_playback_position(buffer_id, pos) }
}

#[export_name = "rust_SEGAAPI_GetPlaybackStatus"]
pub unsafe extern "C" fn _rust_SEGAAPI_GetPlaybackStatus(buffer_id: u32, status: *mut u32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().get_playback_status(buffer_id, status) }
}

#[export_name = "rust_SEGAAPI_GetLastStatus"]
pub unsafe extern "C" fn _rust_SEGAAPI_GetLastStatus(status: *mut u32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().get_last_status(status) }
}

#[export_name = "rust_SEGAAPI_SetLoopState"]
pub unsafe extern "C" fn _rust_SEGAAPI_SetLoopState(buffer_id: u32, state: u32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().set_loop_state(buffer_id, state) }
}

#[export_name = "rust_SEGAAPI_SetStartLoopOffset"]
pub unsafe extern "C" fn _rust_SEGAAPI_SetStartLoopOffset(buffer_id: u32, offset: u32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().set_start_loop_offset(buffer_id, offset) }
}

#[export_name = "rust_SEGAAPI_SetEndLoopOffset"]
pub unsafe extern "C" fn _rust_SEGAAPI_SetEndLoopOffset(buffer_id: u32, offset: u32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().set_end_loop_offset(buffer_id, offset) }
}

#[export_name = "rust_SEGAAPI_SetEndOffset"]
pub unsafe extern "C" fn _rust_SEGAAPI_SetEndOffset(buffer_id: u32, offset: u32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().set_end_offset(buffer_id, offset) }
}

#[export_name = "rust_SEGAAPI_SetChannelVolume"]
pub unsafe extern "C" fn _rust_SEGAAPI_SetChannelVolume(buffer_id: u32, channel: u32, volume: f32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().set_channel_volume(buffer_id, channel, volume) }
}

#[export_name = "rust_SEGAAPI_SetGlobalEAXProperty"]
pub unsafe extern "C" fn _rust_SEGAAPI_SetGlobalEAXProperty(property: u32, value: f32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().set_global_eax_property(property, value) }
}

#[export_name = "rust_SEGAAPI_SetIOVolume"]
pub unsafe extern "C" fn _rust_SEGAAPI_SetIOVolume(volume: f32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().set_io_volume(volume) }
}

#[export_name = "rust_SEGAAPI_SetSendLevel"]
pub unsafe extern "C" fn _rust_SEGAAPI_SetSendLevel(buffer_id: u32, send: u32, level: f32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().set_send_level(buffer_id, send, level) }
}

#[export_name = "rust_SEGAAPI_SetSendRouting"]
pub unsafe extern "C" fn _rust_SEGAAPI_SetSendRouting(buffer_id: u32, routing: u32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().set_send_routing(buffer_id, routing) }
}

#[export_name = "rust_SEGAAPI_SetReleaseState"]
pub unsafe extern "C" fn _rust_SEGAAPI_SetReleaseState(buffer_id: u32, state: u32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().set_release_state(buffer_id, state) }
}

#[export_name = "rust_SEGAAPI_SetSynthParam"]
pub unsafe extern "C" fn _rust_SEGAAPI_SetSynthParam(buffer_id: u32, param: u32, value: f32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().set_synth_param(buffer_id, param, value) }
}

#[export_name = "rust_SEGAAPI_SetSynthParamMultiple"]
pub unsafe extern "C" fn _rust_SEGAAPI_SetSynthParamMultiple(buffer_id: u32, params: *const (), count: u32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().set_synth_param_multiple(buffer_id, params, count) }
}

#[export_name = "rust_SEGAAPI_GetSynthParam"]
pub unsafe extern "C" fn _rust_SEGAAPI_GetSynthParam(buffer_id: u32, param: u32, value: *mut f32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().get_synth_param(buffer_id, param, value) }
}

#[export_name = "rust_SEGAAPI_SetSampleRate"]
pub unsafe extern "C" fn _rust_SEGAAPI_SetSampleRate(rate: u32) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().set_sample_rate(rate) }
}

#[export_name = "rust_SEGAAPI_SetUserData"]
pub unsafe extern "C" fn _rust_SEGAAPI_SetUserData(buffer_id: u32, key: u32, data: *const ()) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().set_user_data(buffer_id, key, data) }
}

#[export_name = "rust_SEGAAPI_GetUserData"]
pub unsafe extern "C" fn _rust_SEGAAPI_GetUserData(buffer_id: u32, key: u32, data: *mut *const ()) -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().get_user_data(buffer_id, key, data) }
}

#[export_name = "rust_SEGAAPI_Init"]
pub unsafe extern "C" fn _rust_SEGAAPI_Init() -> i32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().init() }
}

#[export_name = "rust_bcSramGetSize"]
pub unsafe extern "C" fn _rust_bcSramGetSize() -> u32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().bc_sram_get_size() }
}

#[export_name = "rust_bcSramCopyFrom"]
pub unsafe extern "C" fn _rust_bcSramCopyFrom(buf: *mut u8, sram_off: u32, len: u32) -> u32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().bc_sram_copy_from(buf, sram_off, len) }
}

#[export_name = "rust_bcSramCopyTo"]
pub unsafe extern "C" fn _rust_bcSramCopyTo(sram_off: u32, buf: *const u8, len: u32) -> u32 {
    unsafe { SEGA_API_INSTANCE.as_ref().unwrap().bc_sram_copy_to(sram_off, buf, len) }
}

// Global SEGA API instance (initialized by loader)
static mut SEGA_API_INSTANCE: Option<SegaApi> = None;

pub fn set_sega_api_instance(api: SegaApi) {
    unsafe { SEGA_API_INSTANCE = Some(api); }
}

pub fn get_sega_api_instance() -> Option<&'static SegaApi> {
    unsafe { SEGA_API_INSTANCE.as_ref() }
}

