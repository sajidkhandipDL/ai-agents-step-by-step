Why two cpu_floor files here are prefixed adhoc_
=================================================

The first measurements of Section 15.8 were made by a command typed at
the prompt rather than by a script kept in `code/`. Every number in this
book has to be reproducible from a listing the reader can run, and those
two files were not, so `code/ch15_cpu_floor.py` was written to do exactly
what that command did, and both files were measured again with it on
November 17, 2026.

These two are the earlier measurements, kept because nothing measured in
this book is deleted. Section 15.8 cites the files the script wrote.

Why three more are prefixed uncapped_
=====================================

The first run of `ch15_cpu_floor.py` let each model stop when it wanted
to. The 4B model writes the same 372 tokens every time, but the 0.6B
model wrote 771 tokens in one arm and ran to 40,960 in another, and the
1.7B wrote about 1,490. Tokens a second falls as the context window
fills, so arms of different lengths cannot be compared, and those rows
would have put a long 0.6B run beside a short 4B one and called the
difference hardware. The script now sets `num_predict`, every arm writes
the same number of tokens, and it says so out loud when one does not.
These three files are that first, uncapped run.
