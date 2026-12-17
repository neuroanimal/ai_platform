Keep README scenarios and the demo page in sync.
- `scripts/build_demo_page.py` in ai_platform: reads the README scenario sections (task 53) and renders
  the code cards of the Pages demo page (the screenshots and layout from task 54 stay as they are),
  so a README change can regenerate the page. Use it once, diff against the current page, keep content
  equivalent. Document the command in README and the Pages repo README.