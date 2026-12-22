#!/bin/bash
# OCR a book PDF into per-page TSV files (Arabic). Usage: ocr_book.sh BOOK.pdf FIRST_PAGE LAST_PAGE OUTDIR
# Produces OUTDIR/hi/p-NNN.png (page images), OUTDIR/bw/ (colour-stripped) and OUTDIR/tsv2/p-NNN.tsv
set -e
P="$1"; A="$2"; B="$3"; O="$4"
mkdir -p "$O/hi" "$O/bw" "$O/tsv2"
pdftoppm -scale-to-x 977 -scale-to-y 1540 -png -f "$A" -l "$B" "$P" "$O/hi/p"
python3 - "$O" <<'PY'
import glob,sys
from PIL import Image
import numpy as np
O=sys.argv[1]
for f in glob.glob(O+'/hi/p-*.png'):
    a=np.asarray(Image.open(f).convert('RGB')).astype(int)
    Image.fromarray(np.where(a.max(2)<120,0,255).astype(np.uint8)).save(f.replace('/hi/','/bw/'))
PY
export OMP_THREAD_LIMIT=1   # without this tesseract crawls when run in parallel
ls "$O"/bw/p-*.png | xargs -P4 -I{} sh -c 'n=$(basename {} .png); [ -s "'"$O"'/tsv2/$n.tsv" ] || tesseract {} "'"$O"'/tsv2/$n" -l ara --psm 4 tsv >/dev/null 2>&1'
echo done
