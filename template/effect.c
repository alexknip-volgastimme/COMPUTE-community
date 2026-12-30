// SPDX-License-Identifier: GPL-3.0-only
#include "llfx.h"

void llfx_process(void *state, const uint8_t *parameters, int32_t *stereo, unsigned frames)
{
    (void)state;
    float gain = (parameters[0] & 127) * 0.01f;
    for (unsigned i = 0; i < frames * 2; ++i)
        stereo[i] = llfx_audio_sample(stereo[i] * gain);
}
