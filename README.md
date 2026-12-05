# wikisource

Transcriptions of the Nepalbhasa manuscripts of [Archive Nepal](https://www.archivenepal.org/search?size=n_100_n&filters%5B0%5D%5Bfield%5D=type&filters%5B0%5D%5Bvalues%5D%5B0%5D=Manuscript&filters%5B0%5D%5Btype%5D=all&filters%5B1%5D%5Bfield%5D=collection&filters%5B1%5D%5Bvalues%5D%5B0%5D=Nepalbhasa%20manuscripts&filters%5B1%5D%5Btype%5D=all), which stores them on [Wikisource](https://wikisource.org/wiki/Wikisource:Main_Page/%E0%A4%AE%E0%A5%81%E0%A4%96%E0%A5%8D%E0%A4%AF_%E0%A4%AA%E0%A5%83%E0%A4%B7%E0%A5%8D%E0%A4%A0/%E0%A4%A8%E0%A5%87%E0%A4%AA%E0%A4%BE%E0%A4%B2_%E0%A4%AD%E0%A4%BE%E0%A4%B7%E0%A4%BE)
(Category: Nepal bhasa), converted to Markdown for the [MEOBTIS](https://meobtis.github.io) index of Buddhist texts in Sanskrit.

The pages are manuscripts in Prachalit and Devanāgarī script digitised with UNESCO and the Asha Archives, transcribed
by volunteers (some by automatic transcription, some proofread). Of the 87 Index pages in the category, 57 have
transcribed pages and are converted here, one file per Index with its pages in order. Each file's front matter gives the Wikisource Index page, the scan where Wikisource names one, the number of pages and
their proofreading levels (Wikisource's levels 1–4; level 3 is proofread, level 4 validated).

Wikisource labels the whole category `new` (Nepal Bhasa), but the manuscripts are in several languages. For the 20
Buddhist texts the `language` field was assessed by reading samples: `sa` (Sanskrit: the *Āryatārābhaṭṭārikānāmāṣṭottaraśataka*,
*Pañcarakṣā*, *Amoghapāśahṛdaya*, *Nāmasaṅgīti*, *Dharmarājakathā*, *Kāraṇḍavyūha*, *Sudhanakumārāvadāna*,
*Uposadhāvadāna*, *Guṇakāraṇḍavyūha* and the *Grahamātṛkā* with other dhāraṇīs), `mixed` (Sanskrit with Newar glosses
or songs: *Caryāgīti*, Bali Rāja sambodhana) or `new` (Newar prose with Sanskrit verses: *Svayambhū Purāṇa*, Aṣṭamī
vrata kathā, Kapiśa and Vicitrakarṇī avadāna, the Vasundharā tales and vrata kathā, and a devotional song book). The
other 37 files are `unassessed`. Where a manuscript's own name is known it is the file's title; the Wikisource name
remains in `wikisource_index`. The automatic Nepali and English machine translations that Wikisource's transcription
adds after the manuscript text on a page have been removed (the count of passages in each file is
`machine_translations_removed`); they remain in the first commit. The pages Wikisource had left as unproofread OCR in
five of the Sanskrit and mixed texts (*Pañcarakṣā*, *Kāraṇḍavyūha*, *Uposadhāvadāna*, Bali Rāja, *Guṇakāraṇḍavyūha*;
195 pages, of which 192 changed) were re-read against the manuscript scans and rewritten; the front matter says
`proofread` and the corrections are in `errata/`. The manuscripts are in difficult hands (several of them Prachalit),
so some readings are uncertain, `…` marks illegible words, and the pages should still be checked by a second reader.

Each file has `buddhist: true` or `false`; the MEOBTIS index lists the Sanskrit
Buddhist ones.

See [CATALOG.md](CATALOG.md) for the list.

## Markdown layout

The files are written to be read as they stand, in the same way in every MEOBTIS source repository:

- A title, headings for chapters and sections, one paragraph per line, and one verse line per line with a blank line
  between stanzas.
- Section and verse numbers are kept. Line numbers, printed page numbers and manuscript folio numbers are left out;
  cite from the printed edition or the source.
- Words divided at a line end are joined.
- Ordinary Markdown: signs in the text that Markdown would read as markup are escaped with a backslash.

## Conversion

    python3 scripts/format_texts.py
    uv run --with aksharamukha==2.3 --python 3.12 scripts/transliterate.py

`format_texts.py` needs Python 3 and no other package; `scripts/readable.py` holds the rules shared by the MEOBTIS
source repositories and `scripts/layout.py` the steps shared by this script and its siblings. It converts the
Devanāgarī files that are still in the as-transcribed layout (front matter `plain: true`) and leaves the others as
they are, so a second run changes nothing. Manuscript lines are joined into paragraphs, also across a page break where
the text runs on; each verse closed by a number between double dandas is set apart, in lines where its dandas divide
it clearly; page markers and bare leaf numbers are removed. Machine translations that follow the manuscript text on a
page are removed, from the files listed in the script. Signs typed in a way that is not Devanāgarī spelling (a vowel
sign in two parts, U+093A for the anusvāra, a virāma beside a vowel sign) are put right. `data/front.tsv` holds front
matter assessed later. A leaf that stands in the scan where it cannot belong is set before the first page (an-94,
page 2; see the script).

`transliterate.py` (which needs the Aksharamukha package) then writes the romanised file of every Sanskrit or mixed
Buddhist text from the converted Devanāgarī, paragraph for paragraph and verse line for verse line. The scripts also
write `CATALOG.md`. To run them again after changing a rule, restore the transcribed files first
(`git checkout d855cc0 -- texts`).
