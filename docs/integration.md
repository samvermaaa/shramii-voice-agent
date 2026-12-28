# Integration design: plugging into an existing booking platform

This is a design only. The repository runs a text simulation.

```mermaid
flowchart LR
    B["Booking platform<br/>(owns visits and slots)"] -- "1. webhook: visit.created,<br/>visit.changed" --> A["Voice agent API"]
    A --> J[("Job queue<br/>calls to make")]
    J --> W["Call worker<br/>(LangGraph)"]
    W <-- "2. start call, play text,<br/>key press and<br/>speech webhooks" --> T["Telephony + speech<br/>(Twilio or Exotel)"]
    W --> P[("PostgreSQL")]
    W --> M[("MongoDB")]
    W -- "3. confirm, cancel or move" --> B
    W -- "4. handoff case" --> H["Support team inbox"]
    H -- "decision" --> B
```

**Who owns what:** the booking platform stays the only owner of visits and slots. The agent asks it for a change and accepts a "no".

## APIs

| Call | Direction | Purpose |
|---|---|---|
| `GET /visits?date=` | agent to platform | Visits to confirm |
| `GET /slots?date=` | agent to platform | Free technician slots to offer |
| `PATCH /visits/{id}` | agent to platform | Confirm, cancel or move. Returns `409` if the slot is taken |
| `GET /waiting-list?date=` | agent to platform | Customers for freed slots |
| `POST /handoffs` | agent to support inbox | Reason, priority and transcript link |

## Webhooks the agent receives

| Webhook | From | Action |
|---|---|---|
| `visit.created`, `visit.changed`, `visit.cancelled` | platform | Add, update or drop the call job |
| `call.key_pressed`, `call.speech` | telephony | Continue the graph from its saved state |
| `call.status` (no answer, busy, failed) | telephony | Save the response, plan one more try |

## Database tables

PostgreSQL keeps `customers`, `technicians`, `visits`, `waiting_list`, `call_responses` and `final_schedule`, as in this repo. Three are added:

- `call_jobs`: visit, time to call, attempts, status
- `webhook_events`: event id with a unique key, so a repeated webhook is ignored
- `outbox`: updates still to be sent to the platform, saved in the same transaction as the decision

MongoDB keeps `calls` and `decision_logs`. LangGraph state is saved with a Postgres checkpointer, because each key press arrives as a separate request.

## Failure handling

| Failure | What happens |
|---|---|
| Customer does not answer | One more try later, then a human. The slot is held |
| Same webhook arrives twice | The unique event id makes the second one do nothing |
| Two calls want the same slot | The unique constraint accepts one. The other customer hears the free slots |
| Platform is down | The update waits in `outbox` and is retried with longer gaps, then an alert |
| Model is slow or down | Two tries, then a human. Key presses and safety words still work without the model |
| Speech is not understood | Ask once more, then a human |
| Worker crashes during a call | Restart from the saved state. If the line dropped, count it as an attempt |
| MongoDB is down | Bookings still work. Logs wait in the queue and are written later |

## Security and consent

Check the signature on every webhook. Keep keys in a secret store. Call only within allowed hours and only customers without the do-not-call flag. Hide phone numbers in LangSmith traces, and delete old transcripts on a schedule.
