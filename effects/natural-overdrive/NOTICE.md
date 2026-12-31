# NATURAL OVERDRIVE v1

Copyright 2026 Alex Knip. GPL-3.0-only.

Use DRIVE to set the onset and density of clipping. SPECTRUM reshapes the
bass, low mids, resonant midrange and treble together. The bass cut is
permanently off. VOLUME sets the processed level. DRY MIX adds the original
stereo input independently, with unity at 100. The wet signal is mono.

The original C implementation uses the [COMPUTE LLFX SDK](https://github.com/alexknip-volgastimme/compute-blackbox/tree/5cb3fc6fc946451ce02aed765410b6775094e342/sdk/llfx)
under GPL-3.0-only. The 48 kHz processor evaluates the nonlinear stages at
96 kHz. The model uses a reduced circuit with fitted parameters. The output
taper matches Tommy Overdrive v2 at the default setting on the COMPUTE
nominal stimulus. VOLUME 75 corresponds to the digital reference level.

## References

- [Nobels ODR-1, revision 5, December 2000](https://el34world.com/charts/Schematics/files/Effects/Nobels_odr1_overdrive.pdf)
  for input shaping, feedback clipping, shunt clipping and the Spectrum circuit.
- [Aion FX Andromeda](https://aionfx.com/app/files/docs/andromeda_documentation.pdf)
  for comparison with the stock diode configuration.
- [MaestrodiMusica, Nobels ODR-1 Natural Overdrive](https://www.tone3000.com/tones/nobels-odr-1-natural-overdrive-76980)
  for offline response measurements using the full-bass captures. No NAM
  files, network weights, recordings or third-party diagrams are included.

Product names identify the equipment studied. This is an independent model.
