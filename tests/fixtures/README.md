# Offline test fixtures

These files supply request and response examples for the SDK tests. Tests read
them without connecting to LingXing.

A response file with `source: local_raw` contains a reviewed derivative of a
saved response, not the original response. Synthetic fixtures should be
identified separately; they test SDK behavior, not claims about LingXing.
Where a manifest supplies filenames and hashes, the tests verify the referenced
files before replaying their responses.

Keep wire keys, types, missing versus null values, list order, and the
relationships the tests exercise. Never include credentials, original business
responses, private contact data, or signed URLs in this directory.
