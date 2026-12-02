Run backend regression tests from the project folder:
python3 -m unittest discover -s tests -v

Browser evidence is in reference/browser-audit.json,
reference/accessibility-audit.json and reference/final-feature-checks.json.
Browser test scripts were run with Playwright, Chrome and axe-core4.10.3.
They use a temporary browser profile and synthetic user input.
The project does not need these packages to run normally.

To rerun browser journeys, install Node.js, Playwright and Chrome.
Set PLAYWRIGHT_MODULE to the full path of the Playwright package directory
and CHROME_EXECUTABLE to a Chrome/Chromium executable path, then run:
node tests/browser_journeys.js

Start the app on port18766 first, or set IK_TEST_URL to its base URL.
Browser tests should run in a disposable browser profile; they manipulate
local demo state, including pantry, saved recipes and the meal plan.
Mocked AI responses validate transport/context only, not real provider quality.

Final preview-to-live AI journey (uses real free local model):
Start the app on its normal port8765, then run:
node tests/final_ai_journey.js
PLAYWRIGHT_MODULE and CHROME_EXECUTABLE can be set as above.
This opens a disposable browser profile, transfers a preview question to the
running app and records source, guidance and real-model results separately.
It does not use a paid API or the developer's private API key.
