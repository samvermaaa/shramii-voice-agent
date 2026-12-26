"""Word checks that run before the model, because these two rules must never depend on a model.

They are strict on purpose. A false alarm costs one human call. A missed one could hurt someone.
The model sets the same two flags, so wording that is missing here can still be caught.
"""
import re

URGENT = re.compile(
    r"burning|burnt smell|\bsmok(e|ing)\b|\bspark(s|ing)?\b|\bfire\b(?! (station|brigade))|\bflames?\b|electric shock|\bshocks?\b"
    r"|gas leak|smell(s|ing)? (of|like) gas"
    r"|jalne ki|jal raha|jal rahi|dhua+n?\b|chingari|\baag\b|current (lag|maar|aa)|gas ki (badbu|smell)"
    r"|जलने की|जल रहा|जल रही|धुआ|धुँआ|धुंआ|चिंगारी|(?<![ऀ-ॿ])आग(?![ऀ-ॿ])|करंट|गैस की (बदबू|गंध)",
    re.IGNORECASE,
)

DO_NOT_CALL = re.compile(
    r"(do not|don'?t|never|stop) (ever )?call(ing)?( me)?( again| anymore|[.!]?$)|remove my number"
    r"|(phone|call) (mat|na) (karna|karo|kare|karein)"
    r"|(फोन|फ़ोन|कॉल) (मत|न|ना) (करना|करो|करे|करें|कीजिए)",
    re.IGNORECASE,
)


def is_urgent(text):
    return bool(URGENT.search(text))


def is_do_not_call(text):
    return bool(DO_NOT_CALL.search(text))
