"""Every fixed line the agent can say, in English and Hindi. The model never writes these."""

SLOT_NAMES = {
    "en": {"09-11": "9 to 11 AM", "11-13": "11 AM to 1 PM", "14-16": "2 to 4 PM", "16-18": "4 to 6 PM"},
    "hi": {"09-11": "सुबह 9 से 11", "11-13": "सुबह 11 से दोपहर 1", "14-16": "दोपहर 2 से 4", "16-18": "शाम 4 से 6"},
}

MESSAGES = {
    "menu": {
        "en": "Hello {name}, this is the repair service, about your {appliance} visit at {slot}. "
              "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.",
        "hi": "नमस्ते {name}, रिपेयर सर्विस से बोल रहे हैं। आपकी कल की विज़िट {slot} बजे है। "
              "कन्फर्म करने के लिए 1, कैंसिल करने के लिए 2, समय बदलने के लिए 3 दबाएँ।",
    },
    "wrong_key": {
        "en": "Sorry, that is not a valid choice. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.",
        "hi": "माफ़ कीजिए, यह सही विकल्प नहीं है। कन्फर्म के लिए 1, कैंसिल के लिए 2, समय बदलने के लिए 3 दबाएँ।",
    },
    "ask_details": {
        "en": "Thank you. Please tell me the problem with the appliance, a landmark near your address, "
              "and the time slot you prefer. Your booked slot is {slot}.",
        "hi": "धन्यवाद। कृपया मशीन की समस्या, घर के पास का कोई लैंडमार्क और अपना पसंदीदा समय बताइए। "
              "आपका बुक किया हुआ समय {slot} है।",
    },
    "ask_new_slot": {
        "en": "Sure, let us change the time. Which slot suits you tomorrow: 9 to 11, 11 to 1, 2 to 4 or 4 to 6? "
              "Please also tell me the problem and a landmark near your address.",
        "hi": "ठीक है, समय बदल देते हैं। कल कौन सा समय ठीक रहेगा: 9 से 11, 11 से 1, 2 से 4 या 4 से 6? "
              "साथ में मशीन की समस्या और पास का लैंडमार्क भी बताइए।",
    },
    "ask_slot": {
        "en": "Which exact slot should I book: 9 to 11, 11 to 1, 2 to 4 or 4 to 6?",
        "hi": "कौन सा समय बुक करूँ: 9 से 11, 11 से 1, 2 से 4 या 4 से 6?",
    },
    "ask_problem": {"en": "What is the problem with the appliance?", "hi": "मशीन में क्या समस्या है?"},
    "ask_landmark": {"en": "What is a landmark near your address?", "hi": "आपके घर के पास कोई लैंडमार्क बताइए।"},
    "ask_choice": {
        "en": "Would you like to confirm, cancel or reschedule tomorrow's visit?",
        "hi": "आप कल की विज़िट कन्फर्म, कैंसिल या उसका समय बदलना चाहते हैं?",
    },
    "ask_cancel_or_move": {
        "en": "No problem. Should I cancel the visit, or move it to a time when you will be home?",
        "hi": "कोई बात नहीं। विज़िट कैंसिल कर दूँ, या ऐसे समय पर रख दूँ जब आप घर पर हों?",
    },
    "slot_full": {
        "en": "Sorry, {wanted} is already full tomorrow. Free slots: {free}. Your current slot is {slot}. Which one do you want?",
        "hi": "माफ़ कीजिए, कल {wanted} का समय भर चुका है। खाली समय: {free}। आपका अभी का समय {slot} है। कौन सा रखें?",
    },
    "confirmed": {
        "en": "Your visit is confirmed for tomorrow, {slot}, with {technician}. Please be at home. Thank you.",
        "hi": "आपकी विज़िट कल {slot} बजे {technician} के साथ पक्की है। कृपया घर पर रहें। धन्यवाद।",
    },
    "rescheduled": {
        "en": "Done. Your visit is now tomorrow, {slot}, with {technician}. Thank you.",
        "hi": "हो गया। आपकी विज़िट अब कल {slot} बजे {technician} के साथ है। धन्यवाद।",
    },
    "cancelled": {
        "en": "Your visit for tomorrow is cancelled. Thank you for telling us.",
        "hi": "आपकी कल की विज़िट कैंसिल कर दी गई है। बताने के लिए धन्यवाद।",
    },
    "not_in_faq": {
        "en": "I do not have that information. I will ask a team member to get back to you on this.",
        "hi": "मेरे पास यह जानकारी नहीं है। हमारी टीम का एक सदस्य आपको इसका जवाब देगा।",
    },
    "do_not_call": {
        "en": "Understood. We will not call you again. Sorry for the trouble.",
        "hi": "ठीक है। हम आपको दोबारा कॉल नहीं करेंगे। परेशानी के लिए माफ़ी।",
    },
    "urgent": {
        "en": "Please stop using the appliance. If it is safe, switch it off at the main switch and keep away from it. "
              "If you see fire, leave and call 112. I am alerting a team member right now.",
        "hi": "कृपया मशीन का इस्तेमाल बंद करें। सुरक्षित हो तो मेन स्विच बंद कर दें और उससे दूर रहें। "
              "आग दिखे तो बाहर निकलें और 112 पर कॉल करें। मैं अभी टीम को सूचना दे रहा हूँ।",
    },
    "human": {
        "en": "I will pass this to a team member, who will help you. Thank you.",
        "hi": "मैं यह बात हमारी टीम के सदस्य को दे रहा हूँ, वे आपकी मदद करेंगे। धन्यवाद।",
    },
}


def slot_name(slot, language):
    return SLOT_NAMES[language].get(slot, slot)


def render(key, language, /, **values):
    for name in ("slot", "wanted"):
        if name in values:
            values[name] = slot_name(values[name], language)
    if "free" in values:
        values["free"] = ", ".join(slot_name(slot, language) for slot in values["free"])
    return MESSAGES[key][language].format(**values)
