// SPDX-License-Identifier: GPL-3.0-only
// RAT DISTORTION by Alex Knip. AC voltages relative to Vref.
// Resistance in ohms, capacitance in farads and time in seconds.
#include "calibration.h"
#include "volume.h"
#define INL static inline __attribute__((always_inline))
_Static_assert(LLFX_SAMPLE_RATE == 48000, "48 kHz required");

INL float low(float x,float *state,float k)
{
    float d=k*(x-*state), y=*state+d;
    *state=y+d;
    return y;
}

#define RATE 192000.f
#define DT (.5f/RATE)
#define G47 (1.f/(47.f+DT/2.2e-6f))
#define G560 (1.f/(560.f+DT/4.7e-6f))
#define GC (100.e-12f*RATE)
#define GS (G47+G560+GC)
#define RS (1000.f+DT/4.7e-6f)
#define RT (DT/3.3e-9f)
#define WIDTH .0454f
#define KNEE .4631f
#define SLEW (300000.f/RATE)
#define POLE(hz) ((3.14159265f*(hz))/(48000.f+3.14159265f*(hz)))

typedef struct {
    float input_rf, bright, bass, feedback, op;
    float coupling, tone;
} Circuit;

typedef struct {
    float g, b, loop, tone, share, knee;
} Coeff;

typedef struct {
    Circuit z;
    Coeff c;
    LlfxVolume resistance, filter, level, dry;
    float input, gate, output;
    float up[6], previous, inner[3], down[6];
    int32_t history[6];
    unsigned index, key;
} Rat;
_Static_assert(sizeof(Rat)==224, "RAT state size");

INL void configure(Rat *s,const uint8_t *p)
{
    // Audio taper rheostats. FILTER increases resistance clockwise.
    float d=p[0], t=p[1];
    // Linear segments in sqrt(ohms) also keep the first step of a
    // full-range sweep small at the unity-gain end.
    float root=d<=25.f ? 2.f*d :
               d<=50.f ? 50.f+2.336f*(d-25.f) :
               d<=70.f ? 108.4f+5.76f*(d-50.f) :
               d<=90.f ? 223.6f+4.15f*(d-70.f) : 306.6f+1.74f*(d-90.f);
    float rt=t<=25.f ? 80.f*t :
             t<=50.f ? 2000.f+380.f*(t-25.f) :
             t<=60.f ? 11500.f+1100.f*(t-50.f) :
             t<=70.f ? 22500.f+2450.f*(t-60.f) : 47000.f+1650.f*(t-70.f);
    llfx_volume_target(&s->resistance,root);
    llfx_volume_target(&s->filter,RT/(rt+1500.f+RT));
}

// Same 1N914 inverse as EXPANDORA. Translate the knee by log(G/G0)
// as the FILTER network loads the diode node. G/G0 = 1/share.
INL float silicon(float u,float knee)
{
    float v=__builtin_fabsf(u);
    float x=(v-knee)*(1.f/WIDTH)-1.f;
    float out;
    if(x>=0.f){
        float a=x*(.5f+.0085953f*x);
        float b=1.f+x*(.15543161f+.00132005f*x);
        out=knee+WIDTH*(a/b);
    }else{
        float d=1.f-x*(.12512178f-x*(.02299748f-.00428915f*x));
        d*=d;
        out=v-(WIDTH/(d*d))*(v<.10f ? v*10.f : 1.f);
    }
    return __builtin_copysignf(out,u);
}

INL float amplify(Circuit *z,const Coeff *c,float plus)
{
    // Trapezoidal series RC legs, backward Euler 100 pF and op-amp.
    // Solve with the differential input implicit in the integrator step.
    float past=c->g*(G47*z->bright+G560*z->bass-GC*z->feedback);
    // 1k / 1n RF pole, matched exponential at 192 kHz.
    z->input_rf+=.9945292f*(plus-z->input_rf);
    float error=z->input_rf-past-c->b*z->op;
    // LM308 slew limit is 0.3 V/us.
    // A step further into a rail leaves the integrator unchanged.
    // Always update the feedback network, including during saturation.
    if(z->op!=(error>=0.f ? 2.60f : -2.70f)){
        float v=z->op+error/(c->loop+__builtin_fabsf(error)*(1.f/SLEW));
        z->op=v>2.60f ? 2.60f : v< -2.70f ? -2.70f : v;
    }
    float minus=past+c->b*z->op;
    z->bright+=(2.f*DT*G47/2.2e-6f)*(minus-z->bright);
    z->bass+=(2.f*DT*G560/4.7e-6f)*(minus-z->bass);
    z->feedback=z->op-minus;

    return z->op;
}

INL float clip(Circuit *z,const Coeff *c,float op)
{
    // 4u7 coupling charge follows actual current through the 1k resistor.
    float source=op-z->coupling;
    float u=z->tone+c->share*(source-z->tone);
    float clipped=silicon(u,c->knee);
    z->coupling+=(2.f*DT/(4.7e-6f*RS))*(source-clipped);
    return low(clipped,&z->tone,c->tone);
}

// End live ranges between nonlinear stages. Avoid carrying the
// feedback histories on the PI32 stack through the diode solve.
INL void boundary(void)
{
#ifdef __PI32V2__
    __asm__ volatile("" ::: "memory");
#endif
}

// Inner 2x interpolation and binomial low-pass [1 4 6 4 1]/16.
// Combine successive pairs without buffering a high-rate stream.
INL float decimate(Rat *s,float mid,float full)
{
    float *h=s->inner;
    float y=(full+h[2]+6.f*h[0]+4.f*(mid+h[1]))*(1.f/16.f);
    h[2]=h[0]; h[0]=full; h[1]=mid;
    return y;
}

// 2x polyphase allpass pair from OP AMP MUFF.
INL float allpass(float *z, float x, float a)
{
    float y = a * x + *z;
    *z = x - a * y;
    return y;
}

INL float even3(float *z, float x)
{
    return allpass(z + 2, allpass(z + 1, allpass(z, x, .062889286f), .424695820f), .782113520f);
}

INL float odd3(float *z, float x)
{
    return allpass(z + 2, allpass(z + 1, allpass(z, x, .224015205f), .616864442f), .927573355f);
}

INL float wet(Rat *s,float x,const Coeff *c)
{
    x-=low(x,&s->input,POLE(7.23f));
    float even=even3(s->up,x), odd=odd3(s->up+3,x);
    // No path from the diode pair back to the op-amp. Process four
    // steps per stage in order, retaining every charge update.
    float v0=amplify(&s->z,c,.5f*(s->previous+even));
    s->previous=odd;
    float v1=amplify(&s->z,c,even);
    float v2=amplify(&s->z,c,.5f*(even+odd));
    float v3=amplify(&s->z,c,odd);
    boundary();
    float y0=clip(&s->z,c,v0);
    float y1=clip(&s->z,c,v1);
    float y2=clip(&s->z,c,v2);
    float y3=clip(&s->z,c,v3);
    boundary();
    float a=decimate(s,y0,y1);
    float b=decimate(s,y2,y3);
    float y=.5f*(even3(s->down,b)+odd3(s->down+3,a));
    // 22n gate coupling, 2N5458 source follower and 1u / 100k.
    y-=low(y,&s->gate,POLE(7.23f));
    y*=.94f-.009f*y;
    return y-low(y,&s->output,POLE(1.59f));
}

void llfx_process(void *state,const uint8_t *params,int32_t *pcm,unsigned frames)
{
    Rat *s=state;
    const uint8_t *p=llfx_parameter_data(params);
    unsigned key=1u+p[0]+(p[1]<<8);
    unsigned changed=key!=s->key;
    if(changed){
        configure(s,p);
        s->key=key;
    }
    llfx_volume_set(&s->level,p[2]);
    llfx_volume_target(&s->dry,.01f*p[3]);
    // When the dry gain is settled at zero, no sample in this call
    // needs history. Keep just the last three stereo inputs for the next
    // block so turning DRY MIX up still starts with an aligned signal.
    unsigned wet_only=frames>=3 && s->dry.phase==1 && s->dry.gain==0.f;
    if(wet_only){
        for(unsigned j=0;j<6;++j) s->history[j]=pcm[2*(frames-3)+j];
        s->index=0;
    }
    for(;frames;--frames,pcm+=2){
        if(changed || s->resistance.phase>1 || s->filter.phase>1){
            changed=0;
            Coeff *c=&s->c;
            float rf=llfx_volume_tick(&s->resistance);
            rf*=rf;
            c->g=rf/(1.f+rf*GS);
            c->b=1.f-c->g*(G47+G560);
            c->loop=c->b+RATE/(6.28318531f*510000.f);
            c->tone=llfx_volume_tick(&s->filter);
            float load=(RS/RT)*c->tone;
            c->share=1.f/(1.f+load);
            c->knee=KNEE+WIDTH*load*(1.f+load*(-.5f+load/3.f));
        }
        float x=llfx_pcm_to_volts(llfx_mono(pcm));
        int32_t w=llfx_volts_to_pcm(.36f*llfx_volume_tick(&s->level)*wet(s,x,&s->c));
        if(wet_only){
            pcm[0]=pcm[1]=w;
            continue;
        }
        unsigned i=s->index;
        int32_t l=s->history[i],r=s->history[i+1];
        s->history[i]=pcm[0]; s->history[i+1]=pcm[1];
        s->index=i==4 ? 0 : i+2;
        float dry=llfx_volume_tick(&s->dry);
        pcm[0]=llfx_audio_sample(w+dry*l);
        pcm[1]=llfx_audio_sample(w+dry*r);
    }
}
