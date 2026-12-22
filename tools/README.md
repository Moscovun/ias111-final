# Tools used to build the image crops

One-off scripts used for IAS 111. They have hard-coded paths and settings at the
top (scratch folder, page ranges, book-page offset, question files): edit those
before reusing them for another course.

- `ocr_book.sh`: render a book PDF to images and OCR every page (tesseract, Arabic).
- `locate_book.py`: match each question to the book lines that answer it, using the
  OCR text. Writes `loc_m.json` with a confidence score per question. Check low-confidence
  matches (< 0.3) by hand and drop the ones that are wrong.
- `crop_book.py`: cut the matched lines out of the page image into `bk/<id>.webp`
  (red bar marks the lines) and write the page/position map used as `bk.json`.
- `crop_olds.py`: find each question's table cell in the old exam answer-sheet PDFs
  (by the question number) and cut it into `od/<id>.webp`; writes `od.json`.
- `check_answers.py`: read the answer colour (red/highlighted) on the old sheets and
  compare it with the transcribed answers, to catch typing mistakes.

Needs: poppler-utils (pdftoppm, pdftotext), tesseract with the `ara` language, Python
with pillow, numpy, pymupdf.
