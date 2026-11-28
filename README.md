# Minitree Records – cover generator

Big-letter album covers (two giant letters, artist + title bottom-left), 3000×3000 PNG, ready for distributors.

## Automatic (recommended)
Add a line `,,,Artist,Title,` to `covers.csv` (or let the daily job read the site catalogue via the repo variable `CATALOGUE_URL`). GitHub Actions picks unused letters + colours and commits the PNG to `covers/`.

## Manual

```bash
pip install pillow numpy
python cover.py LR "#8E3A1F" "#EDE4D3" "LYR" "Rituals" LYR_Rituals.png
python cover.py --csv covers.csv --outdir out/      # whole collection
```

CSV columns: `letters,bg,fg,artist,title[,file]`

## Rules of the collection
- Letters: artist initials (first name + surname); one-word names → first + another strong letter (VENN → VN). Avoid narrow pairs with I; avoid duplicates already in the collection.
- Two colours only: dark/saturated background + light letters (or the reverse).
- Font: Archivo variable (SIL OFL, free) in `fonts/`. The script picks the width so the pair fills the square; the 2nd letter bleeds off the right edge.

## Released covers
| Letters | Artist | Title | bg | fg |
|---|---|---|---|---|
| LR | LYR | Rituals | #8E3A1F | #EDE4D3 |
| SK | Satski | Korason | #1E4D5C | #F0DDB0 |
