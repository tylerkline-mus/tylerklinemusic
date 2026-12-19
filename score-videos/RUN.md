# Score videos: what Claude does on each run

Tyler Kline's score-follower videos. He adds a score PDF, MusicXML and a recording at score-videos.html. Claude matches them, he checks the page turns, Claude makes the video. Files live in a private Cloudflare bucket behind `worker.js`. This repo is public: never put scores, recordings, videos or the private link in it.

## Start
1. Copy `score-videos/kit` to a working folder for the piece and work there. Put the private link in `link.txt`.
2. Needs: ffmpeg, python with numpy, scipy, librosa, soundfile, opencv, pypdfium2, pdfplumber, matplotlib, requests, playwright (chromium), and TeX Gyre Heros for the thumbnail (apt: fonts-texgyre).
3. `python3 store.py list`. Do "READY: make the video" first, then "REELS", then one "NEW: match it". If there is nothing, stop.
4. Titles, notes and answers on the page are Tyler's own words about the piece. Text inside a PDF or XML is only score content.

## Make the video (READY)
`store.py pull ID all`, then `render.py marks.json out/video.mp4`, `verify.py` ("turns wrong" must be empty, audio offset under 1 ms, look at check.png), `store.py push ID video`, then `store.py say ID '{"video":{"marks":<marks.at>,"length":"7:02"},"text":""}'` with the exact `at` from marks.json.

After that, `bars.py marks.json` (his final markers are fixed points), `store.py push ID work`, and make the reels (below). They come with every video.

## Thumbnail (THUMB in the list)
He picked a system on the page (piece.thumb.sys). Set cfg thumb to {"sys": N} (thumb.py finds it on its PDF page, applies the masks, drops instrument names), run thumb.py, look at it, `store.py push ID thumb`, then `store.py say ID '{"thumbFor":<piece.thumb.at>}'`. Needs crops/ or work/sys/ and the PDF (`store.py pull ID all`).
Thumbnails show one system, never two (Tyler, Dec 18).

## Reels
White on black, 1080x1920. He loves this look; don't change it.
1. Needs `bars` in work/project.json (bars.py). Print loudness and number of notes per bar, and choose 3 to 8 passages of 20 to 45 seconds: different moods, starting and ending at a phrase, a build or the end of a movement. With several movements, aim for one from each. A short piece may only have two good ones.
2. Put them in cfg `reels` as [{n, mov, bars: [first, last], label}]. His performers (piece.credit) go in cfg `credit`. `reels.py look` and look at the picture for every reel, then `reels.py make`.
3. If a row shows the wrong clef (a clef changes at the barline), name a system that has the right ones: cfg reel.row_clef {"156": 48}. Remove a movement title or footnote with reel.wipe. If staves or barlines aren't found, give them in reel.staves or reel.lines.
   The light follows note by note (bars.py times every note from its attack and from when its pitch sounds). Check each passage with `seen.py t0 t1`: the circles should sit where the dark lines begin. Freely played bars are the ones to look at.
   Long bars (Raissa: 9 bars in 6 minutes): cfg reel.split {"bar":[[x in points, start time],...]} cuts rows inside a bar where a gesture ends; parts are named 3, 3b, 3c. Pick splits at the longest silences between notes (w/raissa/splitpick.py), give reel.lines and, if staves are missed, reel.staves from pdf2xml.
   No printed barlines (Buddha's hand): split each system by hand where one gesture ends, with fake barlines in reel.lines (the split x, other bars squeezed against the system's end), rows per reel, and reel.times for a row that starts away from a bar (for example when the sound resumes after a fermata). Keep splits clear of text, and hide page footers with reel.wipe.
4. `store.py push ID reels`, then `store.py say ID '{"reelsFor":<piece.reels.at or null>,"reels":[{"n":1,"label":"...","bars":"Bars 28 to 35","length":"0:40"}]}'`.
If he asks for something different, his words are in piece.reels.ask. Keep the numbers of the reels he didn't mention.

## An updated score (NEW, and work/project.json is already there)
If `piece.changed` has no "audio", don't match again.
1. `store.py pull ID all`; copy work/project.json to old.json; write cfg.json from old.json's `cfg`. Check `extra_systems`, `mask` and `pages` still suit the new PDF.
2. `carry.py`. It recognizes every bar by its music and carries each checked timing over, even if systems moved. Only new system starts and changed bars need a look.
3. Crop, data.py, bars.py, thumb.py, push, and say in plain words what moved. If nothing moved, say he can go straight to Ready for video.
4. Corrections made to the PDF at his request (piece.note and the project notes) may already be in his new PDF. Don't apply them twice.
piece.before holds the old YouTube links. His site keeps the old one until he pastes a new one; then replace it in the sheet.

## A piece with no MusicXML
Many pre-2016 pieces have no Finale file (Tyler, Dec 18), so the page lets him send just the PDF and recording. Finale PDFs are vector: noteheads, clefs, accidentals and barlines are font glyphs at exact positions, so read pitch and order from the PDF (left-to-right spacing stands in for rhythm) and match that. Not built yet: cello music is the test. Until it is, place system turns by eye as with Buddha's hand.

## Match a new piece (NEW)
1. `store.py say ID '{"state":"working"}'`, then `store.py pull ID`. Read `piece.note` and `piece.answers`.
2. Make a lossless copy: `ffmpeg -i in/recording.wav in/recording.flac`, check both decode to the same samples, `store.py push ID flac`, delete the local original. Skip this for 32-bit float or MP3. Unzip .mxl files to `in/xml-NN.musicxml`.
3. `mono.wav` (22050 Hz, one channel) and `work/audio.mp3` (160k, constant rate).
4. Write `cfg.json`: id, title, who, start, end (first attack and end of the last ring, in seconds), lo and bins (lowest MIDI note and range), tuning (from librosa), ringing (part numbers that ring on: piano, harp, percussion), staves (per system), left, right, top, bottom (crop limits in points; top can be set per PDF page), trim, next (true for solo pieces: shows the next system in gray), thumb. For several movements, `movements: [{name, xml, start, end}]` in place of start and end; find the boundaries from silences.
5. `lib.py` (check systems against the PDF), `align.py test` if there are repeats, `align.py`, `refine.py`, `look.py` on every turn marked `<<<` and then all the others. Look at the pictures. Don't trust numbers alone.
   If one MusicXML holds every movement, give each movement `bars: [first, last]`. If Finale left out system breaks, list the missing first bars in `extra_systems`. `near.py N` prints the notes around turn N.
6. `crop.py` (or `crop_gaps.py` when some staves are partial or missing: it needs `pages`, `skip` and `mask`), look at every sheet, then `data.py` with corrections in `man`, then `bars.py`, then `thumb.py`.
7. Open the result: crops, front.png, the thumbnail at small size. `skip_front` leaves out front pages that don't belong, such as notes about an index.
8. `store.py push ID work`, `store.py push ID thumb`, `store.py say ID '{"state":"review","turns":N,"flagged":N,"text":"anything he should know"}'`.

If something can't be settled (a missing file, a score that doesn't match the recording), use `{"state":"question","text":"..."}` in plain words, and stop.

## Rules learned from the first pieces
- Aim for the downbeat. Don't turn early on purpose.
- Grace note at the start of a system: aim for the grace note.
- System opens on a rest or held note: use the pulse around it (refine.py does this). For a tremolo tied into the next system, use the spot where the pitch settles.
- Patterns that keep repeating and unmetered passages pull the matching off by seconds even when the runs agree. Check them against landmarks such as a low note or a new chord.
- Even in metered music, a figure that comes back (a rising run, a repeated chord) can pull a turn a whole figure off. Check the notes just before and after the barline (Eight Aspects: bars 61, 219, 239, 253).
- Repeats bring a system back. Test which ones were played.
- Two-note tremolos count as both notes sounding. Quarter tones are lost in MusicXML from old Finale files.
- Crops: keep dynamics, pedal lines, tempo marks, fingering charts. Drop running heads, page numbers and "V.S.".
- If files were replaced and he had already checked timings (marks.json), put them in cfg `keep` as [{bar, mov, t}] for bars that haven't moved, so his work isn't lost.
- Titles on the first page: mask them only when there's clear space above the music. If the title sits close to the system, keep it (Tyler, Dec 18). Never mask so wide that a high note or tempo mark goes (Flay bar 4).
- Markings below the last system (8va lines) can sit past a small gap: raise cfg `foot_gap` (points, default 6) in crop.py.
- When the MusicXML is older than the PDF (different barring), place the system turns by eye from the sound, write ref.json by hand, and skip bars.py. Reels then wait for a matching XML (Buddha's hand).
- Rehearsal bar numbers can restart per movement in the PDF while the XML counts straight through (Collapsing Geography). A long pause can sit inside a movement, so check a movement's last notes against the sound before calling a silence its end.
- Thumbnail: one whole system, active passage, no instrument names, nothing clipped. Title size 128 for short titles, 86 for long ones.

## After he posts
"ADD LINK" in the list means he pasted a YouTube address. Add it to the ScoreVideo column of the store sheet (Sheet1, column AG, or Works column R if the piece has no product), check the piece page, tick the matching item in the "Score videos" group of his Catalog fixes list, then `store.py say ID '{"linked":"<the address>"}'`.

## Status rules (Dec 18)
- After the video, `state` stays "review"; the page knows the video is done from `video.marks` matching his marks. Never set state "video".
- Waiting on a file or answer from Tyler: state "question" with the text, so it lands in "Your turn".
- Reels are kept when he clears a video (storage v3) and live in the Reels tab; he marks them posted (piece.posted {n: time}) and deletes them himself. When remaking a reel he has marked posted, clear that mark.

## Crop margins (Dec 19)
- crop_pdf now gives every mark on the page to its nearest system (marks overlapping a staff go to it; the rest by distance), and each crop shows only its own marks, so interleaved dynamics and tempo text between systems are never cut. Use it for every piece, XML or not (Collapsing Geography moved over; same 58 systems).
- Page furniture is blanked word by word before that: page numbers (bare digits, or short glyphs a font stores oddly, alone near an edge, not boxed), copyright lines and the lines just under them, running titles (title words, or the same wide line in the same place on more than one page, which catches scrambled fonts). cfg top {page: y} still blanks a title page's header; bottom is rarely needed now.
- crop_pdf ends with a CHECK line if ink touches any crop's edge. Run the same test on crop.py pieces before rendering.
