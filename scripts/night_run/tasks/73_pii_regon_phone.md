TODO "Open points": PII - REGON 9 and 14 checksum validation exists? verify both against official test
vectors you construct from the algorithm (weights 8,9,2,3,4,5,6,7 and the 14-digit weights); Polish phone
numbers have no checksum - add stricter number-plan rules (mobile prefixes 45,50,51,53,57,60,66,69,72,73,78,79,
88; landline area codes) to cut false positives, with tests of valid/invalid examples.