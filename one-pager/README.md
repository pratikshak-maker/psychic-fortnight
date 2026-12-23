# One-page note: Airtel Internet Support Voice AI

Pratiksha Kudtarkar, Section B. Mock API and mock data.

**What it does.** Verifies the caller, checks data, outage and line in that order, then gives one next step. It raises a ticket only after a clear yes and says where to reach a person when asked or stuck.

**In this folder.** System prompt, four tool JSON files (key removed), test log.

**Stack.** Bolna, Deepgram Flux (Multilingual) speech to text, OpenAI GPT-4.1, Sarvam bulbul:v3 voice, Mesa mock API.

| Measure | Result |
|---|---|
| Tests passed | Pending live tests |
| Latency, median | Pending live tests |
| Latency, worst | Pending live tests |
| Mock API checks | 14 of 14 passed (API only, not the voice agent) |
| Cost per AI call | Rs 16.56, estimate: 3 minutes at Rs 5.52 |
| Cost per human call | Rs 49, estimate |
| Phase 1 saving | Rs 9.2 lakh a month, estimate at 50% containment |
| Break-even | About 39% containment |

**Limits.** Consent and call order are enforced by the prompt, not the API. The agent does not transfer calls: the instructor said on 23 December that a transfer is not required.
