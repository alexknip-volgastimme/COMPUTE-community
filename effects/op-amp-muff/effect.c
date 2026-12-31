// SPDX-License-Identifier: GPL-3.0-only
// OP AMP MUFF by Alex Knip. See NOTICE.md for the circuit and capture credits.
#include "calibration.h"
#define INLINE static inline __attribute__((always_inline))
_Static_assert(LLFX_SAMPLE_RATE == 48000, "48 kHz coefficients");

typedef struct {
    float drive, knee, tone, volume, bypass, dry;
} Knobs;

typedef struct {
    float input, band, node, coupling;
    float previous, diode, phase[3];
    float dc, bass, treble, last, bypass_lp;
    Knobs current, step;
    unsigned key, remaining;
} Muff;
_Static_assert(sizeof(Muff) == 112, "manifest state size");

INLINE float positive(float x) { return x > 0.f ? x : 0.f; }

INLINE float low(float *state, float x, float rate)
{
    *state += rate * (x - *state);
    return *state;
}

// Input-referred voltages. Limiting the feedback changes the damping of
// the two-pole sustain stage as the op-amp runs into either rail.
INLINE float preamp(Muff *s, float x)
{
    x -= low(&s->input, x, .0019861533f);
    x = x > .7927813f ? .7927813f : (x < -.7901228f ? -.7901228f : x);
    const float g = .13502812f;
    s->band += g * (x - s->node);
    float loss = 0.f;
    if (s->node > .05514056f) loss = s->node - .05514056f;
    if (s->node < -.08535345f) loss = s->node + .08535345f;
    float delta = g * (s->band - 2.842177f * loss);
    s->band -= .8919156f * delta;
    s->node += delta;
    float v = s->node;
    v = v > .05514056f ? .05514056f : (v < -.08535345f ? -.08535345f : v);
    return v - low(&s->coupling, v - .25980264f * loss, .0016315644f);
}

// Feedback capacitor and soft silicon knee at 96 kHz. The voltage
// removed by the diodes grows quadratically at the onset of conduction.
INLINE float clip(Muff *s, float x)
{
    float y = s->diode + .12540912f * (x - s->diode);
    float over = __builtin_fabsf(y) - s->current.knee;
    if (over > 0.f) {
        float loss = over * (1.f - 1.f / (1.f + 5.7115744f * over));
        y = y < 0.f ? y + loss : y - loss;
    }
    s->diode = y;
    return s->diode;
}

INLINE float allpass(float *state, float x, float a)
{
    float v = a * x + *state;
    *state = x - a * v;
    return v;
}

INLINE float drive(Muff *s, float x)
{
    float u = x * s->current.drive;
    float mid = clip(s, .5f * (s->previous + u));
    s->previous = u;
    float full = clip(s, u);
    // Polyphase halfband decimation, retaining the low group delay of v1.
    float a = allpass(&s->phase[0], full, .09892398f);
    float b = allpass(&s->phase[1], a, .74536583f);
    return .5f * (b + allpass(&s->phase[2], mid, .3616292f));
}

INLINE float tone_stack(Muff *s, float x)
{
    x -= low(&s->dc, x, .0036043326f);
    float bass = low(&s->bass, x, .042062302f);
    float treble = low(&s->treble, x, .17045802f);
    // Separate loaded bypass. Keep the two branches warm for live switching.
    float z = s->last;
    float direct = .9871544f * low(&s->bypass_lp, z + .13651f * (z - x), .789767f);
    s->last = x;
    if (s->current.bypass == 1.f) return direct;
    float dark = 1.170119f * bass - .18960551f * treble + .47117183f * x - .02896152f * z;
    float bright = .49027012f * bass - 1.9678665f * treble + 1.8000094f * x + .24421138f * z;
    float stack = dark + s->current.tone * (bright - dark);
    if (s->current.bypass == 0.f) return stack;
    return stack + s->current.bypass * (direct - stack);
}

INLINE void settle(Muff *s, const Knobs *target)
{
    s->current.drive = target->drive;
    s->current.knee = target->knee;
    s->current.tone = target->tone;
    s->current.volume = target->volume;
    s->current.bypass = target->bypass;
    s->current.dry = target->dry;
}

INLINE void configure(Muff *s, const uint8_t *p, unsigned frames, Knobs *target)
{
    // v1's three little-endian 0..100 controls retain their original offsets.
    unsigned key = 1u + p[0] + (p[2] << 7) + (p[4] << 14) + (p[6] << 21) + ((unsigned)p[7] << 22);
    // Only materialize the destination on edits and in the block which
    // completes the ramp. No per-instance copy is needed between callbacks.
    if (key == s->key && (!s->remaining || s->remaining > frames)) return;
    float u = .01f * p[0], t = .01f * p[2], v = .01f * p[4];
    // Continuous fitted pot curves. Tone 2 and 7 are the two measured ends.
    target->drive = 2.1234055f + u * (257.9071f + u * (-511.9202f + u * (1247.1263f - 712.3907f * u)));
    target->knee = .1056381f + u * (.1057614f + u * (-.1893363f + .1065599f * u));
    target->tone = -.25f + 1.25f * t + 1.03f * positive(t - .2f)
        - .64f * positive(t - .3f) + .45f * positive(t - .4f)
        - .39f * positive(t - .5f) + .59f * positive(t - .6f) - .69f * positive(t - .7f);
    // At 70 sustain and 30 tone, VOLUME 50 is midway in loudness between
    // HEAVY METAL and VINTAGE DISTORTION at LEVEL 50. Retain v2's full output.
    target->volume = v * (.55555556f + .88888889f * v);
    target->bypass = p[6];
    target->dry = .01f * p[7];
    if (s->key == key) return;
    if (s->key) {
        s->remaining = 128;
#define STEP(k) s->step.k = (target->k - s->current.k) * (1.f/128.f)
        STEP(drive); STEP(knee); STEP(tone); STEP(volume); STEP(bypass); STEP(dry);
#undef STEP
    } else {
        settle(s, target);
    }
    s->key = key;
}

void llfx_process(void *state, const uint8_t *p, int32_t *pcm, unsigned frames)
{
    Muff *s = state;
    Knobs end;
    configure(s, p, frames, &end);
    for (unsigned i = 0; i < frames; ++i, pcm += 2) {
        if (s->remaining) {
#define MOVE(k) s->current.k += s->step.k
            MOVE(drive); MOVE(knee); MOVE(tone); MOVE(volume); MOVE(bypass); MOVE(dry);
#undef MOVE
            if (!--s->remaining) settle(s, &end);
        }
        float x = llfx_pcm_to_volts(llfx_mono(pcm));
        // Limit PI32 register spills across the ramp and the filter update.
        __asm__ volatile("" : "+r"(x) :: "memory");
        x = preamp(s, x);
        float v = tone_stack(s, drive(s, x)) * s->current.volume;
        int32_t wet = llfx_volts_to_pcm(v);
        int32_t left = wet, right = wet;
        if (s->current.dry != 0.f) {
            left = llfx_audio_sample(wet + s->current.dry * pcm[0]);
            right = llfx_audio_sample(wet + s->current.dry * pcm[1]);
        }
        pcm[0] = left;
        pcm[1] = right;
    }
}
