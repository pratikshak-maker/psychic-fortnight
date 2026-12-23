# Business case

No Airtel internal data was used. Every figure is sourced or marked as an estimate.

| Input | Value | Basis |
|---|---|---|
| Support calls per month | 83.3 lakh | 100 million+ a year, [Airtel press release, Feb 2023](https://www.airtel.in/press-release/02-2023/airtel-deploys-ai-powered-speech-analytics-solutions-for-customer-service-transformation-with-nvidia), divided by 12 |
| Share about internet not working | 20% | Estimate. No public figure found |
| Cost of one agent seat per month | Rs 60,000 | Midpoint of Rs 20-40 lakh for 50 seats, [Acefone, 2026](https://www.acefone.com/blog/bpo-cost-to-start-run-a-50-seat-call-center/) |
| Calls per seat per month | 1,232 | Estimate: 22 days x 8 hours x 70% busy, 6 minutes per call |
| Human cost per call | Rs 49 | 60,000 / 1,232 |
| AI call length | 168 seconds | Measured: average of 6 voice test calls, 23 December 2026 |
| AI cost per call | Rs 18.8 | Measured: average $0.204 in Bolna Call History, at Rs 92 per $ ([Bolna lists Rs 5.52 as 6 cents](https://www.bolna.ai/pricing)). Replaces the first estimate of Rs 16.56 |
| Containment | 50% | Pilot target, not a result |

"Contained" means the caller was told the outage or data cause, fixed the fault, or got a ticket, with no human on the call.

## Formulas
- Eligible calls = total calls x internet-support share
- AI-contained calls = eligible calls x containment
- AI-model cost = AI cost on all attempted calls + human cost on escalated calls + fixed monthly cost
- Monthly saving = human baseline - AI-model cost
- Payback = one-time cost / monthly saving

## Result
| | Phase 1: 10% of eligible calls | All eligible calls |
|---|---|---|
| Eligible calls per month | 1.67 lakh | 16.67 lakh |
| Human baseline | Rs 81.7 lakh | Rs 816.7 lakh |
| AI cost on every call | Rs 31.3 lakh | Rs 312.8 lakh |
| Human cost on the 50% escalated | Rs 40.8 lakh | Rs 408.3 lakh |
| Fixed monthly cost (estimate) | Rs 4 lakh | Rs 10 lakh |
| **Monthly saving, projected** | **Rs 5.6 lakh** | **Rs 85.5 lakh** |
| One-time cost (estimate) | Rs 40 lakh | Same build |
| **Payback, projected** | **7.2 months** | Not claimed |

## What decides it
Phase 1 breaks even at about 43% containment: (18.8 / 49) + (4 / 81.7). Below that the agent costs more than it saves. That is why containment is the pilot's go/no-go metric.

Escalated calls are counted twice on purpose: once as AI cost, once as human cost. No saving is claimed for shorter human calls after a handoff.
