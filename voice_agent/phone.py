"""The simulated phone line. A real telephony service would replace the two customer classes."""
from . import mongo


class ScriptedCustomer:
    """Gives prepared replies in order. None means silence. No replies left also means silence."""

    def __init__(self, replies):
        self.replies = list(replies)

    def reply(self):
        return self.replies.pop(0) if self.replies else None


class KeyboardCustomer:
    """You play the customer. Press Enter with no text for silence."""

    def reply(self):
        return input("  You: ").strip() or None


class Phone:
    """One call. Every line said or heard is printed and saved to MongoDB."""

    def __init__(self, call_id, customer, quiet=False):
        self.call_id = call_id
        self.customer = customer
        self.quiet = quiet

    def say(self, text):
        mongo.add_line(self.call_id, "agent", text)
        if not self.quiet:
            print(f"  Agent: {text}")

    def listen(self):
        text = self.customer.reply()
        mongo.add_line(self.call_id, "customer", text)
        if not self.quiet and not isinstance(self.customer, KeyboardCustomer):
            print(f"  Customer: {text or '(silence)'}")
        return text
