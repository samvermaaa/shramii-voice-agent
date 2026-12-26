# Voice agent for confirming repair visits

An agent that calls customers, confirms tomorrow's repair visit, collects details and updates the technician schedule. It is a **text simulation with mock data**. No real calls are made.

- [Flow diagram](docs/flow.md)
- [Integration design](docs/integration.md)
- [Results for the 8 test cases](docs/test-results.md)
- [10 training samples (JSONL)](data/training_samples.jsonl)
- [LangSmith traces](#langsmith-traces)

## Setup

You need Python (tested on 3.14), a [Google AI Studio key](https://aistudio.google.com/apikey) and a [LangSmith key](https://smith.langchain.com).

**1. Start PostgreSQL and MongoDB**

With Docker:

```
docker compose up -d
```

On Windows without Docker, this downloads portable copies (about 1 GB) into `.local` and installs nothing:

```
powershell -ExecutionPolicy Bypass -File scripts\local_dbs.ps1 start
```

**2. Install the packages**

```
python -m venv .venv
.venv\Scripts\activate          (Mac or Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

**3. Add the keys.** Copy `.env.example` to `.env` and fill in `GOOGLE_API_KEY` and `LANGSMITH_API_KEY`.

**4. Run it**

| Command | What it does |
|---|---|
| `python -m voice_agent reset` | Creates the tables and loads fresh mock data |
| `python -m voice_agent call 1` | You play customer 1. Press Enter alone for silence |
| `python -m voice_agent cases` | Runs the 8 test cases and writes the results file |
| `python -m voice_agent day` | Calls all 10 customers, then fills free slots from the waiting list |
| `python -m voice_agent schedule` | Tomorrow's schedule by technician (PostgreSQL) |
| `python -m voice_agent handoffs` | Cases sent to a human (MongoDB) |
| `python -m voice_agent document 7` | The saved MongoDB document for one visit |
| `pytest` | Tests on the real databases with a fake model. No keys needed |

"Tomorrow" is set when the data is loaded, so run `reset` again on a new day.

## How it works

| Part | File | Uses a model? |
|---|---|---|
| Calling agent | `voice_agent/graph.py` | No, key presses are plain rules |
| Detail agent | `voice_agent/graph.py`, `voice_agent/model.py` | Yes, turns Hindi or English text into JSON |
| FAQ answers (RAG) | `voice_agent/model.py`, `data/faq.md` | Yes, embeddings and an answer from the 3 closest entries |
| Decision agent | `voice_agent/graph.py`, `voice_agent/waiting_list.py` | No, plain rules, each with a one-line reason |
| Safety and do-not-call words | `voice_agent/safety.py` | No, they run before the model |

The model is used only to understand language. Rules decide everything that changes a booking, so the same input always gives the same decision and every reason can be checked.

Some choices worth knowing:

- **The latest answer wins.** A "1" followed by "I will not be home" no longer counts as confirmed.
- **Danger goes to a human at once.** Words like "burning smell" or "जलने की बदबू" are caught before the model runs, and the model is a second check.
- **Do not call is permanent.** The flag is saved on the customer, and the calling agent checks it before every call. It does not cancel the visit, because the customer did not ask for that.
- **Unknown answers are admitted.** If the FAQ does not have the answer, the agent says so and a human gets the question. The visit can still be confirmed.
- **If the model fails, a human takes over.** The slot is held.

## Why two databases

**PostgreSQL holds the facts that must be exactly right:** customers, visits, technicians, waiting list, call responses and the final schedule. They have a fixed shape and are linked to each other. PostgreSQL can enforce rules on them and change several rows together or not at all.

**MongoDB holds the story of each call:** transcript, extracted JSON and decision logs. Every call has a different length and shape, it is only added to, and it is read back as one document. No booking rule depends on it.

`call_responses` is in PostgreSQL because each key press has a fixed shape and belongs to a visit. What the customer says in words goes to MongoDB.

### The same slot cannot be booked twice

The full schema is in [`sql/schema.sql`](sql/schema.sql). The rule is a database constraint, not only a check in Python:

```sql
CONSTRAINT one_visit_per_technician_slot UNIQUE (visit_date, technician_id, slot)
```

`tests/test_schedule.py` tries to double book directly and expects an error from PostgreSQL. It also lets 8 calls race for the last 2 places, and exactly 2 succeed. Without the constraint, both tests fail.

### Tomorrow's schedule by technician

From [`sql/tomorrow_schedule.sql`](sql/tomorrow_schedule.sql):

```sql
SELECT t.name AS technician, s.slot, c.name AS customer, v.appliance, v.status, s.reason
FROM final_schedule s
JOIN technicians t ON t.id = s.technician_id
JOIN visits v      ON v.id = s.visit_id
JOIN customers c   ON c.id = v.customer_id
WHERE s.visit_date = CURRENT_DATE + 1
ORDER BY t.id, s.slot;
```

### Cases sent to a human

```js
db.calls.find({ handoff: { $ne: null } }, { visit_id: 1, customer: 1, handoff: 1 })
```

### One saved document

TODO_DOCUMENT

## LangSmith traces

TODO_TRACES

## Training samples

[`data/training_samples.jsonl`](data/training_samples.jsonl) has 10 examples in chat format: 5 English, 3 Hindi in Devanagari and 2 Hindi in English letters. The assistant message is the same JSON that the detail agent produces, and a test checks this. No model was trained.

## Limits

- It handles only tomorrow. A customer who wants another day goes to a human.
- Any technician can repair any appliance. Real skills and travel time are not considered.
- A second try after no answer happens straight away. A real system would wait before calling again.
- The two databases are not updated in one transaction. PostgreSQL is written first, because the booking matters more than the log.
- The safety word list is strict, so "there is no burning smell" also goes to a human.
