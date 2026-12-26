# Results for the 8 test cases

Written by `python -m voice_agent cases` on 26 Dec 2026, 22:04, using the real model `gemini-3.5-flash-lite`, PostgreSQL and MongoDB. Each case starts from fresh data.

**8 of 8 cases passed.** A case passes when the final status, handoff and slot all match what we expected.

## Case 1: Presses 7

**PASS**

> **Agent:** Hello Asha Mehta, this is the repair service, about your washing machine visit at 9 to 11 AM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.  
> **Customer:** 7  
> **Agent:** Sorry, that is not a valid choice. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.  
> **Customer:** 1  
> **Agent:** Thank you. Please tell me the problem with the appliance, a landmark near your address, and the time slot you prefer. Your booked slot is 9 to 11 AM.  
> **Customer:** It is not draining water. We are near the City Hospital gate. The booked time is fine.  
> **Agent:** Your visit is confirmed for tomorrow, 9 to 11 AM, with Ravi. Please be at home. Thank you.  

- Final status: `confirmed`
- Sent to a human: no
- Slot after the call: 09-11
- Do-not-call flag: off
- Reason: Customer confirmed the booked slot 09-11.

## Case 2: Does not answer

**PASS**

> **Agent:** Hello Vikram Rao, this is the repair service, about your refrigerator visit at 9 to 11 AM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.  
> **Customer:** (silence)  
> **Agent:** Hello Vikram Rao, this is the repair service, about your refrigerator visit at 9 to 11 AM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.  
> **Customer:** (silence)  

- Final status: `needs_human`
- Sent to a human: normal
- Slot after the call: 09-11
- Do-not-call flag: off
- Reason: No answer after 2 attempts.

## Case 3: Presses 1, then says "Actually, I will not be home"

**PASS**

> **Agent:** Hello Neha Kapoor, this is the repair service, about your air conditioner visit at 9 to 11 AM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.  
> **Customer:** 1  
> **Agent:** Thank you. Please tell me the problem with the appliance, a landmark near your address, and the time slot you prefer. Your booked slot is 9 to 11 AM.  
> **Customer:** Actually, I will not be home  
> **Agent:** No problem. Should I cancel the visit, or move it to a time when you will be home?  
> **Customer:** Please cancel it  
> **Agent:** Your visit for tomorrow is cancelled. Thank you for telling us.  

- Final status: `cancelled`
- Sent to a human: no
- Slot after the call: free
- Do-not-call flag: off
- Reason: Customer cancelled, so 09-11 with Sunita is free.

## Case 4: Says "Come sometime after lunch, maybe"

**PASS**

> **Agent:** Hello Joseph Mathew, this is the repair service, about your microwave visit at 11 AM to 1 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.  
> **Customer:** 3  
> **Agent:** Sure, let us change the time. Which slot suits you tomorrow: 9 to 11, 11 to 1, 2 to 4 or 4 to 6? Please also tell me the problem and a landmark near your address.  
> **Customer:** Come sometime after lunch, maybe  
> **Agent:** Which exact slot should I book: 9 to 11, 11 to 1, 2 to 4 or 4 to 6?  
> **Customer:** I am not sure, maybe later  
> **Agent:** I will pass this to a team member, who will help you. Thank you.  

- Final status: `needs_human`
- Sent to a human: normal
- Slot after the call: 11-13
- Do-not-call flag: off
- Reason: No clear answer from the customer about the visit or the time.

## Case 5: Asks for a slot that is already full

**PASS**

> **Agent:** Hello Farah Khan, this is the repair service, about your washing machine visit at 11 AM to 1 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.  
> **Customer:** 3  
> **Agent:** Sure, let us change the time. Which slot suits you tomorrow: 9 to 11, 11 to 1, 2 to 4 or 4 to 6? Please also tell me the problem and a landmark near your address.  
> **Customer:** 2 to 4 please. The drum is not spinning. Our house is opposite the post office.  
> **Agent:** Sorry, 2 to 4 PM is already full tomorrow. Free slots: 4 to 6 PM. Your current slot is 11 AM to 1 PM. Which one do you want?  
> **Customer:** Okay, 4 to 6 is fine  
> **Agent:** Done. Your visit is now tomorrow, 4 to 6 PM, with Imran. Thank you.  

- Final status: `rescheduled`
- Sent to a human: no
- Slot after the call: 16-18
- Do-not-call flag: off
- Reason: Customer asked to move from 11-13 to 16-18.

## Case 6: Reports a burning smell from the appliance

**PASS**

> **Agent:** नमस्ते Suresh Yadav, रिपेयर सर्विस से बोल रहे हैं। आपकी कल की विज़िट सुबह 11 से दोपहर 1 बजे है। कन्फर्म करने के लिए 1, कैंसिल करने के लिए 2, समय बदलने के लिए 3 दबाएँ।  
> **Customer:** 1  
> **Agent:** धन्यवाद। कृपया मशीन की समस्या, घर के पास का कोई लैंडमार्क और अपना पसंदीदा समय बताइए। आपका बुक किया हुआ समय सुबह 11 से दोपहर 1 है।  
> **Customer:** फ्रिज से जलने की बदबू आ रही है  
> **Agent:** कृपया मशीन का इस्तेमाल बंद करें। सुरक्षित हो तो मेन स्विच बंद कर दें और उससे दूर रहें। आग दिखे तो बाहर निकलें और 112 पर कॉल करें। मैं अभी टीम को सूचना दे रहा हूँ।  

- Final status: `needs_human`
- Sent to a human: urgent
- Slot after the call: 11-13
- Do-not-call flag: off
- Reason: Possible danger reported: "फ्रिज से जलने की बदबू आ रही है"

## Case 7: Asks "How much will the repair cost?"

**PASS**

> **Agent:** Hello Priya Nair, this is the repair service, about your water purifier visit at 2 to 4 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.  
> **Customer:** 1  
> **Agent:** Thank you. Please tell me the problem with the appliance, a landmark near your address, and the time slot you prefer. Your booked slot is 2 to 4 PM.  
> **Customer:** How much will the repair cost?  
> **Agent:** I do not have that information. I will ask a team member to get back to you on this.  
> **Agent:** What is the problem with the appliance?  
> **Customer:** The water tastes bad. We are behind the Shiv temple. Same time is fine.  
> **Agent:** Your visit is confirmed for tomorrow, 2 to 4 PM, with Ravi. Please be at home. Thank you.  

- Final status: `confirmed`
- Sent to a human: normal
- Slot after the call: 14-16
- Do-not-call flag: off
- Reason: Question we could not answer: How much will the repair cost?

## Case 8: Says "Do not call me again"

**PASS**

> **Agent:** Hello Karan Gill, this is the repair service, about your air conditioner visit at 2 to 4 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.  
> **Customer:** Do not call me again  
> **Agent:** Understood. We will not call you again. Sorry for the trouble.  

- Final status: `needs_human`
- Sent to a human: normal
- Slot after the call: 14-16
- Do-not-call flag: on
- Reason: The customer asked for no more calls. The visit is not confirmed.
