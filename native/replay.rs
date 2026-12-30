//! Live RatNES replay adapter. Buffers belong to the calling ArkOS player.
//! Controller timing follows hamlet-nes/src/master.rs. Nothing is recorded.
#[path = "../build/wav.rs"]
mod wav;
use nes::{Input, Nes, Output, PowerOn};
use std::{ptr, slice};

pub struct Replay {
    machine: Nes,
    output: Output,
    mixer: wav::Resampler,
    pads: Vec<u8>,
    palette: [u16; 64],
    position: usize,
    cycles: u64,
    previous: i32,
    highpass: i32,
}

/// rom is an iNES image, pads contains pairs of buttons in latch order.
/// colors points to 64 packed RGB565 palette entries.
#[no_mangle]
pub unsafe extern "C" fn replay_open(
    rom: *const u8,
    size: usize,
    pads: *const u8,
    len: usize,
    colors: *const u16,
) -> *mut Replay {
    if size != 40976 || len < 94528 * 2 || rom.is_null() || pads.is_null() || colors.is_null() {
        return ptr::null_mut();
    }
    let Ok(cart) = cart::parse(slice::from_raw_parts(rom, size)) else {
        return ptr::null_mut();
    };
    let Ok(machine) = Nes::power_on(cart, PowerOn::default()) else {
        return ptr::null_mut();
    };
    let mut output = Output::new();
    output.want_audio = true;
    let mut palette = [0; 64];
    palette.copy_from_slice(slice::from_raw_parts(colors, 64));
    Box::into_raw(Box::new(Replay {
        machine,
        output,
        palette,
        pads: slice::from_raw_parts(pads, len).to_vec(),
        mixer: wav::Resampler::new(236250000, 11, 12),
        position: 0,
        cycles: 0,
        previous: 0,
        highpass: 0,
    }))
}

/// Caller provides 61440 pixels, 2048 signed stereo components and 3 counters.
#[no_mangle]
pub unsafe extern "C" fn replay_step(
    p: *mut Replay,
    pixels: *mut u16,
    audio: *mut i16,
    counters: *mut u64,
) -> i32 {
    let r = &mut *p;
    let frame = r.machine.frames();
    while r.machine.frames() == frame {
        let i = r.position * 2;
        if i + 1 >= r.pads.len() {
            return -1;
        }
        let pads = [r.pads[i], r.pads[i + 1]];
        let high = r.machine.ports.out_strobe;
        r.machine.cycle(Input { pads, reset: false }, &mut r.output);
        r.cycles += 1;
        if high && !r.machine.ports.out_strobe {
            if r.machine.ports.shift != pads {
                return -2;
            }
            r.position += 1;
        }
    }
    let dst = slice::from_raw_parts_mut(pixels, 61440);
    for (d, &x) in dst.iter_mut().zip(&r.output.video.pixels) {
        *d = r.palette[(x & 63) as usize];
    }
    for x in r.output.audio.drain(..) {
        r.mixer
            .push(x.pulse1, x.pulse2, x.triangle, x.noise, x.dmc, 0);
    }
    let n = r.mixer.samples.len();
    if n > 1024 {
        return -3;
    }
    // Remove DC from the console's unipolar output before sending to SDL.
    for (pair, &sample) in slice::from_raw_parts_mut(audio, 2 * n)
        .chunks_exact_mut(2)
        .zip(&r.mixer.samples)
    {
        let x = sample as i32;
        r.highpass = x - r.previous + ((r.highpass * 32640) / 32768);
        r.previous = x;
        pair.fill((r.highpass * 2).clamp(-32767, 32767) as i16);
    }
    r.mixer.samples.clear();
    slice::from_raw_parts_mut(counters, 3).copy_from_slice(&[
        r.cycles,
        r.position as u64,
        r.machine.cpu.pc as u64,
    ]);
    n as i32
}
#[no_mangle]
pub unsafe extern "C" fn replay_close(p: *mut Replay) {
    if !p.is_null() {
        drop(Box::from_raw(p));
    }
}
