"""Command line. Run `python -m voice_agent` to see the commands."""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()   # before the other imports, because LangChain reads the keys from the environment
if not os.environ.get("LANGSMITH_API_KEY"):
    os.environ["LANGSMITH_TRACING"] = "false"   # no key yet, so do not try to send traces

from . import cases, mongo, postgres  # noqa: E402
from .graph import run_call  # noqa: E402
from .phone import KeyboardCustomer, ScriptedCustomer  # noqa: E402
from .waiting_list import fill_free_slots  # noqa: E402

RESULTS_FILE = Path(__file__).parent.parent / "docs" / "test-results.md"


def reset(args=None):
    postgres.reset()
    mongo.reset()
    print("Fresh mock data: 10 visits tomorrow, 3 technicians, 4 waiting customers.")


def call(args):
    print("You are the customer. Type 1, 2, 3 or any words. Press Enter alone for silence.\n")
    show_result(run_call(args.visit_id, KeyboardCustomer()))


def day(args):
    """Call everyone, fill the free slots, then call the newly booked customers too."""
    reset()
    while pending := postgres.visits_to_call():
        for visit_id in pending:
            print(f"\n--- Visit {visit_id}: {postgres.get_visit(visit_id)['name']} ---")
            show_result(run_call(visit_id, ScriptedCustomer(cases.replies_for(visit_id))))
        print("\n--- Waiting list ---")
        for line in fill_free_slots():
            print(" ", line)
    schedule()
    handoffs()


def test_cases(args):
    """Run the 8 cases with the real model, each on fresh data, and write docs/test-results.md."""
    passed, lines = 0, []
    for case in cases.CASES:
        reset()
        print(f"\n=== Case {case['case']}: {case['title']} ===")
        final = run_call(case["visit"], ScriptedCustomer(case["replies"]), run_name=f"case {case['case']}: {case['title']}")
        visit = postgres.get_visit(case["visit"])
        problems = cases.check(case, final, visit)
        passed += not problems
        show_result(final)
        print("  PASS" if not problems else f"  FAIL: {'; '.join(problems)}")
        lines += report(case, final, visit, problems)
    summary = f"{passed} of {len(cases.CASES)} cases passed"
    header = [
        "# Results for the 8 test cases", "",
        f"Written by `python -m voice_agent cases` on {datetime.now():%d %b %Y, %H:%M}, using the real model "
        f"`{os.environ['CHAT_MODEL']}`, PostgreSQL and MongoDB. Each case starts from fresh data.", "",
        f"**{summary}.** A case passes when the final status, handoff and slot all match what we expected.", "",
    ]
    RESULTS_FILE.write_text("\n".join(header + lines), encoding="utf-8", newline="\n")
    print(f"\n{summary}. Written to {RESULTS_FILE}")


def report(case, final, visit, problems):
    handoff = final["handoff"]["priority"] if final["handoff"] else "no"
    transcript = [
        f"> **{line['speaker'].capitalize()}:** {line['text'] or '(silence)'}  "
        for line in mongo.get_call(final["call_id"])["transcript"]
    ]
    return [
        f"## Case {case['case']}: {case['title']}", "",
        f"**{'PASS' if not problems else 'FAIL: ' + '; '.join(problems)}**", "", *transcript, "",
        f"- Final status: `{final['outcome']}`",
        f"- Sent to a human: {handoff}",
        f"- Slot after the call: {visit['slot'] or 'free'}",
        f"- Do-not-call flag: {'on' if visit['do_not_call'] else 'off'}",
        f"- Reason: {final['reason']}", "",
    ]


def show_result(final):
    print(f"  => {final['outcome']}: {final['reason']}")
    if final["handoff"]:
        print(f"  => human ({final['handoff']['priority']}): {final['handoff']['reason']}")


def schedule(args=None):
    print("\nTomorrow's schedule by technician (sql/tomorrow_schedule.sql)")
    for row in postgres.tomorrow_schedule():
        print(f"  {row['technician']:<8}{row['slot']:<7}{row['customer']:<15}{row['appliance']:<17}{row['status']:<13}{row['reason']}")


def handoffs(args=None):
    print('\nCases sent to a human (MongoDB: calls.find({"handoff": {"$ne": null}}))')
    for doc in mongo.handoff_cases():
        print(f"  {doc['handoff']['priority']:<8}visit {doc['visit_id']:<4}{doc['customer']:<15}{doc['handoff']['reason']}")


def document(args):
    """Print the latest saved call document for a visit."""
    found = mongo.database().calls.find_one({"visit_id": args.visit_id}, sort=[("started_at", -1)])
    print(json.dumps(found, indent=2, ensure_ascii=False, default=str))


def main():
    sys.stdout.reconfigure(encoding="utf-8")   # so Hindi prints on Windows
    sys.stdin.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="python -m voice_agent")
    commands = parser.add_subparsers(required=True)
    for name, function, text in [
        ("reset", reset, "create the tables and load fresh mock data"),
        ("call", call, "play the customer yourself for one visit"),
        ("day", day, "call all 10 customers, then fill the free slots"),
        ("cases", test_cases, "run the 8 test cases and save the results"),
        ("schedule", schedule, "show tomorrow's schedule by technician"),
        ("handoffs", handoffs, "show the cases sent to a human"),
        ("document", document, "show the saved MongoDB document for one visit"),
    ]:
        command = commands.add_parser(name, help=text)
        command.set_defaults(run=function)
        if name in ("call", "document"):
            command.add_argument("visit_id", type=int)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
