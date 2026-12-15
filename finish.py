#!/usr/bin/env python3
# Copyright (c) 2026 Giovanni Brees. Free to use, not for resale: see LICENSE.
"""Finishing pass for AI footage (docs/REALISM.md recipe): soften AI micro-sharpness, film-like curve with a soft shoulder, slight
desaturation, mild vignette, temporal grain last. ffmpeg only. The soundtrack of the input is kept as it is.
Usage: python3 finish.py in.mp4 out.mp4 [crf]"""
import sys, subprocess
def chain(grain=7):
    # halation is left out until it is built in float RGB (the ffmpeg version tinted the whole frame)
    return ("[0:v]gblur=sigma=0.45,curves=master='0/0.012 0.25/0.238 0.5/0.5 0.8/0.83 1/0.97',eq=saturation=0.88,"
            f"vignette=angle=PI/8,noise=c0s={grain}:c0f=t+u:c1s=2:c1f=t+u:c2s=2:c2f=t+u,format=yuv420p[v]")
def finish(src, out, crf=16, extra_inputs=(), extra_maps=('-map', '0:a?', '-c:a', 'copy')):
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', src, *extra_inputs, '-filter_complex', chain(), '-map', '[v]', *extra_maps,
           '-c:v', 'libx264', '-preset', 'medium', '-tune', 'grain', '-crf', str(crf), out]
    subprocess.run(cmd, check=True)
if __name__ == '__main__':
    finish(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 16)
