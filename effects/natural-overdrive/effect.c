// SPDX-License-Identifier: GPL-3.0-only
// NATURAL OVERDRIVE v1 - Alex Knip. Stock, full-bass path.
#include "calibration.h"
#include "volume.h"

_Static_assert(LLFX_SAMPLE_RATE == 48000, "48 kHz graph");
#define INLINE static inline __attribute__((always_inline))

typedef struct {
    float gain, pole, knee, input, makeup;
    float a, b, c, h, g, band, l, m, n, o;
} Controls;

typedef struct {
    // Input, both legs of U1A, feedback pair, interstage coupling, shunt pair.
    float previous, coupling, inputLP, low, high, feedback, charge, shunt;
    float dc, a, b, c, h, g, band, l, m, n, o;
} Memory;

typedef struct {
    Memory z;
    Controls c;
    LlfxVolume wet, dry;
    unsigned short drive, spectrum;
} Natural;
_Static_assert(sizeof(Natural) == 172, "manifest state");

INLINE float cubic(float x, float a, float b, float c, float d)
{
    return ((a*x+b)*x+c)*x+d;
}

// Monotone Hermite curve through the five gain settings, in units of the
// low-frequency feedback leg resistance. Keep the 0 setting above unity
// in the audio path: U1A also passes the non-inverting input.
INLINE float drive_gain(float t)
{
    if (t < 1.f) return cubic(t, -0.190121198f, 1.3559196f, 4.81692696f, 0.878783648f);
    if (t < 2.f) return cubic(t-1.f, 4.29163859f, -2.93571899f, 6.95840255f, 6.861509f);
    if (t < 3.f) return cubic(t-2.f, -39.9067565f, 69.474627f, 13.9618803f, 15.1758311f);
    return cubic(t-3.f, -1.98431908f, -4.38592877f, 33.1908648f, 58.705582f);
}

static __attribute__((noinline)) void configure(Controls *c, float drive, float spectrum)
{
    float g = drive_gain(drive*.04f);
    c->gain = g;
    c->pole = 1.f/(1.f+.0374248143f*g);
    c->knee = .235115223f+.259523291f/g;
    // The clean end has more headroom. Move the operating point without
    // changing small-signal gain. Residual loading is strongest at low S.
    c->input = 1.f-.396264056f/(1.f+.15f*g*g);
    float clean = drive < 25.f ? 1.f-.04f*drive : 0.f;
    float dark = spectrum < 60.f ? (60.f-spectrum)/45.f : 0.f;
    c->makeup = (1.f+clean*clean*(.195f*dark*dark-.037f))/c->input;

    // Fixed modes of R21..R35 / Q2. Only their contributions move, so
    // sweeping the pot keeps the stored charge and pole stability intact.
    float s = (spectrum-50.f)*.02f;
    if (s < -.7f) s = -.7f+(s+.7f)/(1.f-4.f*(s+.7f));
    c->a = cubic(s, -0.0928633484f, -0.0258966368f, -0.0635121325f, -0.0332891992f);
    c->b = cubic(s, 0.39906526f, -0.0111695796f, 0.266998178f, 0.303678452f);
    c->c = cubic(s, 0.0927848771f, 0.181608056f, -0.0924023675f, 0.227597274f);
    c->h = cubic(s, -0.618304462f, -0.384946349f, -0.12461117f, 0.107712726f);
    c->g = cubic(s, -0.094727185f, -0.0790980863f, 0.193297677f, -0.0527124355f);
    c->band = cubic(s, -0.0430063604f, -0.0478752415f, 0.0378722116f, -0.0170120255f);
    c->l = cubic(s, 0.977195858f, 0.601106596f, -0.315914926f, 0.298590707f);
    c->m = cubic(s, -0.70477777f, -0.480074599f, 0.365910702f, 0.21604815f);
    c->n = cubic(s, 0.10829161f, 0.0185789349f, -0.957123836f, 0.577277581f);
    c->o = cubic(s, -0.129508973f, 0.213600396f, 0.526566165f, -1.46866443f);
}

// Trapezoidal RC companion. State is the reflected voltage.
INLINE float rc(float *state, float x, float k)
{
    float d = k*(x-*state);
    float y = *state+d;
    *state = y+d;
    return y;
}

// Bounded-cost inverse for a loaded antiparallel pair. Quadratic turn-on
// blends into a rational drop with a finite series resistance. All in volts.
INLINE float pair(float x, float threshold, float onset, float width, float loss)
{
    float a = __builtin_fabsf(x)-threshold;
    if (a <= -onset) return x;
    if (a < onset) a = (a+onset)*(a+onset)*(.25f/onset);
    float drop = loss*a*a/(a+width);
    return x < 0.f ? x+drop : x-drop;
}

INLINE float step(Memory *z, const Controls *c, float v)
{
    // C10/R10/R11/C11 input and the parallel 1k5/2u2 and 820R/82n legs.
    v = rc(&z->inputLP, v-rc(&z->coupling,v,.00533370566f), .137653105f);
    float demand = (v-rc(&z->low,v,.00157204229f))
                 + 1.61307351f*(v-rc(&z->high,v,.0609155689f));
    // D1/D2 and C14 in feedback, then C20 driving R20/C21 and D3/D4.
    float u = z->feedback+c->pole*(c->gain*demand-z->feedback);
    z->feedback = pair(u,c->knee,.186948112f,.333135067f,.991633057f);
    float a = v+z->feedback-z->charge;
    u = z->shunt+.317857354f*(a-z->shunt);
    z->shunt = pair(u,u < 0.f ? .438940609f : .477741161f,.273367523f,.379116534f,.909769978f);
    z->charge += .000471268585f*(a-.869422447f*z->shunt);
    return z->shunt;
}

INLINE float spectrum_out(Memory *z, const Controls *c, float x)
{
    z->dc += .00117740356f*(x-z->dc);
    z->a += .747020491f*(x-z->dc-z->a);
    z->b += .466511909f*(z->a-z->b);
    z->c += .306857132f*(z->b-z->c);
    z->h += .128417434f*(z->c-z->h);
    // Damped gyrator mode near 600 Hz, alongside both RC branches.
    const float k = .0785196315f;
    z->band = (1.f-.75f*k)*z->band+k*(z->h-z->g);
    z->g += k*z->band;
    z->l += .0572035396f*(z->h-z->l);
    z->m += .0245642081f*(z->l-z->m);
    z->n += .0104173353f*(z->m-z->n);
    z->o += .00587317133f*(z->n-z->o);
    return c->a*z->a+c->b*z->b+c->c*z->c+c->h*z->h+c->g*z->g+c->band*z->band
         + c->l*z->l+c->m*z->m+c->n*z->n+c->o*z->o;
}

INLINE unsigned approach(unsigned now, unsigned target)
{
    return now < target ? now+1 : now > target ? now-1 : now;
}

void llfx_process(void *state, const uint8_t *p, int32_t *pcm, unsigned frames)
{
    Natural *s = state;
    Memory *z = &s->z;
    Controls *c = &s->c;
    unsigned ready = s->wet.phase;
    // Audio taper anchored to Tommy Overdrive at 50 and capture level at 75.
    float vol = .01f*p[2];
    llfx_volume_target(&s->wet,vol*vol*(.0732508f+2.2727028f*vol));
    llfx_volume_target(&s->dry,.01f*p[3]);
    while (frames) {
        if (!ready || p[0]!=s->drive || p[1]!=s->spectrum) {
            s->drive = ready ? approach(s->drive,p[0]) : p[0];
            s->spectrum = ready ? approach(s->spectrum,p[1]) : p[1];
            configure(c,s->drive,s->spectrum);
            ready = 1;
        }
        // A slewing control takes one step per eight frames at either DMA.
        unsigned block = frames > 8 ? 8 : frames;
        frames -= block;
        unsigned wet_only = s->dry.phase==1 && s->dry.gain==0.f;
        for (unsigned i=0; i<block; ++i, pcm+=2) {
            // Causal 2x interpolation and decimation, no look-ahead or dry delay.
            float x = llfx_pcm_to_volts(llfx_mono(pcm))*c->input;
            float v = .5f*(z->previous+x), half = 0.f, full = 0.f;
            z->previous = x;
            for (unsigned j=0; j<2; ++j) {
                half = full;
                full = step(z,c,v);
                v = x;
            }
            float y = spectrum_out(z,c,full+.249369429f*(half-full));
            int32_t wet = llfx_volts_to_pcm((y*c->makeup)*llfx_volume_tick(&s->wet));
            if (wet_only) {
                pcm[0] = pcm[1] = wet;
            } else {
                float dry = llfx_volume_tick(&s->dry);
                pcm[0] = llfx_audio_sample(wet+dry*pcm[0]);
                pcm[1] = llfx_audio_sample(wet+dry*pcm[1]);
            }
        }
    }
}
