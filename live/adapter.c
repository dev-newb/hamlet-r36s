// SPDX-License-Identifier: GPL-2.0-or-later
// A libretro frontend for one pair of movie controllers. FCEUmm is unmodified.
// Each falling strobe consumes one controller packet.
#include <stdint.h>
#include <string.h>
#include "libretro.h"
#include "fceu.h"
#include "x6502.h"
#include "video.h"

enum { SCREEN = 256 * 240, BUFFER = 1024 };
typedef struct {
    uint32_t frame, polls, writes, high, buttons[2];
} Movie;

static Movie movie;
static uint16_t palette[64];
static const uint8_t *pairs;
static uint32_t start_poll, end_poll, movie_polls, title_poll;
static int fault, nsamples, nwrites, active;
static int16_t *pcm;
static uint8_t *dac;
static writefunc apu;

static uint8_t peek(unsigned i) {
    if (movie.polls == movie_polls)
        return 0;
    if (movie.polls < start_poll || movie.polls >= end_poll) {
        fault = 1;
        return 0;
    }
    return pairs[2 * (movie.polls - start_poll) + i];
}

static DECLFW(strobe) {
    if (movie.high && !(V & 1)) {
        movie.buttons[0] = peek(0);
        movie.buttons[1] = peek(1);
        if (movie.polls >= movie_polls)
            fault = 1;
        movie.polls++;
    }
    movie.high = V & 1;
}

static DECLFR(controller) {
    unsigned i = A & 1;
    unsigned v = movie.buttons[i];
    if (movie.high)
        v = peek(i);
    else
        movie.buttons[i] = (v >> 1) | 128;
    return (X.DB & 0xe0) | (v & 1);
}

// Observe the theatre's DMC direct-load writes. Always pass them on to the APU.
static DECLFW(monitor) {
    if (movie.polls >= title_poll) {
        if (nwrites >= BUFFER)
            fault = 2;
        else if (dac)
            dac[nwrites] = V & 127;
        nwrites++;
        movie.writes++;
    }
    apu(A, V);
}

static bool environment(unsigned k, void *data) {
    if (k == RETRO_ENVIRONMENT_GET_VARIABLE) {
        struct retro_variable *v = data;
        if (!strcmp(v->key, "fceumm_ramstate"))
            v->value = "fill $00";
        else if (!strcmp(v->key, "fceumm_region"))
            v->value = "NTSC";
        else if (!strcmp(v->key, "fceumm_sndrate_hint"))
            v->value = "48KHz";
        else if (!strcmp(v->key, "fceumm_sndquality"))
            v->value = "High";
        else if (strstr(v->key, "overscan"))
            v->value = "0";
        else
            return false;
        return true;
    }
    if (k == RETRO_ENVIRONMENT_GET_CAN_DUPE) {
        *(bool *)data = true;
        return true;
    }
    if (k == RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY ||
        k == RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY) {
        *(const char **)data = ".";
        return true;
    }
    return k == RETRO_ENVIRONMENT_SET_PIXEL_FORMAT;
}

static size_t audio(const int16_t *in, size_t n) {
    if (n > (size_t)(BUFFER - nsamples)) {
        fault = 3;
        return 0;
    }
    if (pcm && n)
        memcpy(pcm + nsamples * 2, in, n * 4);
    nsamples += n;
    return n;
}

static void video(const void *data, unsigned w, unsigned h, size_t pitch) {}
static void input(void) {}
static int16_t button(unsigned p, unsigned device, unsigned index, unsigned key) {
    return 0;
}

static void connect_ports(void) {
    SetWriteHandler(0x4016, 0x4016, strobe);
    SetReadHandler(0x4016, 0x4017, controller);
    SetWriteHandler(0x4011, 0x4011, monitor);
}

void hl_close(void) {
    if (active) {
        retro_unload_game();
        retro_deinit();
        active = 0;
    }
}

int hl_open(const void *rom, size_t size, const void *colors,
            uint32_t total_polls, uint32_t theatre) {
    struct retro_game_info game = {"world.nes", rom, size, NULL};
    struct retro_system_av_info av;
    if (active || !rom || !colors || !total_polls || theatre >= total_polls)
        return 0;
    memset(&movie, 0, sizeof(movie));
    memcpy(palette, colors, sizeof(palette));
    title_poll = theatre;
    movie_polls = total_polls;
    start_poll = end_poll = 0;
    retro_set_environment(environment);
    retro_set_video_refresh(video);
    retro_set_input_poll(input);
    retro_set_input_state(button);
    retro_set_audio_sample_batch(audio);
    retro_init();
    if (!retro_load_game(&game)) {
        retro_deinit();
        return 0;
    }
    active = 1;
    retro_get_system_av_info(&av);
    apu = GetWriteHandler(0x4011);
    if (av.timing.sample_rate != 48000 || !apu || apu == monitor) {
        hl_close();
        return 0;
    }
    connect_ports();
    return 1;
}

// The caller retains the buffer until replaced. All offsets count pairs.
void hl_inputs(const void *data, uint32_t begin, uint32_t end) {
    pairs = data;
    start_poll = begin;
    end_poll = end;
}

// Position before the next frame. Optional RGB565, stereo S16, raw DAC and
// palette-index buffers are supplied by the host. No disk I/O in a CPU callback.
int hl_step(uint16_t *rgb, int16_t *samples, uint8_t *writes,
            uint8_t *pixels, uint32_t stats[3]) {
    if (!active || !stats)
        return -4;
    fault = nsamples = nwrites = 0;
    dac = writes;
    pcm = samples;
    retro_run();
    dac = NULL;
    pcm = NULL;
    if (fault || X.jammed || !nsamples)
        return fault ? -fault : -5;
    if (rgb)
        for (unsigned i = 0; i < SCREEN; i++)
            rgb[i] = palette[XBuf[i] & 63];
    if (pixels)
        for (unsigned i = 0; i < SCREEN; i++)
            pixels[i] = XBuf[i] & 63;
    stats[0] = ++movie.frame;
    stats[1] = movie.polls;
    stats[2] = movie.writes;
    return nsamples;
}

size_t hl_size(void) {
    return sizeof(Movie) + retro_serialize_size();
}

int hl_save(void *dest, size_t len) {
    if (!active || !dest || len != hl_size())
        return 0;
    memcpy(dest, &movie, sizeof(Movie));
    return retro_serialize((uint8_t *)dest + sizeof(Movie), len - sizeof(Movie));
}

int hl_load(const void *src, size_t len, uint32_t stats[3]) {
    if (!active || !src || !stats || len != hl_size())
        return 0;
    Movie m;
    memcpy(&m, src, sizeof(m));
    if (m.polls > movie_polls || m.high > 1 || m.buttons[0] > 255 ||
        m.buttons[1] > 255 || !retro_unserialize((const uint8_t *)src + sizeof(m),
                                                len - sizeof(m)))
        return 0;
    movie = m;
    connect_ports();
    stats[0] = m.frame;
    stats[1] = m.polls;
    stats[2] = m.writes;
    return 1;
}
