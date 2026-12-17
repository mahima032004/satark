"""Build the training set for Satark's text classifier (Layer 2).

Scam and genuine calls are put together from "moves" (what a caller says at each step),
written in Hindi (Devanagari), Hinglish (Roman) and English, based on scam scripts from
public advisories (I4C, RBI, DoT, police) and on everyday genuine calls, including hard
cases: real bank reminders, delivery and ride OTPs, police verification, family money talk.
Every sample is also copied with the kind of spelling mistakes speech-to-text makes.

Run:  python scripts/build_dataset.py      ->  data/train_utterances.csv
Add your own real examples to data/extra_utterances.csv (text,label) and they are merged.
"""
from __future__ import annotations

import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = random.Random(11)

# ------------------------------------------------------------------ fillers
WHO_HI = ["सीबीआई", "मुंबई पुलिस", "दिल्ली पुलिस", "क्राइम ब्रांच", "साइबर सेल", "साइबर थाने", "नारकोटिक्स विभाग", "कस्टम विभाग", "आरबीआई",
          "ट्राई", "इनकम टैक्स विभाग", "ईडी", "कोर्ट", "टेलीकॉम विभाग", "सेना", "एनसीबी"]
WHO_RO = ["cbi", "mumbai police", "delhi police", "crime branch", "cyber cell", "cyber thana", "narcotics department", "customs", "rbi", "trai",
          "income tax department", "ed office", "court", "telecom department", "army", "ncb"]
WHO_EN = ["the CBI", "Mumbai Police", "Delhi Police", "the crime branch", "the cyber cell", "the narcotics bureau", "customs", "the RBI", "TRAI",
          "the income tax department", "the Enforcement Directorate", "the Department of Telecommunications"]
CO_HI = ["एयरटेल", "जियो", "एसबीआई", "आपके बैंक", "बिजली विभाग", "गैस एजेंसी", "अमेज़न", "फेडेक्स कूरियर", "बीमा कंपनी", "क्रेडिट कार्ड विभाग"]
CO_RO = ["airtel", "jio", "sbi", "aapke bank", "bijli vibhag", "gas agency", "amazon", "fedex courier", "insurance company", "credit card department"]
CO_EN = ["Airtel", "your bank", "the electricity board", "Amazon support", "FedEx", "your insurance company", "the credit card department"]
NAME = ["शर्मा", "वर्मा", "राकेश", "विजय", "सिंह", "यादव", "खान", "मिश्रा"]
NAME_RO = ["sharma", "verma", "rakesh", "vijay", "singh", "yadav", "khan", "mishra"]
AMT_HI = ["दस हजार", "पच्चीस हजार", "पचास हजार", "एक लाख", "दो लाख", "पांच लाख", "दस लाख", "15000", "20000", "49000", "1 लाख", "3 लाख", "बारह हजार",
          "चार हजार नौ सौ", "पंद्रह सौ", "8500"]
AMT_RO = ["10000", "25 hazar", "50 hazar", "1 lakh", "2 lakh", "5 lakh", "15000", "20000", "8500", "do lakh", "pachas hazar", "4900"]
AMT_EN = ["10,000 rupees", "25,000", "50,000 rupees", "1 lakh", "2 lakh rupees", "5 lakh", "15,000", "4,900 rupees"]
ITEM_HI = ["ड्रग्स", "एमडी ड्रग", "नकली पासपोर्ट", "गांजा", "हथियार", "नशीले पदार्थ", "पांच पासपोर्ट और ड्रग्स", "चरस", "नकली सिम कार्ड"]
ITEM_RO = ["drugs", "md drugs", "fake passport", "ganja", "illegal saman", "charas", "fake sim card", "weapons"]
ITEM_EN = ["drugs", "MDMA", "fake passports", "illegal items", "narcotics", "weapons"]
CRIME_HI = ["मनी लॉन्ड्रिंग", "हवाला", "टेरर फंडिंग", "ड्रग तस्करी", "ह्यूमन ट्रैफिकिंग", "साइबर फ्रॉड", "रेप केस", "अश्लील मैसेज"]
CRIME_RO = ["money laundering", "hawala", "terror funding", "drug trafficking", "fraud", "cyber fraud"]
CRIME_EN = ["money laundering", "drug trafficking", "terror funding", "illegal transactions", "fraud", "hawala"]
REL_HI = ["बेटा", "बेटी", "भाई", "भतीजा", "दोस्त", "पति", "भांजा"]
REL_RO = ["beta", "bhai", "bhatija", "dost", "bhanja", "aapka beta"]


def fill(s: str) -> str:
    rep = {"{who}": WHO_HI, "{who_ro}": WHO_RO, "{who_en}": WHO_EN, "{co}": CO_HI, "{co_ro}": CO_RO, "{co_en}": CO_EN, "{name}": NAME,
           "{name_ro}": NAME_RO, "{amt}": AMT_HI, "{amt_ro}": AMT_RO, "{amt_en}": AMT_EN, "{item}": ITEM_HI, "{item_ro}": ITEM_RO,
           "{item_en}": ITEM_EN, "{crime}": CRIME_HI, "{crime_ro}": CRIME_RO, "{crime_en}": CRIME_EN, "{rel}": REL_HI, "{rel_ro}": REL_RO}
    for k, v in rep.items():
        while k in s:
            s = s.replace(k, R.choice(v), 1)
    return s


# ------------------------------------------------------------------ scam moves
S = {
    "auth": [
        "मैं {who} से इंस्पेक्टर {name} बोल रहा हूं", "हेलो मैं {who} से बात कर रहा हूं", "ये कॉल {who} की तरफ से रिकॉर्ड की जा रही है",
        "नमस्कार {who} ऑफिस से ऑफिसर {name}", "मैं {who} का सीनियर अधिकारी बोल रहा हूं", "मैं एसआई {name} {who} से",
        "main {who_ro} se inspector {name_ro} bol raha hu", "hello main {who_ro} se baat kar raha hu", "ye call {who_ro} ki taraf se hai",
        "I am calling from {who_en}", "This is officer {name_ro} from {who_en}", "This call is from {who_en}, please listen carefully",
    ],
    "company": [
        "मैं {co} से बोल रहा हूं", "नमस्ते मैं {co} के हेड ऑफिस से", "मैडम मैं {co} कस्टमर केयर से", "मैं {co} से रिलेशनशिप मैनेजर बोल रहा हूं",
        "main {co_ro} se bol raha hu", "sir main {co_ro} head office se", "madam main {co_ro} customer care se",
        "Hello, I am calling from {co_en}", "Good afternoon, this is {co_en} customer support",
    ],
    "accuse": [
        "आपके नाम का एक पार्सल पकड़ा गया है उसमें {item} मिले हैं", "आपके बैग में {item} मिले हैं", "आपके आधार कार्ड से {crime} हुआ है",
        "आपके नाम पर {crime} का केस दर्ज हुआ है", "आपके मोबाइल नंबर से {crime} हुआ है", "आपके बैंक खाते का इस्तेमाल {crime} में हुआ है",
        "आपके आधार पर एक और सिम निकाला गया है जिससे गैरकानूनी काम हो रहे हैं", "आपके नंबर से लड़कियों को गलत मैसेज भेजे गए हैं",
        "आपके नाम से फर्जी अकाउंट खोलकर लोगों को ठगा गया है", "पार्सल में {item} है जो कस्टम ने जब्त किया है",
        "aapke naam ka parcel pakda gaya hai usme {item_ro} mila hai", "aapke aadhaar se {crime_ro} hua hai", "aapke number se {crime_ro} ki complain aayi hai",
        "aapke account ka use {crime_ro} me hua hai", "aapke bag me {item_ro} mila hai",
        "A parcel in your name containing {item_en} has been seized", "Your Aadhaar has been used for {crime_en}",
        "Your bank account has been used for {crime_en}", "Your number is linked to {crime_en}",
    ],
    "threat": [
        "आपके खिलाफ गिरफ्तारी का वारंट जारी हो चुका है", "आपको अभी डिजिटल अरेस्ट किया जा रहा है", "सहयोग नहीं किया तो आपको जेल होगी",
        "आपके ऊपर मुकदमा लिखा जा रहा है", "गैर जमानती वारंट निकल चुका है", "आपका बैंक अकाउंट फ्रीज कर दिया जाएगा", "पुलिस आपके घर आ रही है",
        "आपको कोर्ट में पेश होना पड़ेगा", "आपके खिलाफ एफआईआर दर्ज हो चुकी है", "कल सुबह आपकी पेशी है वरना गिरफ्तारी होगी",
        "aapke khilaf arrest warrant jari hua hai", "aapko digital arrest kiya ja raha hai", "aap par case darj ho gaya hai", "jail jana padega",
        "police aapke ghar aa rahi hai", "aapka account freeze ho jayega",
        "An arrest warrant has been issued against you", "You are under digital arrest", "Your bank account will be frozen",
        "Police will come to your house", "A non bailable warrant has been issued",
    ],
    "secrecy": [
        "इस बारे में किसी को मत बताइए ये गोपनीय जांच है", "फोन मत काटिए", "घरवालों को मत बताना वरना वो भी फंसेंगे", "कमरे में अकेले बैठिए",
        "वीडियो कॉल पर बने रहिए", "कैमरा ऑन रखिए और कमरे से बाहर मत जाइए", "अगर पुलिस को बताया तो अच्छा नहीं होगा", "किसी से बात मत कीजिए",
        "kisi ko mat batana ye confidential hai", "call mat katna", "ghar walo ko mat batana", "video call pe bane rahiye", "camera on rakhiye",
        "police ko bataya to acha nahi hoga", "kisi se baat mat karna",
        "Do not tell anyone, this is a confidential investigation", "Do not disconnect this call", "Stay on the video call", "Don't tell your family",
    ],
    "money": [
        "{amt} रुपये इस खाते में भेज दीजिए", "वेरिफिकेशन के लिए अपने सारे पैसे आरबीआई के सेफ अकाउंट में ट्रांसफर कीजिए", "{amt} अभी जमा करवा दीजिए",
        "अपनी एफडी तोड़कर पैसे इस अकाउंट में डाल दीजिए", "{amt} गूगल पे कर दीजिए", "जांच के बाद पैसे वापस मिल जाएंगे बस अभी {amt} भेजिए",
        "इस नंबर पर {amt} फोन पे कर दो", "{amt} तैयार रखो",
        "{amt_ro} is account me bhej dijiye", "safe account me paise transfer kijiye", "{amt_ro} abhi jama karwa do", "{amt_ro} google pay kar do",
        "Transfer {amt_en} to this account for verification", "Send {amt_en} to this UPI now", "Transfer your savings to the RBI verification account",
    ],
    "escape": [
        "अगर आप चाहते हैं कि मामला यहीं खत्म हो जाए तो {amt} भेज दीजिए", "बचना है तो {amt} देने होंगे", "केस बंद करवाने के लिए {amt} लगेंगे",
        "गिरफ्तारी से बचने के लिए {amt} जमा कीजिए", "मामला रफा दफा करना है तो पैसे भेजो", "समन रद्द करवाने के लिए फीस भरनी होगी",
        "{amt} देने हैं बचने के लिए", "उसे छुड़ाना है तो अभी {amt} भेजिए",
        "case khatam karna hai to {amt_ro} bhejo", "bachna hai to {amt_ro} dene honge", "mamla rafa dafa karna hai to paise bhejo",
        "To avoid arrest, pay {amt_en} now", "Pay {amt_en} to settle the case", "Transfer the amount to prove your innocence",
    ],
    "cred": [
        "आपके फोन पर जो ओटीपी आया है वो बताइए", "एक कोड आएगा वो मुझे बता दीजिए", "कार्ड का नंबर और पीछे के तीन अंक बताइए", "अपना यूपीआई पिन डालिए",
        "नेट बैंकिंग का यूजर आईडी और पासवर्ड बताइए", "छह अंकों का कोड जो एसएमएस में आया है वो भेजिए", "जो कोड आया है वो पढ़ के सुना दीजिए",
        "पैसे पाने के लिए अपना पिन डाल दीजिए", "क्यूआर कोड स्कैन करके पिन डालिए", "एटीएम पिन कन्फर्म कीजिए",
        "jo otp aaya hai wo bata dijiye", "card ke piche ka cvv bataiye", "apna upi pin daliye", "6 digit code bata dijiye", "pin daal dena paise aa jayenge",
        "Please tell me the OTP you received", "Share your card number and CVV", "Enter your UPI PIN to receive the refund", "Read out the six digit code",
    ],
    "remote": [
        "प्ले स्टोर से एनीडेस्क डाउनलोड कीजिए", "मैं लिंक भेज रहा हूं उस पर क्लिक कीजिए", "ये एपीके फाइल इंस्टॉल कीजिए", "स्क्रीन शेयर ऑन कीजिए",
        "जो ऐप बताएं वो डाल लीजिए", "anydesk download kijiye", "link bheja hai usse app install karo", "screen share on kijiye", "ye apk install karo",
        "Please install the QuickSupport app", "Download AnyDesk so I can help you", "Click the link I sent and fill your details",
    ],
    "block": [
        "आपका सिम कार्ड चौबीस घंटे में बंद होने वाला है", "आपका केवाईसी एक्सपायर हो गया है", "आज रात आपकी बिजली काट दी जाएगी",
        "आपका बैंक अकाउंट ब्लॉक हो जाएगा", "दो घंटे में आपके सारे नंबर बंद कर दिए जाएंगे", "आपकी गैस सब्सिडी रुक गई है", "आपका पैन अपडेट नहीं है",
        "aapka sim band hone wala hai", "aapka kyc expire ho gaya hai", "aaj raat bijli kat jayegi", "aapka account block ho gaya hai",
        "Your SIM will be blocked in 24 hours", "Your power will be cut tonight", "Your account will be blocked today", "All numbers on your Aadhaar will be disconnected",
    ],
    "callback": [
        "ज्यादा जानकारी के लिए नौ दबाइए", "इस नंबर पर अफसर से तुरंत बात कीजिए", "मैं आपकी कॉल सीनियर अधिकारी को ट्रांसफर कर रहा हूं",
        "officer se connect kar rahe hai", "is number pe call kijiye", "Press nine to speak to the officer", "Call our officer immediately on this number",
    ],
    "lure": [
        "बधाई हो आपने लकी ड्रॉ में {amt} जीते हैं", "आपका लोन बिना कागज के अप्रूव हो गया है", "घर बैठे रोज पांच हजार कमाइए", "होटल को रिव्यू देने के पैसे मिलेंगे",
        "हमारे ग्रुप में पैसे एक महीने में दुगने हो जाते हैं", "आपकी बीमा पॉलिसी का पैसा मैच्योर हो गया है", "स्कॉलरशिप के {amt} आने वाले हैं",
        "आपको टाटा सफारी और {amt} कैश मिला है", "शेयर मार्केट टिप्स से तीन गुना रिटर्न",
        "aapki kbc lottery lagi hai", "part time job hai youtube like karne ke paise", "paise double ho jayenge", "loan approve ho gaya bina documents",
        "You have won a lucky draw prize", "Work from home with guaranteed daily income", "Your loan is approved without documents", "Double your money in one month",
    ],
    "fee": [
        "इनाम पाने के लिए {amt} प्रोसेसिंग फीस भरनी होगी", "पहले फाइल चार्ज {amt} जमा करना होगा", "जीएसटी के {amt} पहले भेजने होंगे",
        "वीआईपी टास्क के लिए {amt} लगाना होगा", "एनओसी चार्ज {amt} जमा करना पड़ेगा", "पहले {amt} निवेश कीजिए",
        "processing charge {amt_ro} bhejna padega", "pehle {amt_ro} invest karna hoga", "registration fee {amt_ro} jama karo",
        "First deposit {amt_en} to activate your account", "Pay a processing fee of {amt_en}", "Pay {amt_en} GST to release the prize",
    ],
    "family": [
        "मम्मी मेरा एक्सीडेंट हो गया है", "पापा मैं थाने में हूं पुलिस ने पकड़ लिया", "ये मेरा नया नंबर है पुराना फोन खो गया",
        "दीदी मैं आपके {rel} का दोस्त बोल रहा हूं उसका एक्सीडेंट हो गया", "आपका {rel} हमारे कब्जे में है", "मुझसे गलती हो गई बड़ी मुसीबत में हूं",
        "mummy mera accident ho gaya", "papa main thane me hu", "bhai ye mera naya number hai", "ek problem me hu", "aapka {rel_ro} hospital me hai",
        "Mom it's me, I lost my phone", "I'm in trouble, I'm using a friend's number", "Your son has been arrested",
    ],
    "family_hi": [
        "बेटा मैं तेरा चाचा बोल रहा हूं नया फोन लिया है", "मैं अस्पताल में भर्ती हूं ऑपरेशन है", "घर पर किसी को मत बोलना बस पैसे भेज दे",
        "दीदी मेरा फोन टूट गया ये नया सिम है", "मौसी मैं मुसीबत में हूं अभी पैसे चाहिए", "भैया मेरा एक्सीडेंट हुआ है हॉस्पिटल में हूं",
        "पुलिस ने गाड़ी पकड़ ली है छुड़ाने के लिए पैसे चाहिए", "मेरे खाते में पैसे नहीं हैं इस नंबर पर {amt} डाल दो कल लौटा दूंगा",
        "मम्मी पापा को मत बताना वो परेशान होंगे बस {amt} भेज दो", "मैं तुम्हारे पापा का दोस्त हूं उन्होंने कहा है पैसे भेजने को",
    ],
    "shame": [
        "आपकी फोटो वायरल कर देंगे", "वीडियो आपके सारे कॉन्टैक्ट्स को भेज देंगे", "पैसे नहीं दिए तो बदनाम कर देंगे", "आपकी गंदी फोटो बनाकर फैला देंगे",
        "photo viral kar denge", "video sabko bhej denge", "paise nahi diye to badnaam kar denge",
        "We will send your private video to your contacts", "Pay or we will make your photos viral",
    ],
    "giftcard": [
        "मैं आपका बॉस बोल रहा हूं मीटिंग में हूं", "मेरे लिए पचास हजार के गिफ्ट कार्ड खरीद कर कोड भेज दो", "क्लाइंट को अभी पेमेंट करना है गिफ्ट वाउचर खरीद लो",
        "main aapka boss hu meeting me hu", "gift card kharid ke code bhej do", "I'm your manager, I'm in a meeting, buy gift cards and send me the codes",
    ],
    "refund": [
        "मैंने गलती से आपके खाते में पैसे भेज दिए", "पांच हजार की जगह पचास हजार चले गए", "जो ज्यादा आया है वो वापस कर दो",
        "galti se aapke account me paise chale gaye", "jo extra aaya hai wo wapas kar do", "I sent money to you by mistake, please return it",
    ],
    "urgent": ["तुरंत कीजिए", "समय नहीं है जल्दी कीजिए", "ये आखिरी चेतावनी है", "turant karo", "jaldi kijiye time nahi hai", "Do it immediately", "This is your last warning"],
}
SCAM_RECIPES = [
    ["auth", "accuse", "threat", "secrecy", "money"], ["auth", "accuse", "threat", "escape"], ["accuse", "escape"], ["auth", "threat", "secrecy", "money"],
    ["auth", "accuse", "callback", "secrecy"], ["family", "secrecy", "money"], ["family", "money", "urgent"], ["family", "escape"],
    ["company", "block", "cred"], ["company", "block", "remote"], ["company", "cred"], ["block", "callback"], ["block", "urgent", "remote"],
    ["lure", "fee"], ["lure", "cred"], ["company", "lure", "fee"], ["refund", "urgent"], ["refund", "money"], ["auth", "money"],
    ["auth", "block", "callback"], ["company", "remote", "cred"], ["auth", "threat", "escape", "secrecy"],
    ["family_hi", "family_hi", "money"], ["family_hi", "secrecy", "money"], ["family_hi", "urgent"], ["shame", "escape"], ["shame", "money"],
    ["company", "shame", "money"], ["giftcard", "giftcard", "urgent"],
]

# ------------------------------------------------------------------ genuine moves
G = {
    "bank_ok": [
        "नमस्ते मैं आपके बैंक से बोल रही हूं आपकी किस्त पांच तारीख को कटेगी", "बैंक कभी भी ओटीपी या पिन नहीं मांगता", "अपनी ब्रांच में आकर डॉक्यूमेंट जमा कीजिए",
        "आपके खाते में पैसे जमा हुए हैं यह सूचना आपके बैंक द्वारा", "अगर लेनदेन आपने नहीं किया तो ब्रांच से संपर्क करें", "कोई भी फीस ऑनलाइन नहीं ली जाती",
        "aapki emi 5 tarikh ko kategi balance rakhiye", "bank kabhi otp nahi mangta", "branch aa jaiye documents ke saath",
        "Your EMI will be debited on the fifth", "We will never ask for your OTP or PIN", "Please visit the branch with your documents",
        "मैं आपके बैंक से आपके लोन के बारे में अपडेट देने के लिए फोन कर रहा हूं", "आपका क्रेडिट कार्ड का बिल बीस तारीख तक भर दीजिए ऐप से",
    ],
    "delivery": [
        "भैया आपका पार्सल आया है मैं गेट पर हूं", "डिलीवरी के लिए चार अंकों का कोड बता दीजिए", "आपका पता नहीं मिल रहा मंदिर के पास कौन सी गली है",
        "कैश ऑन डिलीवरी है तीन सौ चालीस रुपये", "आपका कूरियर कल आएगा", "bhaiya parcel aaya hai gate pe hu", "delivery ke liye otp bata dijiye",
        "cash on delivery hai 340 rupaye", "I'm outside your building with your order", "Please share the delivery code", "Your courier will arrive tomorrow",
        "ride start karne ke liye otp bata dijiye", "मैं ओला ड्राइवर पिकअप पॉइंट पर हूं", "Your cab driver has arrived, share the ride OTP",
    ],
    "family_ok": [
        "बेटा खाना खा लिया", "आज शाम को मामा जी आ रहे हैं", "मम्मी मेरा रिजल्ट आ गया", "हां पापा मैंने फीस जमा कर दी है", "हॉस्टल के लिए तीन हजार और चाहिए जब फ्री हो भेज देना",
        "दादी जी प्रणाम हम अगले महीने गांव आ रहे हैं", "मेरा फोन खो गया था ये नया नंबर है सेव कर ले", "मैंने तुम्हारे खाते में दस हजार भेज दिए हैं देख लेना",
        "beta khana kha liya", "papa fees jama kar di hai", "maine tumhare account me 10000 bhej diye hai", "ghar ka kiraya kal bhej dunga",
        "naya number hai save kar lena", "Hi mom, I reached the hostel safely", "I sent you the money for the books", "Dad, I'll call you after class",
        "डॉक्टर ने दवाई बदल दी है तुम अपना ध्यान रखना", "भाई कल मैच देखने चलेगा टिकट मैंने बुक कर ली है", "yaar notes bhej de kal exam hai",
    ],
    "appointment": [
        "मैं सिटी हॉस्पिटल से कल सुबह दस बजे आपका अपॉइंटमेंट है", "आपकी रिपोर्ट तैयार है शाम को ले जाइए", "कल पेरेंट टीचर मीटिंग है ग्यारह बजे आ जाइए",
        "आपकी गाड़ी की सर्विस हो गई है बिल छह हजार है काउंटर पर पेमेंट कर दीजिए", "आपका इंटरव्यू सोमवार को है ओरिजिनल डॉक्यूमेंट लेकर आइए",
        "kal subah 10 baje doctor ke saath appointment hai", "aapki report ready hai", "Your blood test reports are ready", "Your interview is on Monday at eleven",
        "Your car service is done, you can pay at the counter", "This is a reminder for your dental appointment tomorrow",
    ],
    "official_ok": [
        "मैं थाने से हेड कांस्टेबल आपके पासपोर्ट की वेरिफिकेशन के लिए कल थाने आ जाइए", "आधार कार्ड और दो फोटो लेकर आना",
        "आपके बिजली बिल की आखिरी तारीख बीस है वेबसाइट या ऑफिस में भर सकते हैं", "आपकी पॉलिसी का प्रीमियम अगले हफ्ते ड्यू है ऑफिस आकर भर सकते हैं",
        "आपके नंबर पर नया रिचार्ज प्लान उपलब्ध है ऐप देखें", "आपका रिचार्ज कल खत्म हो रहा है स्टोर आ जाइए", "gas booking ho gayi hai kal delivery hogi",
        "police verification ke liye thane aa jaiye documents lekar", "The police verification for your rental agreement is complete",
        "Your policy renewal is due, renew it on our official website", "Maintenance for this month is 2,500, pay at the society office",
        "मैं एलआईसी एजेंट बोल रहा हूं प्रीमियम की तारीख याद दिलाने के लिए", "यह एक सूचना संदेश है",
    ],
    "work": [
        "कल की मीटिंग चार बजे है फाइल मेल कर दी है", "सर प्रेजेंटेशन तैयार है", "भैया कल दुकान थोड़ी देर से खुलेगी", "माल का पेमेंट अगले हफ्ते कर दूंगा",
        "kal meeting 4 baje hai", "assignment friday tak jama karna hai", "Are we still on for dinner tonight", "I booked a table for eight",
        "मैं आपके बच्चे का ट्यूशन टीचर फीस दो हजार है जब आएं तब दे दीजिए", "क्लाइंट ने पेमेंट भेज दी है चेक कर लेना",
    ],
    "sales": [
        "सर हमारे पास आपके लिए लाइफटाइम फ्री क्रेडिट कार्ड का ऑफर है इच्छा हो तो ब्रांच आ जाइए", "नया फ्लैट प्रोजेक्ट लॉन्च हुआ है साइट विजिट के लिए आइए",
        "main hdfc bank se offer ke liye call kar raha hu interested ho to branch aaiye", "We have a new broadband plan, you can check it on our website",
    ],
}
GENUINE_RECIPES = [["bank_ok"], ["bank_ok", "bank_ok"], ["delivery"], ["delivery", "delivery"], ["family_ok"], ["family_ok", "family_ok", "family_ok"],
                   ["appointment"], ["appointment", "appointment"], ["official_ok"], ["official_ok", "official_ok"], ["work", "work"], ["sales"],
                   ["family_ok", "work"], ["delivery", "family_ok"]]


G.update({
    "home": [
        "कल सुबह इलेक्ट्रीशियन आएगा पंखा ठीक करने", "बाई आज छुट्टी पर है", "गैस वाले को बोल दो सिलेंडर कल लाए", "कारपेंटर ने दरवाजा ठीक कर दिया पैसे दे दिए",
        "पानी की टंकी साफ करवानी है रविवार को आ जाना", "दूध वाले का हिसाब महीने के आखिर में कर देंगे", "मिस्त्री जी कल काम शुरू करेंगे सीमेंट मंगवा लेना",
        "kal plumber aayega bathroom ka nal theek karne", "kaam wali didi aaj nahi aayengi", "electrician ko 500 de diye", "AC service wala 3 baje aayega",
        "The painter will start on Monday", "Please keep the keys with the neighbour, the cleaner is coming at noon",
    ],
    "social": [
        "अगले रविवार भतीजी की शादी है जरूर आना", "कल घर पर पूजा है शाम को आ जाना", "बर्थडे पार्टी सात बजे से है केक मैं ले आऊंगा",
        "सोसाइटी की मीटिंग शनिवार शाम को है", "पड़ोस वाले शर्मा जी की तबीयत ठीक नहीं है मिल आना", "दिवाली पर सब गांव चलेंगे टिकट करा ली हैं",
        "shaadi ka card bhej diya hai pura parivar aana", "kal birthday hai party rakhi hai", "society meeting sunday ko hai", "mandir me bhandara hai kal",
        "We're having a small get-together on Saturday, do come", "The wedding reception is at seven, see you there", "Happy anniversary to both of you",
    ],
    "travel": [
        "ट्रेन दो घंटे लेट है स्टेशन मत आना", "बस स्टैंड पहुंच गया हूं आधे घंटे में घर", "फ्लाइट कैंसल हो गई कल की टिकट मिली है", "ऑटो वाले को पचास रुपये दे देना",
        "train late hai main auto le lunga", "flight time pe hai airport pahunch gaya", "cab wala gate pe hai", "My train is delayed, don't wait for me",
        "I've landed, will call once I get my bag", "The school bus is running twenty minutes late today",
    ],
    "health": [
        "डॉक्टर साहब आज चार बजे के बाद बैठेंगे आपका नंबर पांचवा है", "दवाई की दुकान वाले ने बोला कल तक दवा आ जाएगी", "पापा का बीपी अब ठीक है चिंता मत करो",
        "अस्पताल का बिल काउंटर पर जमा करना है", "डिस्चार्ज कल सुबह होगा", "दांत के डॉक्टर ने सोमवार बुलाया है",
        "doctor ne kaha sab normal hai", "medicine ki dukan se dawa le aana", "mummy ki report normal aayi hai", "Your prescription is ready for pickup at the pharmacy",
        "The doctor will see you at five, please carry the old reports", "Visiting hours are from four to six",
    ],
    "money_ok": [
        "यार दो हजार उधार दे सकता है सैलरी आते ही लौटा दूंगा", "किराया अगले हफ्ते दे दूंगा", "बिजली का बिल मैंने ऐप से भर दिया", "दुकान का हिसाब कल कर लेंगे",
        "बच्चों की फीस स्कूल जाकर जमा कर दी", "राशन वाले को पैसे दे दिए", "सब्जी वाले को यूपीआई कर दिया", "तुम्हारे खाते में तीन हजार डाल दिए हैं किताबें ले लेना",
        "bhai 500 bhej de kal de dunga", "maine cab ke 800 transfer kar diye", "kiraya kal tak de dunga", "emi maine bhar di hai papa",
        "I'll transfer my share of the dinner tonight", "Can you lend me two thousand till Friday", "I paid the electricity bill on the app",
    ],
    "office": [
        "आपकी सैलरी खाते में आ गई है सैलरी स्लिप मेल कर दी है", "कल ऑफिस आधा दिन है", "क्लाइंट मीटिंग शिफ्ट हो गई है", "रिपोर्ट शाम तक भेज देना",
        "salary credit ho gayi hai", "kal team lunch hai", "Your leave has been approved", "Please send the report by evening", "The meeting has moved to three",
    ],
    "gov_ok": [
        "आपका पासपोर्ट स्पीड पोस्ट से भेज दिया गया है", "राशन कार्ड बन गया है दफ्तर से ले लीजिए", "पानी का बिल नगर निगम की वेबसाइट से भरें",
        "आपका खोया हुआ फोन मिल गया है पहचान पत्र लेकर थाने आकर ले जाइए", "आपकी शिकायत पर कार्रवाई हो गई है", "कल सुबह दस से दो बजे तक मरम्मत के कारण बिजली बंद रहेगी",
        "passport dispatch ho gaya hai", "aapka phone mil gaya hai thane aakar le jaiye", "Your voter ID card is ready for collection", "Water supply will be off tomorrow morning for repairs",
        "बैंक ऐप में जाकर कार्ड खुद ब्लॉक कर दीजिए हम कोई डिटेल नहीं मांगेंगे", "आपका नया डेबिट कार्ड डाक से आ रहा है", "Your address change request has been processed, no action is needed",
    ],
    "school": [
        "मैडम आपके बेटे ने आज होमवर्क नहीं किया", "आपकी बेटी क्लास में बहुत अच्छा कर रही है", "कल स्कूल में खेल दिवस है बच्चे को सफेद ड्रेस में भेजिए",
        "आपके बेटे को हल्का बुखार है आकर ले जाइए", "ट्यूशन की फीस अगले हफ्ते तक दे दीजिए", "बच्चे का टिफिन घर पर रह गया",
        "mam aapke bete ne homework nahi kiya", "aapki beti ka result accha aaya", "kal parent teacher meeting hai", "aapke bete ko football team me liya hai",
        "Your son did not submit his homework today", "Your daughter has been selected for the science fair", "Please send the permission slip by Monday",
        "Hi son, the money for your fees is in your account now", "Pay it at the college office and send me the receipt", "बेटा फीस तेरे खाते में डाल दी है कॉलेज ऑफिस में जमा कर देना",
    ],
    "shop": [
        "आपकी किताबें आ गई हैं दुकान पर आकर ले जाइए", "जो कुर्ता आपने सिलवाया था वो तैयार है", "आपका फोन रिपेयर हो गया है शाम को ले जाना", "ऑर्डर कल डिलीवर होगा",
        "saree ka blouse ready hai", "aapka order pack ho gaya hai", "return pickup kal hoga box ready rakhiye", "Your order has been shipped and will arrive on Thursday",
        "The tailor says the suit will be ready by Sunday",
    ],
})
GENUINE_RECIPES += [["school"], ["school", "school"], ["school", "family_ok"], ["home"], ["home", "home"], ["social"], ["social", "social"], ["travel"], ["travel", "family_ok"], ["health"], ["health", "health"],
                    ["money_ok"], ["money_ok", "family_ok"], ["office"], ["office", "work"], ["gov_ok"], ["gov_ok", "gov_ok"], ["shop"], ["shop", "money_ok"]]

# ------------------------------------------------------------------ speech-to-text style noise
SWAPS = [("ी", "ि"), ("ि", "ी"), ("ू", "ु"), ("ु", "ू"), ("ं", ""), ("ें", "े"), ("ैं", "ै"), ("़", ""), ("ॉ", "ो"), ("्र", "र"),
         ("श", "स"), ("ण", "न"), ("व", "ब"), ("ै", "े"), ("ढ़", "ड"), ("ड़", "ड"), ("ख", "क"), ("घ", "ग"), ("ध", "द"), ("थ", "त"),
         ("ज़", "ज"), ("क्ष", "छ"), ("ई", "इ"), ("ऊ", "उ"), ("य", "ए"), ("्", "")]
RO_SWAPS = [("aa", "a"), ("ee", "i"), ("oo", "u"), ("h", ""), ("w", "v"), ("z", "j"), ("ai", "e"), ("e", "a"), ("i", "e"), ("k", "kh")]


def noisy(text: str, p: float = 0.25) -> str:
    words = text.split()
    out = []
    for w in words:
        if len(words) > 4 and R.random() < 0.04:
            continue  # a dropped word
        if R.random() < p:
            if any("\u0900" <= ch <= "\u097f" for ch in w):
                a, b = R.choice(SWAPS)
                if a in w:
                    w = w.replace(a, b, 1)
            else:
                a, b = R.choice(RO_SWAPS)
                if a in w.lower():
                    w = w.lower().replace(a, b, 1)
        out.append(w)
    t = " ".join(out)
    if R.random() < 0.3:
        t = t.replace(",", "").replace(".", "").replace("'", "")
    return t


def sample(moves: dict, recipe: list[str]) -> str:
    """A window of the call: 1 to 4 consecutive moves, joined like speech-to-text segments."""
    k = R.randint(1, min(4, len(recipe)))
    start = R.randint(0, len(recipe) - k)
    return " ".join(fill(R.choice(moves[m])) for m in recipe[start:start + k])


def main(n_scam: int = 8000, n_genuine: int = 10000):
    rows = set()
    weak = {"auth", "company", "urgent"}  # a window with only these is not enough to call it a scam
    while sum(1 for r in rows if r[1] == 1) < n_scam:
        rec = R.choice(SCAM_RECIPES)
        k = R.randint(1, min(4, len(rec)))
        start = R.randint(0, len(rec) - k)
        part = rec[start:start + k]
        if set(part) <= weak:
            continue
        t = " ".join(fill(R.choice(S[m])) for m in part)
        rows.add((t, 1))
        rows.add((noisy(t), 1))
    while sum(1 for r in rows if r[1] == 0) < n_genuine:
        t = sample(G, R.choice(GENUINE_RECIPES))
        rows.add((t, 0))
        rows.add((noisy(t), 0))
    # openers on their own are ambiguous: real banks and police call too
    for m in ("auth", "company"):
        for s in S[m]:
            for _ in range(4):
                rows.add((fill(s), 0))
    extra = ROOT / "data" / "extra_utterances.csv"
    if extra.exists():
        with open(extra, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                rows.add((r["text"], int(r["label"])))
    out = ROOT / "data" / "train_utterances.csv"
    rows = sorted(rows)
    R.shuffle(rows)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["text", "label"])
        w.writerows(rows)
    print(f"wrote {len(rows)} rows ({sum(r[1] for r in rows)} scam) to {out}")


if __name__ == "__main__":
    main()
