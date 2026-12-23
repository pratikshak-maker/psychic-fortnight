# Requirements, grading and tests

| Points | Area | Built in | Tests |
|---|---|---|---|
| 25 | Working agent, link opens | Agent Studio, index.html | T01, T02, T03, T13 |
| 20 | Right tool, right parameters, consent | tools/, prompt steps 1 to 5 | T01, T06, T08, T12, T15, T19 |
| 15 | Conversation and edge cases | prompt: speaking, handoff, other requests | T04, T05, T07, T11, T14, T16, T17, T18, T20 |
| 10 | Latency and reliability | pre_call_message, tool failure rules | T09, T10 |
| 20 | Pitch and business case | pitch/, business-case.md | Not applicable |
| 10 | Proof, risks, pilot | test-log.csv, slides 7, 9 and 10 | All |

## Where the sources differ
| Topic | Decision |
|---|---|
| Rubric in the Day Brief differs from the case study | Case study rubric used, as it is specific to Airtel |
| Day Brief asks for a notify action | Not built. The Airtel pack has exactly four tools and no notify endpoint |
| Case study's raise_ticket description includes "or a human" | Changed. A request for a human goes to Transfer Call, as in test 7 |
| Submission sheet or form | Google Form, per the latest exam email |
