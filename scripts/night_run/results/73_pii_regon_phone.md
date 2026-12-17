# 73_pii_regon_phone

Status: done. Start 11:20, end about 11:35 (2026-12-17).

## Done
- REGON: `valid_regon` was checked, not changed. Weights 8,9,2,3,4,5,6,7 (9 digits) and
  2,4,8,5,0,9,7,3,6,1,2,4,8 (14 digits) are correct, remainder 10 gives 0, and a 14-digit number also
  needs a valid 9-digit head. New tests build vectors with an independent implementation of the
  algorithm (6 nine-digit bases, a base whose remainder is 10, 3 fourteen-digit numbers, every wrong
  check digit rejected, bad head rejected, wrong lengths).
- Phone: `valid_phone_pl` now follows the number plan: mobile prefixes 45,50,51,53,57,60,66,69,72,73,78,79,88;
  landline area codes (12,13,14,15,16,17,18,22,23,24,25,29,32,33,34,41,42,43,44,46,48,52,54,55,56,58,59,
  61,62,63,65,67,68,71,74,75,76,77,81,82,83,84,85,86,87,89,91,94,95); toll-free 800/801 and 70x.
  Before it accepted any number starting 2-8.
- Decision: the area-code list is from my knowledge of the Polish plan, not checked against an official UKE table.
- Changed an existing test: `123 456 789` was asserted invalid, but 12 is the Krakow area code, so the number
  now passes; the assertion uses `100 456 789` instead.

## Tests
- `test_pii_regon_phone.py` 41 passed; `test_documents_pii.py` and `test_pii_merge_overlaps.py` passed
  (the live Presidio tests in them ran in the same run: 54 passed together with the first version).
- Pylint 10.00/10 for pii.py and the new test file.

## Not done / follow-ups
- Live Presidio detection was not re-run on a text with invalid mobile numbers after the change, only the
  tests above.
- Verify the area code list against the UKE numbering plan.

No packages installed. No network use.
