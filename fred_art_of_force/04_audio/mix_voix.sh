#!/bin/sh
# Cale les prises sur le storyboard (45 s) avec le rendu « cinéma » : graves
# pleins, aigus aérés, légère réverbération, compression douce.
# Usage : mix_voix.sh DOSSIER_PRISES SORTIE.wav [numéro_de_prise]
set -e
D=$1; OUT=$2; P=${3:-1}
T="silenceremove=start_periods=1:start_threshold=-45dB,aresample=48000"
ffmpeg -y -v error \
 -i "$D/S1a_p$P.wav" -i "$D/S1b_p$P.wav" -i "$D/S2_p$P.wav" -i "$D/S3a_p$P.wav" -i "$D/S3b_p$P.wav" \
 -i "$D/S3c_p$P.wav" -i "$D/S4a_p$P.wav" -i "$D/S4b_p$P.wav" -i "$D/S5a_p$P.wav" -i "$D/S5b_p$P.wav" \
 -filter_complex "
 [0]$T,adelay=2600[a];[1]$T,adelay=5300[b];[2]$T,adelay=10000[c];
 [3]$T,adelay=16700[d];[4]$T,adelay=19600[e];[5]$T,adelay=22600[f];
 [6]$T,adelay=28500[g];[7]$T,adelay=34500[h];[8]$T,adelay=41000[i];
 [9]$T,adelay=42200[j];
 [a][b][c][d][e][f][g][h][i][j]amix=inputs=10:normalize=0:duration=longest,
 highpass=f=65,bass=g=2.5:f=130,equalizer=f=350:t=q:w=1.2:g=-1.5,treble=g=2:f=9000,
 acompressor=threshold=-20dB:ratio=2:attack=20:release=200,
 aecho=0.9:0.5:43|71|113:0.10|0.07|0.05,
 apad=whole_dur=45,atrim=0:45,loudnorm=I=-18:TP=-2:LRA=11[o]" \
 -map "[o]" -ar 48000 "$OUT"
