# OP AMP MUFF v3

By Alex Knip. The effect and its source are licensed under
[GPL-3.0-only](../../LICENSE). Follow the [build instructions](../../CONTRIBUTING.md)
with the directory name `op-amp-muff`.

This version uses the input, sustain, clipping and passive tone stages of
[COMPUTE OP AMP MUFF v1](https://github.com/alexknip-volgastimme/compute-blackbox/blob/184cd2b5e6ce0e58b5fcb85c197f5d1c18c2956c/modules/pedal-effects/opamp-muff.c)
as its starting point. That GPL-3.0-only model credits Dave Mollen's
[dm-BigMuff v0.0.9](https://github.com/davemollen/dm-BigMuff/tree/v0.0.9/big_muff)
for the transfer functions, gain and clipping curve, and COMPUTE MUFF PRO
for polyphase resampling. The feedback, clipping law, filter coefficients
and pot curves were reworked for v2.

The offline reference was OutmodedElectronics'
[Electro-Harmonix Op-Amp Big Muff](https://www.tone3000.com/tones/electro-harmonix-op-amp-big-muff-37818)
on TONE3000, provided under the T3K license. No captures, weights or
recordings are included. The effect runs entirely in native DSP.

Community ID `0x60000003` is separate from the archived experimental
`0x4f504d46`. To transfer settings, add the new effect and set the three
original controls by hand. The new SUSTAIN and VOLUME curves change their
response. TONE BYPASS defaults to OFF. DRY MIX adds the stereo input after
the wet volume control, with unity at 100 and double amplitude at 200.

Version 3 defaults to SUSTAIN 70, TONE 30 and VOLUME 50. At that setting,
the wet output was matched to the midpoint in measured loudness between
COMPUTE HEAVY METAL and VINTAGE DISTORTION with both LEVEL controls at 50.
The volume curve retains the full wet output of v2 at 100.
