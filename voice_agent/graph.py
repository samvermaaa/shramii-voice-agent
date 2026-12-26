"""The LangGraph flow for one phone call.

calling_agent -> detail_agent -> decision_agent, with answer_question (RAG) and human_handoff on the side.
Each node returns the state it changed, including "next": the name of the node to go to.
The conditional edges read "next". docs/flow.md has the picture.
"""
import re
from typing import Optional, TypedDict
from uuid import uuid4

from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime

from . import messages, model, mongo, postgres, safety
from .phone import Phone

MAX_KEY_ATTEMPTS = 2   # silence or a wrong key: try once more, then a human
MAX_TURNS = 5          # questions the detail agent may ask before it stops
MAX_UNCLEAR = 2        # unclear replies before a human takes over
MAX_FULL = 2           # full slots asked for before a human takes over

KEYS = {"1": "confirm", "2": "cancel", "3": "reschedule"}
NO_DETAILS = {"appliance_problem": None, "address_landmark": None, "preferred_slot": None}


class CallState(TypedDict):
    visit: dict                  # the row from PostgreSQL
    language: str                # "en" or "hi", follows the customer
    attempts: int                # key press attempts
    choice: Optional[str]        # confirm, cancel, reschedule or None. The latest one wins.
    not_home: bool               # the customer cannot be there at the booked time
    details: dict                # problem, landmark, preferred slot
    turns: int
    unclear: int
    full: int
    slot_unclear: bool
    other_day: bool
    do_not_call: bool
    ask: str                     # message key of the next question
    ask_values: dict             # values for that message, besides the visit itself
    heard: Optional[str]         # words spoken instead of a key press, not processed yet
    question: Optional[str]      # a question waiting for the FAQ
    open_question: Optional[str] # a question the FAQ could not answer
    handoff: Optional[dict]      # why a human is needed, and how urgently
    outcome: Optional[str]       # the final status of the visit
    reason: str                  # the one-line reason for the outcome
    next: str


def handoff(reason, priority="normal", say="human"):
    return {"next": "human_handoff", "handoff": {"reason": reason, "priority": priority, "say": say}}


# ---------- 1. Calling agent: key presses only, no model ----------

def read_key(text):
    if text is None:
        return "no_answer"
    if text in KEYS:
        return KEYS[text]
    return "wrong_key" if re.fullmatch(r"[\d*#]+", text) else "spoken"


def calling_agent(state: CallState, runtime: Runtime[Phone]):
    phone, visit = runtime.context, state["visit"]
    if visit["do_not_call"]:
        return handoff("The customer is on the do-not-call list, so no call was made.", say=None)

    attempt = state["attempts"] + 1
    phone.say(messages.render(state["ask"], state["language"], **visit))
    text = phone.listen()
    result = read_key(text)
    postgres.save_response(phone.call_id, visit["id"], attempt, text, result)

    if result in ("no_answer", "wrong_key"):
        if attempt < MAX_KEY_ATTEMPTS:
            ask = "wrong_key" if result == "wrong_key" else "menu"
            return {"attempts": attempt, "ask": ask, "next": "calling_agent"}
        why = "No answer" if result == "no_answer" else "No valid key"
        say = None if result == "no_answer" else "human"
        return {"attempts": attempt, **handoff(f"{why} after {attempt} attempts.", say=say)}
    if result == "spoken":
        return {"attempts": attempt, "heard": text, "next": "detail_agent"}
    if result == "cancel":
        return {"attempts": attempt, "choice": "cancel", "next": "decision_agent"}
    ask = "ask_details" if result == "confirm" else "ask_new_slot"
    return {"attempts": attempt, "choice": result, "ask": ask, "next": "detail_agent"}


# ---------- 2. Detail agent: one question and one reply each time it runs ----------

def detail_agent(state: CallState, runtime: Runtime[Phone]):
    phone, visit = runtime.context, state["visit"]
    agent_line = messages.render(state["ask"], state["language"], **visit, **state["ask_values"])
    text = state["heard"]
    if text is None:
        phone.say(agent_line)
        text = phone.listen()
    if text is None:
        # The customer hung up. Use what we have, if it is enough.
        return next_step({**state, "turns": MAX_TURNS})

    # These two checks run before the model, so they still work when the model is down.
    if safety.is_do_not_call(text):
        postgres.set_do_not_call(visit["customer_id"])
        state = {**state, "do_not_call": True}
    if safety.is_urgent(text):
        return handoff(f'Possible danger reported: "{text}"', "urgent", "urgent")

    try:
        reply = model.understand(agent_line, text, visit["slot"])
    except Exception as error:
        if state["do_not_call"]:
            return next_step(state)
        return {**state, **handoff(f"The language model failed ({type(error).__name__}).")}
    mongo.add_extraction(phone.call_id, text, reply.model_dump())

    if reply.do_not_call:
        postgres.set_do_not_call(visit["customer_id"])
    if reply.safety_risk:
        return handoff(f'Possible danger reported: "{text}"', "urgent", "urgent")
    return next_step(merge(state, reply))


def merge(state, reply):
    """Add what we just learned to the state. A newer answer replaces an older one."""
    new = {field: getattr(reply, field) for field in NO_DETAILS if getattr(reply, field)}
    choice, not_home = state["choice"], state["not_home"]

    if reply.intent == "not_home" and not reply.preferred_slot:
        choice, not_home = None, True            # an earlier "1" no longer counts
    elif reply.intent == "not_home":
        choice = "reschedule"
    elif reply.intent == "confirm" and choice == "reschedule" and not reply.preferred_slot:
        pass                                     # "yes" while rescheduling is not a new choice
    elif reply.intent != "none":
        choice = reply.intent
        not_home = not_home and choice != "confirm"
    elif choice is None and reply.preferred_slot:
        choice = "reschedule"                    # they named a time without saying "reschedule"

    nothing_new = reply.intent == "none" and not new and not reply.question and not reply.other_day
    return {
        **state,
        "language": reply.language,
        "choice": choice,
        "not_home": not_home,
        "details": {**state["details"], **new},
        "turns": state["turns"] + 1,
        "unclear": state["unclear"] + (reply.slot_unclear or nothing_new),
        "slot_unclear": reply.slot_unclear or (state["slot_unclear"] and not reply.preferred_slot),
        "other_day": reply.other_day,
        "do_not_call": state["do_not_call"] or reply.do_not_call,
        "heard": None,
        "question": reply.question,
    }


def next_step(state):
    """Decide what the call needs next. Plain rules, checked from top to bottom."""
    def go(node, **changes):
        return {**state, "next": node, **changes}

    choice, details = state["choice"], state["details"]
    if state["question"]:
        return go("answer_question")
    if choice == "cancel":
        return go("decision_agent")
    if state["do_not_call"]:
        if choice == "confirm":
            return go("decision_agent")
        return {**state, **handoff("The customer asked for no more calls. The visit is not confirmed.", say="do_not_call")}
    if state["other_day"]:
        return {**state, "not_home": True, **handoff("The customer wants a day other than tomorrow.")}
    slot_known = not state["slot_unclear"] and (choice == "confirm" or details["preferred_slot"])
    if state["unclear"] >= MAX_UNCLEAR or state["turns"] >= MAX_TURNS:
        if choice and slot_known:
            return go("decision_agent")
        return {**state, **handoff("No clear answer from the customer about the visit or the time.")}
    if choice is None:
        return go("detail_agent", ask="ask_cancel_or_move" if state["not_home"] else "ask_choice")
    if not slot_known:
        return go("detail_agent", ask="ask_slot")
    if not details["appliance_problem"]:
        return go("detail_agent", ask="ask_problem")
    if not details["address_landmark"]:
        return go("detail_agent", ask="ask_landmark")
    return go("decision_agent")


# ---------- RAG: answer from the FAQ, or say we do not know ----------

def answer_question(state: CallState, runtime: Runtime[Phone]):
    question = state["question"]
    try:
        result = model.answer_from_faq(question, state["language"], state["visit"]["appliance"])
        found, answer = result.found, result.answer
    except Exception as error:
        found, answer = False, ""
        question += f" (the FAQ search failed: {type(error).__name__})"
    if found:
        runtime.context.say(answer)
        return next_step({**state, "question": None})
    runtime.context.say(messages.render("not_in_faq", state["language"]))
    return next_step({**state, "question": None, "open_question": question})


# ---------- 3. Decision agent: the only node that changes the schedule for a caller ----------

def decision_agent(state: CallState, runtime: Runtime[Phone]):
    phone, visit, details = runtime.context, state["visit"], state["details"]
    booked, wanted = visit["slot"], details["preferred_slot"]
    facts = {"problem": details["appliance_problem"], "landmark": details["address_landmark"]}

    if state["choice"] == "cancel":
        postgres.release_slot(visit["id"], "cancelled")
        reason = f"Customer cancelled, so {booked} with {visit['technician']} is free."
        return finish(state, phone, "cancelled", reason, "cancelled")

    if state["choice"] == "reschedule" and wanted == "any":
        # The booked slot does not suit them, so take the first free one.
        wanted = next(iter(postgres.free_slots()), None)
        if wanted is None:
            return handoff("The customer wants a new time but no slot is free tomorrow.")

    if wanted in (None, "any", booked):
        reason = f"Customer confirmed the booked slot {booked}."
        postgres.keep_slot(visit["id"], reason, **facts)
        return finish(state, phone, "confirmed", reason, "confirmed", slot=booked, technician=visit["technician"])

    reason = f"Customer asked to move from {booked} to {wanted}."
    technician = postgres.move_slot(visit["id"], wanted, reason, **facts)
    if technician:
        return finish(state, phone, "rescheduled", reason, "rescheduled", slot=wanted, technician=technician)

    full, free = state["full"] + 1, postgres.free_slots()
    mongo.log_decision(visit["id"], "slot_full", f"{wanted} is full for all technicians.", phone.call_id)
    if full >= MAX_FULL or not free:
        return {"full": full, **handoff(f"The customer wants {wanted}, which is full.")}
    return {
        "full": full, "turns": 0, "choice": "reschedule",
        "ask": "slot_full", "ask_values": {"wanted": wanted, "free": free},
        "details": {**details, "preferred_slot": None}, "next": "detail_agent",
    }


def finish(state, phone, outcome, reason, message, **values):
    mongo.log_decision(state["visit"]["id"], outcome, reason, phone.call_id)
    phone.say(messages.render(message, state["language"], **values))
    done = {"outcome": outcome, "reason": reason, "next": END}
    if state["do_not_call"]:
        phone.say(messages.render("do_not_call", state["language"]))
    if state["open_question"]:
        # The visit is settled, but somebody still owes the customer an answer.
        done |= handoff(f"Question we could not answer: {state['open_question']}", say=None)
    return done


# ---------- Human handoff ----------

def human_handoff(state: CallState, runtime: Runtime[Phone]):
    phone, visit, case = runtime.context, state["visit"], state["handoff"]
    reason = case["reason"]
    if state["open_question"] and state["open_question"] not in reason:
        reason += f" Also asked: {state['open_question']}"

    outcome = state["outcome"]
    if outcome is None:
        outcome = "needs_human"
        if state["not_home"]:
            postgres.release_slot(visit["id"], outcome)
            reason += f" The customer cannot make {visit['slot']}, so that slot is free."
        else:
            postgres.hold_for_human(visit["id"], reason)
    mongo.set_handoff(phone.call_id, reason, case["priority"])
    mongo.log_decision(visit["id"], "human_handoff", reason, phone.call_id)
    if case["say"]:
        phone.say(messages.render(case["say"], state["language"]))
    return {"outcome": outcome, "reason": reason, "next": END}


# ---------- The graph ----------

def route(state: CallState):
    return state["next"]


def build_graph():
    graph = StateGraph(CallState, context_schema=Phone)
    for node in (calling_agent, detail_agent, answer_question, decision_agent, human_handoff):
        graph.add_node(node.__name__, node)
    graph.add_edge(START, "calling_agent")
    graph.add_conditional_edges("calling_agent", route, ["calling_agent", "detail_agent", "decision_agent", "human_handoff"])
    graph.add_conditional_edges("detail_agent", route, ["detail_agent", "answer_question", "decision_agent", "human_handoff"])
    graph.add_conditional_edges("answer_question", route, ["detail_agent", "decision_agent", "human_handoff"])
    graph.add_conditional_edges("decision_agent", route, ["detail_agent", "human_handoff", END])
    graph.add_edge("human_handoff", END)
    return graph.compile()


GRAPH = build_graph()


def run_call(visit_id, customer, quiet=False, run_name=None):
    """Make one call and return the final state."""
    visit = postgres.get_visit(visit_id)
    if visit is None or visit["slot"] is None:
        raise ValueError(f"Visit {visit_id} has no slot tomorrow, so there is nothing to confirm.")
    phone = Phone(f"call-{uuid4().hex[:8]}", customer, quiet)
    mongo.start_call(phone.call_id, visit)
    start = CallState(
        visit=visit, language=visit["language"], attempts=0, choice=None, not_home=False,
        details=NO_DETAILS, turns=0, unclear=0, full=0, slot_unclear=False, other_day=False,
        do_not_call=False, ask="menu", ask_values={}, heard=None, question=None, open_question=None,
        handoff=None, outcome=None, reason="", next="calling_agent",
    )
    config = {
        "run_name": run_name or f"call visit {visit_id}",
        "metadata": {"call_id": phone.call_id, "visit_id": visit_id},
        "recursion_limit": 50,
    }
    final = GRAPH.invoke(start, config, context=phone)
    return {**final, "call_id": phone.call_id}
