# 58_readme_pages_sync

Status: done. Start 01:42, end about 01:50 (2026-12-17).

- `scripts/build_demo_page.py` already rendered the code cards from the README (task 53/54). Ran it into /tmp with the
  existing assets: output is byte-identical to the published `ai_platform/index.html` (diff 0 lines), so content is equivalent.
- Fix: the script now creates the output directory (it failed on a missing one).
- Documented the command in the ai_platform README (section "Regenerating the demo page") and in the Pages repo README.
- Pages repo README edited but NOT committed (other repo, not pushed); page itself unchanged, nothing to publish.
- No packages installed. Commit: 4aa58a7.
- Follow-up: commit the Pages README change in neuroanimal.github.io.
