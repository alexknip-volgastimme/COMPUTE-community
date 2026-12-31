# FRAMESYNTH v3

By Alex Knip. This LLFX and its corresponding source are distributed under
[GPL-3.0-only](../../LICENSE). Build with the [Community SDK instructions](../../CONTRIBUTING.md)
using the slug `framesynth`. The Community release has ID `0x60000001`.
Presets referencing the experimental ID `0x4653594E` do not switch automatically.

The frame clock comes from COMPUTE FRAMERATE v2. The two headers below
use local include paths. Only license comments and notice references in
the headers have been adjusted.

- [math.h](https://github.com/alexknip-volgastimme/compute-blackbox/blob/184cd2b5e6ce0e58b5fcb85c197f5d1c18c2956c/modules/ettorebox/math.h)
  is the OpenPocket X single-precision DSP math library (GPL-3.0-only).
- [pitch.h](https://github.com/alexknip-volgastimme/compute-blackbox/blob/184cd2b5e6ce0e58b5fcb85c197f5d1c18c2956c/modules/pedal-effects/midimaschine/pitch.h)
  is the COMPUTE MIDIMASCHINE tracker (GPL-3.0-only). It adapts the edge-pair
  prediction, fractional timing and bitstream autocorrelation of
  [Cycfi Q](https://github.com/cycfi/q/tree/b813c798bd0c12e02c7b8f0abe4944fb17cb8458).
  The original MIT terms follow.

MIT License

Copyright (c) 2014-2026 Joel de Guzman

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
