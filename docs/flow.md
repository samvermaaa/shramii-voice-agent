# Flow diagram

One phone call is one run of this graph. The code is in [`voice_agent/graph.py`](../voice_agent/graph.py).

```mermaid
flowchart TD
    START([Start call]) --> C

    C["<b>1. Calling agent</b><br/>Press 1, 2 or 3<br/>saves every key press"]
    D["<b>2. Detail agent</b><br/>asks one question, reads one reply<br/>text to JSON"]
    Q["<b>Answer question (RAG)</b><br/>FAQ and price list"]
    S["<b>3. Decision agent</b><br/>keeps, moves or frees the slot"]
    H["<b>Human handoff</b><br/>saves the reason and priority"]
    E([End call])

    C -- "no answer or<br/>wrong key, first time" --> C
    C -- "1, 3 or spoken words" --> D
    C -- "2 cancel" --> S
    C -- "no answer or<br/>wrong key twice,<br/>or on the do-not-call list" --> H

    D -- "something is missing" --> D
    D -- "customer asked a question" --> Q
    D -- "enough details, or cancel" --> S
    D -- "danger, still unclear,<br/>another day,<br/>do not call, or model failed" --> H

    Q -- "carry on with the call" --> D
    Q -- "nothing left to ask" --> S
    Q -- "limit reached" --> H

    S -- "slot is full, offer free slots" --> D
    S -- "full again, or a question<br/>the FAQ could not answer" --> H
    S -- "done" --> E
    H --> E
```

After the calls, the second half of the decision agent
([`voice_agent/waiting_list.py`](../voice_agent/waiting_list.py)) fills the free slots:

```mermaid
flowchart LR
    A[Call every booked visit] --> B[Fill free slots from the waiting list,<br/>longest wait first]
    B --> C{New visits booked?}
    C -- "yes, call them too" --> A
    C -- "no" --> D[Final schedule by technician]
```

## What happens to the slot

| Situation | Slot |
|---|---|
| Confirmed | Kept |
| Cancelled | Freed for the waiting list |
| Moved | New slot taken and old slot freed in one database step |
| "I will not be home" or "another day" | Freed, because nobody will be there |
| No answer, unclear, urgent, or "do not call me" | Held until a person decides |
