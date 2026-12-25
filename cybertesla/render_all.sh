#!/bin/bash
# render_all.sh DOSSIER plan... : calcule les plans par deux ; relancer reprend où le calcul s'est arrêté
cd "$(dirname "$0")"; O=$1; shift; mkdir -p "$O"
printf '%s\n' "$@" | xargs -P 2 -I{} sh -c "python3 shots.py {} --out $O/{} >> $O/{}.log 2>&1; echo fini {} \$(ls $O/{} | grep -vc tmp)"
