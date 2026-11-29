import re
import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Mini Gemini Logic & Anomaly Copilot",
    layout="wide",
)

TEST_SCENARIOS = {
    "1. बजट और बड़े उछाल का सवाल (₹25,000 बजट vs ₹6,500 खर्च)": {
        "prompt": "अगर मेरा मासिक बजट ₹25,000 है और किसी श्रेणी में ₹6,500 का एक ही बड़ा खर्च आ जाए, तो क्या यह असामान्य स्पाइक माना जाएगा और अगले महीने की सुरक्षित सीमा क्या होनी चाहिए?",
        "domain": "Household Budget & Expense",
        "budget": 25000.0,
        "total_spent": 14500.0,
        "current_entry": 6500.0,
        "category_avg": 2400.0,
        "peak_value": 0.0,
        "normal_value": 0.0,
    },
    "2. बिजली / पीक लोड का सवाल (2x पीक लोड व 25% बजट शेयर)": {
        "prompt": "अगर पीक आवर्स में बिजली का खर्च सामान्य समय से दोगुना हो जाए और बजट का 25% हिस्सा अकेले खा जाए, तो कौन-सा अलर्ट आना चाहिए?",
        "domain": "Electricity & Peak Load",
        "budget": 6000.0,
        "total_spent": 4200.0,
        "current_entry": 1500.0,
        "category_avg": 750.0,
        "peak_value": 1500.0,
        "normal_value": 750.0,
    },
    "3. सीमा कम करने का सवाल (₹5,000 से ₹3,500 सीमा vs ₹3,350 खर्च)": {
        "prompt": "अगर मैं अपनी मासिक सीमा ₹5,000 से घटाकर ₹3,500 कर दूँ जबकि कुल खर्च ₹3,350 है, तो आगे क्या जोखिम रहेगा?",
        "domain": "Grocery / Monthly Limit",
        "budget": 3500.0,
        "total_spent": 3350.0,
        "current_entry": 1500.0,
        "category_avg": 837.5,
        "peak_value": 0.0,
        "normal_value": 0.0,
    },
    "4. सामान्य स्थिति का सवाल (औसत के अंदर खर्च)": {
        "prompt": "अगर रोज़मर्रा के खर्च औसत के अंदर हैं और कोई बड़ी छलांग नहीं है, तो को-पायलट को क्या स्टेटस दिखाना चाहिए?",
        "domain": "Household Budget & Expense",
        "budget": 20000.0,
        "total_spent": 8200.0,
        "current_entry": 1150.0,
        "category_avg": 1100.0,
        "peak_value": 0.0,
        "normal_value": 0.0,
    },
    "5. ओवर-बजट चेतावनी (₹12,000 सीमा पर ₹13,200 खर्च)": {
        "prompt": "मेरा मासिक बजट ₹12,000 तय था लेकिन अभी तक ₹13,200 खर्च हो चुके हैं और ₹1,800 का एक और बिल बाकी है। स्थिति क्या है?",
        "domain": "Household Budget & Expense",
        "budget": 12000.0,
        "total_spent": 13200.0,
        "current_entry": 1800.0,
        "category_avg": 1500.0,
        "peak_value": 0.0,
        "normal_value": 0.0,
    },
    "6. किराना लिस्ट का बड़ा आइटम (₹5,000 सीमा में ₹1,500 ड्राई फ्रूट्स)": {
        "prompt": "अगर ₹5,000 की राशन सीमा में कुल खर्च ₹3,350 है, लेकिन अकेले ड्राई फ्रूट्स ₹1,500 के हैं जबकि बाकी सामान का औसत ₹616 है, तो क्या स्पाइक अलर्ट लगेगा?",
        "domain": "Grocery / Monthly Limit",
        "budget": 5000.0,
        "total_spent": 3350.0,
        "current_entry": 1500.0,
        "category_avg": 616.67,
        "peak_value": 0.0,
        "normal_value": 0.0,
    },
    "7. गर्मियों में AC पीक लोड सर्ज (₹4,500 बिजली बजट)": {
        "prompt": "बिजली का मासिक बजट ₹4,500 है। बेडरूम AC का पीक-आवर बिल अकेले ₹1,650 आ गया जबकि सामान्य श्रेणी औसत ₹650 है। क्या यह हाई अलर्ट है?",
        "domain": "Electricity & Peak Load",
        "budget": 4500.0,
        "total_spent": 3400.0,
        "current_entry": 1650.0,
        "category_avg": 650.0,
        "peak_value": 1650.0,
        "normal_value": 600.0,
    },
    "8. पढ़ाई और किताबों पर अचानक खर्च (₹18,000 बजट)": {
        "prompt": "मासिक बजट ₹18,000 है। पढ़ाई और किताबों का औसत खर्च ₹900 रहता है, पर इस महीने नई गाइड्स और कोर्स के लिए ₹2,700 खर्च हुए। इसे कैसे रेट किया जाए?",
        "domain": "Household Budget & Expense",
        "budget": 18000.0,
        "total_spent": 10500.0,
        "current_entry": 2700.0,
        "category_avg": 900.0,
        "peak_value": 0.0,
        "normal_value": 0.0,
    },
    "9. UPI छोटे लेनदेन लेकिन कुल बजट 88% खत्म": {
        "prompt": "कोई भी एक खर्च ₹1,200 से बड़ा नहीं है (मौजूदा एंट्री ₹950, औसत ₹850), लेकिन ₹15,000 के बजट में से ₹13,200 खर्च हो चुके हैं। क्या यह पूरी तरह सुरक्षित है?",
        "domain": "Household Budget & Expense",
        "budget": 15000.0,
        "total_spent": 13200.0,
        "current_entry": 950.0,
        "category_avg": 850.0,
        "peak_value": 0.0,
        "normal_value": 0.0,
    },
    "10. वॉटर पंप और मोटर में अचानक उछाल": {
        "prompt": "₹5,000 बिजली बजट में वॉटर पंप का सामान्य खर्च ₹300 रहता है, लेकिन लीकेज की वजह से इस बार ₹950 का लोड आया। क्या यह स्पाइक है?",
        "domain": "Electricity & Peak Load",
        "budget": 5000.0,
        "total_spent": 2400.0,
        "current_entry": 950.0,
        "category_avg": 300.0,
        "peak_value": 950.0,
        "normal_value": 450.0,
    },
    "11. अचानक रिपेयर का झटका (₹22,000 बजट में ₹7,200 खर्च)": {
        "prompt": "₹22,000 के मासिक बजट में अचानक फ्रिज/वाशिंग मशीन रिपेयर पर ₹7,200 लग गए, जबकि श्रेणी औसत ₹1,200 है। अगला कदम क्या होना चाहिए?",
        "domain": "Household Budget & Expense",
        "budget": 22000.0,
        "total_spent": 16800.0,
        "current_entry": 7200.0,
        "category_avg": 1200.0,
        "peak_value": 0.0,
        "normal_value": 0.0,
    },
    "12. पीक आवर्स बनाम सामान्य समय संतुलित स्थिति": {
        "prompt": "बिजली का बजट ₹6,000 है, कुल बिल ₹2,800 है, पीक आवर्स में ₹700 और सामान्य समय में ₹800 खर्च हुए। औसत ₹680 है। क्या सब ठीक है?",
        "domain": "Electricity & Peak Load",
        "budget": 6000.0,
        "total_spent": 2800.0,
        "current_entry": 700.0,
        "category_avg": 680.0,
        "peak_value": 700.0,
        "normal_value": 800.0,
    },
    "13. सफर / कम्यूट खर्च में 2.4x बढ़ोतरी": {
        "prompt": "₹16,000 बजट में कम्यूट का औसत खर्च ₹1,100 है, लेकिन इस महीने ₹2,640 लग गए। कुल खर्च ₹9,600 है। कौन-सा स्टेटस आएगा?",
        "domain": "Household Budget & Expense",
        "budget": 16000.0,
        "total_spent": 9600.0,
        "current_entry": 2640.0,
        "category_avg": 1100.0,
        "peak_value": 0.0,
        "normal_value": 0.0,
    },
    "14. सीमा के ठीक किनारे (96% बजट उपयोग)": {
        "prompt": "मेरा बजट ₹10,000 है और कुल खर्च ₹9,600 पहुँच चुका है, हालाँकि आज का खर्च सिर्फ ₹600 है (औसत ₹650)। क्या अलर्ट दिखेगा?",
        "domain": "Household Budget & Expense",
        "budget": 10000.0,
        "total_spent": 9600.0,
        "current_entry": 600.0,
        "category_avg": 650.0,
        "peak_value": 0.0,
        "normal_value": 0.0,
    },
    "15. भारी हीटर लोड (एक ही एंट्री बजट का 32%)": {
        "prompt": "₹4,000 के बिजली बजट में वॉटर हीटर ने अकेले ₹1,280 की बिजली खा ली (श्रेणी औसत ₹700, पीक लोड ₹1,280 बनाम सामान्य ₹500)। फैसला क्या होगा?",
        "domain": "Electricity & Peak Load",
        "budget": 4000.0,
        "total_spent": 3100.0,
        "current_entry": 1280.0,
        "category_avg": 700.0,
        "peak_value": 1280.0,
        "normal_value": 500.0,
    },
    "16. त्योहार / मेहमान नवाज़ी में ग्रॉसरी उछाल": {
        "prompt": "₹20,000 के घरेलू बजट में ग्रॉसरी का औसत ₹2,200 रहता है, लेकिन मेहमान आने से ₹4,600 खर्च हो गए और कुल खर्च ₹15,500 हो गया है।",
        "domain": "Grocery / Monthly Limit",
        "budget": 20000.0,
        "total_spent": 15500.0,
        "current_entry": 4600.0,
        "category_avg": 2200.0,
        "peak_value": 0.0,
        "normal_value": 0.0,
    },
}


def extract_numbers_from_text(text: str):
    """Extract numeric values from custom user prompt if user types freeform numbers."""
    cleaned = text.replace(",", "").replace("₹", " ")
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", cleaned)]
    return nums


def run_logic_and_anomaly_engine(
    budget: float,
    total_spent: float,
    current_entry: float,
    category_avg: float,
    peak_value: float,
    normal_value: float,
    spike_multiplier: float,
    budget_share_limit_pct: float,
    budget_utilization_warn_pct: float,
    safe_cap_buffer_pct: float,
):
    remaining = budget - total_spent
    utilization_pct = (total_spent / budget * 100) if budget > 0 else 0.0
    entry_budget_share_pct = (current_entry / budget * 100) if budget > 0 else 0.0
    avg_ratio = (current_entry / category_avg) if category_avg > 0 else 0.0
    peak_ratio = (peak_value / normal_value) if normal_value > 0 else 0.0

    flags = []
    reasons = []

    if category_avg > 0 and current_entry > (category_avg * spike_multiplier):
        flags.append("SPIKE_ALERT")
        reasons.append(
            f"मौजूदा खर्च/एंट्री (₹{current_entry:,.2f}) अपनी श्रेणी औसत (₹{category_avg:,.2f}) का **{avg_ratio:.2f}x** है, जो तय सीमा **{spike_multiplier:.1f}x** से ज़्यादा है।"
        )

    if entry_budget_share_pct >= budget_share_limit_pct:
        if "SPIKE_ALERT" not in flags:
            flags.append("SPIKE_ALERT")
        reasons.append(
            f"यह अकेली एंट्री कुल मासिक बजट (₹{budget:,.2f}) का **{entry_budget_share_pct:.1f}%** हिस्सा खा रही है (थ्रेशोल्ड: **{budget_share_limit_pct:.0f}%**)। "
        )

    if peak_value > 0 and normal_value > 0 and peak_ratio >= spike_multiplier:
        if "SPIKE_ALERT" not in flags:
            flags.append("SPIKE_ALERT")
        reasons.append(
            f"पीक आवर्स खर्च (₹{peak_value:,.2f}) सामान्य समय (₹{normal_value:,.2f}) का **{peak_ratio:.2f}x** हो गया है।"
        )

    if total_spent > budget:
        flags.append("RISK_WARNING")
        reasons.append(
            f"कुल खर्च (₹{total_spent:,.2f}) मासिक बजट (₹{budget:,.2f}) को पार कर गया है (अतिरिक्त खर्च: **₹{abs(remaining):,.2f}**)। "
        )
    elif utilization_pct >= budget_utilization_warn_pct:
        flags.append("RISK_WARNING")
        reasons.append(
            f"मासिक बजट का **{utilization_pct:.1f}%** हिस्सा इस्तेमाल हो चुका है और अब सिर्फ़ **₹{remaining:,.2f}** बचा है (चेतावनी स्तर: **{budget_utilization_warn_pct:.0f}%**)। "
        )

    if "SPIKE_ALERT" in flags and "RISK_WARNING" in flags:
        verdict = "HIGH_ALERT"
    elif "SPIKE_ALERT" in flags or total_spent > budget:
        verdict = "HIGH_ALERT"
    elif "RISK_WARNING" in flags or avg_ratio >= (spike_multiplier * 0.8):
        verdict = "WATCH_CLOSELY"
    else:
        verdict = "SAFE"

    if not reasons:
        reasons.append(
            f"खर्च (₹{current_entry:,.2f}) श्रेणी औसत (₹{category_avg:,.2f}, अनुपात **{avg_ratio:.2f}x**) और बजट सीमा ({utilization_pct:.1f}% उपयोग) दोनों के सुरक्षित दायरे में है।"
        )

    base_for_cap = min(current_entry, category_avg * 1.25) if category_avg > 0 else current_entry
    recommended_safe_cap = base_for_cap * (1 + safe_cap_buffer_pct / 100.0)
    max_prudent_cap = budget * (budget_share_limit_pct / 100.0)
    final_safe_cap = min(recommended_safe_cap, max_prudent_cap) if max_prudent_cap > 0 else recommended_safe_cap

    if verdict == "HIGH_ALERT":
        next_step = (
            f"अगले महीने इस श्रेणी के लिए अधिकतम सुरक्षित सीमा (**Safe Cap**) **₹{final_safe_cap:,.2f}** तय करें, "
            f"गैर-ज़रूरी बड़े खर्च/पीक-आवर लोड तुरंत रोकें और बचे हुए बजट (**₹{max(remaining, 0):,.2f}**) में ही महीना पूरा करें।"
        )
    elif verdict == "WATCH_CLOSELY":
        next_step = (
            f"बचे हुए **₹{max(remaining, 0):,.2f}** बजट को छोटे दैनिक हिस्सों में बाँटें और अगली बार के लिए श्रेणी सीमा **₹{final_safe_cap:,.2f}** पर लॉक रखें।"
        )
    else:
        next_step = (
            f"वर्तमान पैटर्न संतुलित है। अगले महीने के लिए **₹{final_safe_cap:,.2f}** की सुरक्षित सीमा रखकर बचत जारी रखें।"
        )

    return {
        "verdict": verdict,
        "flags": flags if flags else ["NO_ANOMALY"],
        "remaining": remaining,
        "utilization_pct": utilization_pct,
        "entry_budget_share_pct": entry_budget_share_pct,
        "avg_ratio": avg_ratio,
        "peak_ratio": peak_ratio,
        "reasons": reasons,
        "safe_cap": final_safe_cap,
        "next_step": next_step,
    }


with st.sidebar:
    st.header("Rule & Anomaly Engine Controls")
    spike_multiplier = st.slider(
        "Spike Multiplier (vs Category Avg / Normal Load)",
        min_value=1.2,
        max_value=4.0,
        value=2.0,
        step=0.1,
    )
    budget_share_limit_pct = st.slider(
        "Single Entry Budget Share Alert (%)",
        min_value=10.0,
        max_value=50.0,
        value=25.0,
        step=1.0,
    )
    budget_utilization_warn_pct = st.slider(
        "Total Budget Utilization Risk Warning (%)",
        min_value=50.0,
        max_value=95.0,
        value=80.0,
        step=5.0,
    )
    safe_cap_buffer_pct = st.slider(
        "Next Month Safe Cap Buffer (%)",
        min_value=0,
        max_value=40,
        value=10,
        step=5,
    )

st.title("Mini Gemini Logic & Anomaly Copilot")
st.caption("सवाल पूछें या टेस्ट परिदृश्य चुनें — को-पायलट नियम, गणित और अगला कदम बताएगा।")

st.subheader("1. सवाल / स्थिति पूछने का बॉक्स (Ask the Copilot)")

selected_preset = st.selectbox(
    "तैयार टेस्ट सवाल चुनें (16 Ready-to-Ask Prompts):",
    ["Custom Question (अपना खुद का सवाल लिखें)"] + list(TEST_SCENARIOS.keys()),
)

if selected_preset != "Custom Question (अपना खुद का सवाल लिखें)":
    preset = TEST_SCENARIOS[selected_preset]
    default_prompt = preset["prompt"]
    default_domain = preset["domain"]
    default_budget = preset["budget"]
    default_total_spent = preset["total_spent"]
    default_entry = preset["current_entry"]
    default_avg = preset["category_avg"]
    default_peak = preset["peak_value"]
    default_normal = preset["normal_value"]
else:
    default_prompt = ""
    default_domain = "Household Budget & Expense"
    default_budget = 25000.0
    default_total_spent = 12000.0
    default_entry = 3000.0
    default_avg = 1500.0
    default_peak = 0.0
    default_normal = 0.0

user_question = st.text_area(
    "अपना सवाल या स्थिति लिखें:",
    value=default_prompt,
    height=90,
    placeholder="उदाहरण: अगर मेरा मासिक बजट ₹25,000 है और किसी श्रेणी में ₹6,500 का खर्च आ जाए, तो क्या होगा?",
)

if selected_preset == "Custom Question (अपना खुद का सवाल लिखें)" and user_question.strip():
    extracted = extract_numbers_from_text(user_question)
    if len(extracted) >= 2:
        default_budget = max(extracted[0], extracted[1])
        default_entry = min(extracted[0], extracted[1])
        default_total_spent = max(default_total_spent, default_entry)

st.markdown("**आंकड़े जाँचें या बदलें (Scenario Parameters):**")
col1, col2, col3 = st.columns(3)
with col1:
    domain = st.selectbox(
        "डोमेन / क्षेत्र",
        ["Household Budget & Expense", "Electricity & Peak Load", "Grocery / Monthly Limit"],
        index=["Household Budget & Expense", "Electricity & Peak Load", "Grocery / Monthly Limit"].index(default_domain),
    )
    budget = st.number_input("मासिक बजट / सीमा (₹)", min_value=100.0, value=float(default_budget), step=250.0)
with col2:
    total_spent = st.number_input("अब तक का कुल खर्च (₹)", min_value=0.0, value=float(default_total_spent), step=250.0)
    current_entry = st.number_input("मौजूदा खर्च / बड़ी एंट्री (₹)", min_value=0.0, value=float(default_entry), step=100.0)
with col3:
    category_avg = st.number_input("श्रेणी का औसत खर्च (₹)", min_value=0.0, value=float(default_avg), step=100.0)
    peak_value = st.number_input("पीक लोड खर्च (वैकल्पिक, ₹)", min_value=0.0, value=float(default_peak), step=100.0)
    normal_value = st.number_input("सामान्य समय खर्च (वैकल्पिक, ₹)", min_value=0.0, value=float(default_normal), step=100.0)

analyze_clicked = st.button("को-पायलट से विश्लेषण कराएँ (Analyze & Decide)", type="primary")

if analyze_clicked or user_question.strip():
    result = run_logic_and_anomaly_engine(
        budget=budget,
        total_spent=total_spent,
        current_entry=current_entry,
        category_avg=category_avg,
        peak_value=peak_value,
        normal_value=normal_value,
        spike_multiplier=spike_multiplier,
        budget_share_limit_pct=budget_share_limit_pct,
        budget_utilization_warn_pct=budget_utilization_warn_pct,
        safe_cap_buffer_pct=safe_cap_buffer_pct,
    )

    st.divider()
    st.subheader("2. को-पायलट का फ़ैसला और गणित (Why + Calculation + Next Step)")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Final Status", result["verdict"])
    m2.metric("Active Flags", ", ".join(result["flags"]))
    m3.metric("Remaining Budget", f"₹{result['remaining']:,.2f}", f"{result['utilization_pct']:.1f}% used")
    m4.metric("Recommended Safe Cap", f"₹{result['safe_cap']:,.2f}")

    if result["verdict"] == "HIGH_ALERT":
        st.error(f"**सीधा फ़ैसला / उत्तर:** `{result['verdict']}` | अलर्ट टैग: `{', '.join(result['flags'])}`")
    elif result["verdict"] == "WATCH_CLOSELY":
        st.warning(f"**सीधा फ़ैसला / उत्तर:** `{result['verdict']}` | अलर्ट टैग: `{', '.join(result['flags'])}`")
    else:
        st.success(f"**सीधा फ़ैसला / उत्तर:** `{result['verdict']}` | अलर्ट टैग: `{', '.join(result['flags'])}`")

    st.markdown("### वजह और हिसाब (Why & Calculation)")
    for r in result["reasons"]:
        st.markdown(f"- {r}")

    calc_table = pd.DataFrame(
        [
            {"Metric": "Monthly Budget / Limit", "Value": f"₹{budget:,.2f}"},
            {"Metric": "Total Spent So Far", "Value": f"₹{total_spent:,.2f} ({result['utilization_pct']:.1f}% of budget)"},
            {"Metric": "Remaining Budget", "Value": f"₹{result['remaining']:,.2f}"},
            {"Metric": "Current Entry vs Category Avg", "Value": f"₹{current_entry:,.2f} vs ₹{category_avg:,.2f} ({result['avg_ratio']:.2f}x)"},
            {"Metric": "Single Entry Budget Share", "Value": f"{result['entry_budget_share_pct']:.1f}% (Limit: {budget_share_limit_pct:.0f}%)"},
            {"Metric": "Next Month Recommended Safe Cap", "Value": f"₹{result['safe_cap']:,.2f}"},
        ]
    )
    st.table(calc_table)

    st.markdown("### अगला कदम (Next Step)")
    st.info(result["next_step"])

st.divider()
st.subheader("3. प्रैक्टिस और टेस्टिंग के लिए सभी 16 सवालों की सूची")
qa_rows = []
for title, info in TEST_SCENARIOS.items():
    res = run_logic_and_anomaly_engine(
        budget=info["budget"],
        total_spent=info["total_spent"],
        current_entry=info["current_entry"],
        category_avg=info["category_avg"],
        peak_value=info["peak_value"],
        normal_value=info["normal_value"],
        spike_multiplier=spike_multiplier,
        budget_share_limit_pct=budget_share_limit_pct,
        budget_utilization_warn_pct=budget_utilization_warn_pct,
        safe_cap_buffer_pct=safe_cap_buffer_pct,
    )
    qa_rows.append(
        {
            "Scenario": title,
            "Test Prompt": info["prompt"],
            "Expected Verdict": res["verdict"],
            "Flags": ", ".join(res["flags"]),
            "Safe Cap": f"₹{res['safe_cap']:,.2f}",
        }
    )

st.dataframe(pd.DataFrame(qa_rows), use_container_width=True)
