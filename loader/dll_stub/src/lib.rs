// SEGAAPI Function Stub DLL for Initial D 5 Windows Port
// This DLL exports SEGAAPI functions that redirect calls to Rust stubs.
// Since the original libsegaapi.dll doesn't have a traditional import table,
// this stub DLL provides the functions directly.

use anyhow::Result;
use std::sync::atomic::{AtomicU32, Ordering};

// Track call counts for each function
static CREATE_BUFFER_CALLS: AtomicU32 = AtomicU32::new(0);
static DESTROY_BUFFER_CALLS: AtomicU32 = AtomicU32::new(0);
static UPDATE_BUFFER_CALLS: AtomicU32 = AtomicU32::new(0);
static PLAY_CALLS: AtomicU32 = AtomicU32::new(0);
static PLAY_WITH_SETUP_CALLS: AtomicU32 = AtomicU32::new(0);
static STOP_CALLS: AtomicU32 = AtomicU32::new(0);
static PAUSE_CALLS: AtomicU32 = AtomicU32::new(0);
static EXIT_CALLS: AtomicU32 = AtomicU32::new(0);
static GET_PLAYBACK_POSITION_CALLS: AtomicU32 = AtomicU32::new(0);
static SET_PLAYBACK_POSITION_CALLS: AtomicU32 = AtomicU32::new(0);
static GET_PLAYBACK_STATUS_CALLS: AtomicU32 = AtomicU32::new(0);
static GET_LAST_STATUS_CALLS: AtomicU32 = AtomicU32::new(0);
static SET_LOOP_STATE_CALLS: AtomicU32 = AtomicU32::new(0);
static SET_START_LOOP_OFFSET_CALLS: AtomicU32 = AtomicU32::new(0);
static SET_END_LOOP_OFFSET_CALLS: AtomicU32 = AtomicU32::new(0);
static SET_END_OFFSET_CALLS: AtomicU32 = AtomicU32::new(0);
static SET_CHANNEL_VOLUME_CALLS: AtomicU32 = AtomicU32::new(0);
static SET_GLOBAL_EAX_PROPERTY_CALLS: AtomicU32 = AtomicU32::new(0);
static SET_IO_VOLUME_CALLS: AtomicU32 = AtomicU32::new(0);
static SET_SEND_LEVEL_CALLS: AtomicU32 = AtomicU32::new(0);
static SET_SEND_ROUTING_CALLS: AtomicU32 = AtomicU32::new(0);
static SET_RELEASE_STATE_CALLS: AtomicU32 = AtomicU32::new(0);
static SET_SYNTH_PARAM_CALLS: AtomicU32 = AtomicU32::new(0);
static SET_SYNTH_PARAM_MULTIPLE_CALLS: AtomicU32 = AtomicU32::new(0);
static GET_SYNTH_PARAM_CALLS: AtomicU32 = AtomicU32::new(0);

// SEGAAPI function implementations that forward to Rust stubs
// These are the same functions the game calls, but they redirect to our Rust implementations

// Export these functions with the names the game expects
// CreateBuffer
#[no_mangle]
pub extern "system" fn CreateBuffer(size: u32, flags: u32) -> u32 {
    CREATE_BUFFER_CALLS.fetch_add(1, Ordering::Relaxed);
    // Forward to the Rust stub
    // The actual implementation is in the loader process
    // For now, return 0 (buffer ID)
    0
}

// DestroyBuffer
#[no_mangle]
pub extern "system" fn DestroyBuffer(buffer_id: u32) -> i32 {
    DESTROY_BUFFER_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// UpdateBuffer
#[no_mangle]
pub extern "system" fn UpdateBuffer(buffer_id: u32, data: *const u8, size: u32) -> i32 {
    UPDATE_BUFFER_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// Play
#[no_mangle]
pub extern "system" fn Play(buffer_id: u32, flags: u32) -> i32 {
    PLAY_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// PlayWithSetup
#[no_mangle]
pub extern "system" fn PlayWithSetup(buffer_id: u32, setup: *const (), flags: u32) -> i32 {
    PLAY_WITH_SETUP_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// Stop
#[no_mangle]
pub extern "system" fn Stop(buffer_id: u32) -> i32 {
    STOP_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// Pause
#[no_mangle]
pub extern "system" fn Pause(buffer_id: u32) -> i32 {
    PAUSE_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// Exit
#[no_mangle]
pub extern "system" fn Exit() -> i32 {
    EXIT_CALLS.fetch_add(1, Ordering::Relaxed);
    0  // Don't signal exit, let game continue
}

// GetPlaybackPosition
#[no_mangle]
pub extern "system" fn GetPlaybackPosition(buffer_id: u32, pos: *mut u32) -> i32 {
    GET_PLAYBACK_POSITION_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// SetPlaybackPosition
#[no_mangle]
pub extern "system" fn SetPlaybackPosition(buffer_id: u32, pos: u32) -> i32 {
    SET_PLAYBACK_POSITION_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// GetPlaybackStatus
#[no_mangle]
pub extern "system" fn GetPlaybackStatus(buffer_id: u32, status: *mut i32) -> i32 {
    GET_PLAYBACK_STATUS_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// GetLastStatus
#[no_mangle]
pub extern "system" fn GetLastStatus(buffer_id: u32) -> i32 {
    GET_LAST_STATUS_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// SetLoopState
#[no_mangle]
pub extern "system" fn SetLoopState(buffer_id: u32, state: u32) -> i32 {
    SET_LOOP_STATE_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// SetStartLoopOffset
#[no_mangle]
pub extern "system" fn SetStartLoopOffset(buffer_id: u32, offset: u32) -> i32 {
    SET_START_LOOP_OFFSET_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// SetEndLoopOffset
#[no_mangle]
pub extern "system" fn SetEndLoopOffset(buffer_id: u32, offset: u32) -> i32 {
    SET_END_LOOP_OFFSET_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// SetEndOffset
#[no_mangle]
pub extern "system" fn SetEndOffset(buffer_id: u32, offset: u32) -> i32 {
    SET_END_OFFSET_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// SetChannelVolume
#[no_mangle]
pub extern "system" fn SetChannelVolume(buffer_id: u32, channel: u32, volume: f32) -> i32 {
    SET_CHANNEL_VOLUME_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// SetGlobalEAXProperty
#[no_mangle]
pub extern "system" fn SetGlobalEAXProperty(property: u32, value: f32) -> i32 {
    SET_GLOBAL_EAX_PROPERTY_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// SetIOVolume
#[no_mangle]
pub extern "system" fn SetIOVolume(volume: f32) -> i32 {
    SET_IO_VOLUME_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// SetSendLevel
#[no_mangle]
pub extern "system" fn SetSendLevel(buffer_id: u32, send: u32, level: f32) -> i32 {
    SET_SEND_LEVEL_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// SetSendRouting
#[no_mangle]
pub extern "system" fn SetSendRouting(buffer_id: u32, routing: u32) -> i32 {
    SET_SEND_ROUTING_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// SetReleaseState
#[no_mangle]
pub extern "system" fn SetReleaseState(buffer_id: u32, state: u32) -> i32 {
    SET_RELEASE_STATE_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// SetSynthParam
#[no_mangle]
pub extern "system" fn SetSynthParam(buffer_id: u32, param: u32, value: f32) -> i32 {
    SET_SYNTH_PARAM_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// SetSynthParamMultiple
#[no_mangle]
pub extern "system" fn SetSynthParamMultiple(buffer_id: u32, params: *const (), count: u32) -> i32 {
    SET_SYNTH_PARAM_MULTIPLE_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}

// GetSynthParam
#[no_mangle]
pub extern "system" fn GetSynthParam(buffer_id: u32, param: u32, value: *mut f32) -> i32 {
    GET_SYNTH_PARAM_CALLS.fetch_add(1, Ordering::Relaxed);
    0
}