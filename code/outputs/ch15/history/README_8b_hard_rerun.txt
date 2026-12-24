Why six files here are prefixed old_body_
==========================================

The three 8B hard-schema `firstgoal` arms under tags r1, r2 and r3 were
measured before ch15_hard_tools.py honoured the `language` and `extracts`
arguments it advertises to the model. Those three runs are the only arms
in this chapter whose tool result would differ under the corrected
function: the 8B asked for results=5, and the old body could return no
more than the three articles ch03_tools.wikipedia_search fetches, so it
silently delivered three where the model had asked for five. Every other
usable search_articles call in the chapter asked for one article in
English with extracts, which both bodies answer with the same bytes.

The three arms were rerun on November 17, 2026 against the corrected
function, under the same tags, so the chapter's tables and the printed
code agree. These six files are the superseded measurements, kept because
nothing measured in this book is deleted.
