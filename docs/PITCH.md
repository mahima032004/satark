# Satark: pitch kit

## 1. Idea submission (due 19 Dec 2026)

**Project title:** Satark (सतर्क): hear a suspicious call recording and find out how dangerous it is, which lines are dangerous, and why. Hindi, Hinglish and English.

**Submitted by:** Mahima Yadav, Bharti Airtel Scholar. B.Tech Computer Engineering (Data Science), J.C. Bose University of Science and Technology, YMCA, Faridabad. mahimayadav6627@gmail.com

**Problem.** Phone fraud in India has moved from fake links to conversation. In a "digital arrest" call the fraudster poses as CBI, police or a courier, keeps the victim on the line, forbids them to tell anyone and makes them move their savings to a "safe account". Government data reported by News18 puts losses to digital arrest scams at ₹4,057.7 crore between 2022 and May 2026.

**Gap.** Spam filters judge the number. Many scam calls come from fresh numbers and work purely through what is said. The person on the call, often elderly or a first-time digital user, has no one to ask "is this real?" in the moment.

**Solution.** Satark takes the call audio (an uploaded recording or WhatsApp voice note, or the phone's speaker held near the mic), turns it into text in Hindi, Hinglish or English, and checks it with:
1. a rule engine of 990+ scam-tactic patterns in 18 groups that tolerates speech-to-text spelling mistakes, with combination logic (officer + threat + secrecy + money = digital arrest),
2. a text classifier trained on 18,000 noisy scam and genuine call snippets, for wording the rules don't cover,
3. an AI judge (Groq gpt-oss-120b) that reads the whole call and explains each dangerous line.

The report gives a risk score out of 100, the scam type, every dangerous line quoted with the reason it is dangerous, what to do now, and one-tap actions: call 1930, open cybercrime.gov.in, copy a complaint text, alert family on WhatsApp.

A **demo mode** plays four real scam scripts and two genuine calls as phone calls, so anyone can see how the tactics build up.

**Why it fits Airtel.** It covers the part number-level filters can't see, the conversation, and it is built for the people most targeted. It could sit in the Airtel Thanks app as a "check a call" feature.

**Status.** Working website: landing page, the two tools, privacy policy and terms, in Hindi and English. Free and open-source tools only.

**Live website:** _(paste your link)_   **Code:** https://github.com/mahima032004/satark

---

## 2. The 3-minute stage demo

| Time | Do | Say |
|---|---|---|
| 0:00 | Landing page on screen | "Spam filters check the number. Satark checks what the caller says." |
| 0:20 | Open Demo calls, press **1**, then **Space** | "This is a real digital-arrest script, played as a call." |
| 0:40 | Point at the reasons appearing | "Impersonation, then an FIR threat. Every reason quotes the exact sentence, so you can see why." |
| 1:05 | The danger alert fires | "The moment he says 'don't tell anyone, don't cut the call', the pattern is complete." |
| 1:25 | Press **5** (genuine bank call) | "A real bank also says 'OTP', but it says never share it. Satark stays calm. No false panic." |
| 1:50 | Audio check: drop a recorded scam call | "Now a recording. Upload, check, and in seconds: score, scam type, dangerous lines, and what to do." |
| 2:30 | Show the action buttons | "1930, cybercrime.gov.in, a complaint ready to paste, and a message to family." |
| 2:50 | Close | "Before you pay, let Satark hear it." |

**Backups:** demo calls work offline. Keep a screen recording on the laptop and phone. Keep two sample recordings on the desktop for the audio check.

---

## 3. Questions judges may ask

- **"Privacy?"** The user chooses what to share. The recording is not stored. The privacy policy is on the site.
- **"How accurate is it?"** On 50 test calls written separately and never used for tuning, the offline layers (rules + classifier) caught 22 of 25 scams and kept 22 of 25 genuine calls calm (88%, up from 80%). The AI judge adds to that when online. Be clear that these are written transcripts, not real recordings, and that testing on real recordings people choose to share is the next step.
- **"False alarms?"** Single words like "police" or "OTP" don't trigger danger. Only combinations of tactics do. Show the genuine bank and delivery calls.
- **"Scammers will change the script."** The tactics stay the same: authority, fear, secrecy, urgency, money. The classifier and AI layer read intent, not just keywords.
- **"Why Hindi and Hinglish?"** Most targets speak Hindi or Hinglish, and speech-to-text output mixes scripts. The patterns cover Devanagari, Roman Hinglish and English together.

---

## 4. Before 15 January
- [ ] Put it online (docs/DEPLOY.md) and paste the link above.
- [ ] Record two sample scam calls with a friend (scripted) for the audio check demo.
- [ ] Rehearse the 3-minute demo five times.
- [ ] Add the project and link to your resume.
