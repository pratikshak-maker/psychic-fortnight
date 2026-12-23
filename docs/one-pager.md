# One-page note: Airtel Internet Support Voice AI

Pratiksha Kudtarkar, Section B. Mock API and mock data.

**What it does.** Verifies the caller, checks data, outage and line in that order, then gives one next step. It raises a ticket only after a clear yes and says where to reach a person when asked or stuck.

**In this folder.** [System prompt](system-prompt.md), tool JSON for [verify_account](verify_account.json), [check_outage](check_outage.json), [run_line_test](run_line_test.json) and [raise_ticket](raise_ticket.json) with the key removed, and the [test log](test-log.csv).

**Try it.** [Web call](https://pratikshak-maker.github.io/psychic-fortnight/). Bolna agent ID `8c94c156-54da-4e4a-9927-b699b654c075`.

**Stack.** Bolna, Deepgram Flux (Multilingual) speech to text, OpenAI GPT-4.1, Sarvam bulbul:v3 voice, Mesa mock API.

| Measure | Result |
|---|---|
| Tests | 4 passed, 2 failed, 15 not run, of 21. Runs so far used earlier prompt versions. Fixes for the failures are in this prompt and not retested yet |
| Reply delay, median | 1930 ms, over 35 turns in 4 live calls |
| Reply delay, worst | 9697 ms |
| Mock API checks | 14 of 14 passed (API only, not the voice agent) |
| Cost per AI call | Rs 18.8, measured: average $0.204 over 6 voice calls of 168 seconds, at Rs 92 per $ |
| Voice calls that got past the mobile number | 2 of 6 |
| Tool calls with correct parameters | 14 of 19. All 5 errors were in verify_account |
| Tickets raised only after a clear yes | 2 of 2 |
| Cost per human call | Rs 49, estimate |
| Phase 1 saving | Rs 5.6 lakh a month, projected at 50% containment |
| Break-even | About 43% containment |

**Limits.** Consent and call order are enforced by the prompt, not the API. The agent does not transfer calls: the instructor said on 23 December that a transfer is not required.
