# RAT DISTORTION

By Alex Knip. This native 48 kHz effect is licensed under
[GPL-3.0-only](../../LICENSE). Follow the [build guide](../../CONTRIBUTING.md)
with the directory name `rat-distortion`.

Start with DISTORTION 50, FILTER 60 and LEVEL 50. Lower DISTORTION to keep
more of the picking attack or raise it for sustained, fuzz-like clipping.
Turn FILTER clockwise for a darker sound. LEVEL sets the mono effect
volume. DRY MIX adds the original stereo input at unity at 100 and twice
unity at 200. It starts at zero.

The model uses a compensated LM308 gain stage, a pair of silicon clipping
diodes, the passive filter and a source follower. The nonlinear stages
run at 192 kHz.

Version 2 changes only the initial FILTER value from 50 to 60. Existing
presets keep their saved settings. The DSP and output level are unchanged
at the same knob positions. Community ID `0x60000004` is separate from the
original test build.

## References and credits

- [Aion FX Helios](https://aionfx.com/app/files/docs/helios_documentation.pdf)
  for circuit topology and stock component values, and the
  [Linear Technology LM308 data sheet](https://www.analog.com/media/en/technical-documentation/data-sheets/lt0108.pdf)
  for compensation and large-signal response.
- Offline response measurements of samdurazzo's Vintage 1981 Whiteface RAT
  and pong's Proco Rat 2 1996 USA captures. No recordings, profiles,
  network weights or third-party diagrams are included.
- The gain-stage solver and inverse diode characteristic adapt Alex Knip's
  GPL-3.0-only EXPANDORA implementation. The complete adapted code is in
  [effect.c](effect.c).
- The [COMPUTE LLFX SDK](https://github.com/alexknip-volgastimme/compute-blackbox/tree/5cb3fc6fc946451ce02aed765410b6775094e342/sdk/llfx)
  provides calibration and smoothing. The polyphase stages use the
  [OP AMP MUFF](https://github.com/alexknip-volgastimme/compute-blackbox/blob/5cb3fc6fc946451ce02aed765410b6775094e342/modules/pedal-effects/opamp-muff.c)
  resampler derived from MUFF PRO. The inner decimator follows
  [CLASSIC FUZZ](https://github.com/alexknip-volgastimme/compute-blackbox/blob/5cb3fc6fc946451ce02aed765410b6775094e342/modules/pedal-effects/classic-fuzz.c).
  These COMPUTE components are under GPL-3.0-only.

Product names identify the equipment studied. This is an independent model.
