# Airtel Internet Support Voice AI

A voice agent that answers "my internet is not working" calls, finds the cause and gives one clear next step. Built on Bolna by Pratiksha Kudtarkar, Section B, for Mesa School of Business MRS #4.

Student project with a mock API and mock data. Not affiliated with or endorsed by Airtel.

## Problem
Many "no internet" calls have a simple cause: an area outage, used-up data or a loose cable. A person still spends time verifying, checking and logging each one.

## How it works
```mermaid
flowchart LR
  C[Caller] --> S[Speech to text<br/>Deepgram Flux Multilingual]
  S --> L[LLM and call state<br/>GPT-4.1 on Bolna]
  L --> T[Text to speech<br/>Sarvam bulbul:v3]
  T --> C
  L <--> A[Mesa mock API<br/>4 tools]
```

```mermaid
flowchart TD
  V[verify_account] -->|fails twice| H[No details shared<br/>point to human support]
  V -->|verified| D{Data left?}
  D -->|0 GB| R[Say data used and plan date<br/>how to recharge]
  D -->|yes| O[check_outage]
  O -->|outage| E[Say cause and expected fix time]
  O -->|no outage| L[run_line_test]
  L -->|fault| F[Read the self-fix]
  L -->|ok| Q{Still down?}
  F --> Q
  Q -->|no| X[Close]
  Q -->|yes| Y{Clear yes to<br/>ticket summary?}
  Y -->|yes| K[raise_ticket<br/>read ID and SLA]
  Y -->|no| X
```

## Files
| Path | What it holds |
|---|---|
| [prompts/system-prompt.md](prompts/system-prompt.md) | The agent's full system prompt |
| [tools/](tools) | Four Bolna tool JSON files, class key replaced with a placeholder |
| [evals/eval-set.csv](evals/eval-set.csv) | 21 test cases with expected tool calls and prohibited actions |
| [evals/test-log.csv](evals/test-log.csv) | Results of real calls and chats |
| [evals/api-check.csv](evals/api-check.csv) | Mock API checks. These test the API, not the voice agent |
| [docs/](docs) | Setup, business case, requirements and submission checklists |
| [Airtel_One_Pager/](Airtel_One_Pager) | Prompt, tool JSON, test log and one-page note together |
| [pitch/](pitch) | Pitch deck and the script that builds it |
| [index.html](index.html) | Web-call page for GitHub Pages |

## Tools
| Tool | Request | Called when |
|---|---|---|
| verify_account | GET /telecom/accounts: mobile, account_last4 | First, once the caller gives both |
| check_outage | GET /telecom/outages: pincode | Verified and data left is above 0 |
| run_line_test | POST /telecom/line-test: mobile | No outage and still not working |
| raise_ticket | POST /telecom/tickets: mobile, issue, priority, summary | After a clear yes to the summary |

## Setup
1. Save the class key in `private/class_key.txt`. Git ignores that folder.
2. Run `python scripts/agent.py check`. It validates the tools, scans for keys and writes ready-to-paste tools to `private/`.
3. Follow [docs/agent-studio-setup.md](docs/agent-studio-setup.md), or run `python scripts/agent.py deploy --clipboard` with your Bolna key copied. The script does not save it.

Needs Python 3.10 or later. The deck also needs `pip install python-pptx`.

## Test
- `python scripts/agent.py api` checks every mock API branch.
- Run the calls in `evals/eval-set.csv` and record each result in `evals/test-log.csv`.
- `python scripts/agent.py calls` pulls latency and cost for real calls from Bolna.

## Guardrails
- No account details and no other API tool before verification.
- No line test during an outage or when data is used up.
- No ticket without a clear yes to the exact summary. "Maybe" is not a yes.
- One ticket per problem. Repeating the ID never creates another.
- Two tool failures in a row end the checks. The agent says where to reach a person and guesses nothing.
- The agent never promises a transfer or callback.
- Every tool sends `X-Mesa-Soft-Errors: 1`, so the agent can read the reason for a failure.

## Known limitations
- These rules live in the prompt and tool descriptions. The mock API does not enforce consent or verification order, so a production version should enforce both on the server.
- No live transfer. The instructor said on 23 December that it is not required. The agent gives a two-sentence summary and points to the official app or website. A real rollout should add Bolna Transfer Call.
- The mock API saves nothing and has no slow or HTTP 500 record. Failures are tested with a wrong key on a copy of the agent.
- With a wrong path, the API still returns HTTP 404 even with the soft-errors header.
- Language is set to English in speech to text. Hindi switching is test T17.
