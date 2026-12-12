"""Chai & Calories - a Pakistani-food calorie tracker (Streamlit + Groq)."""
import html
import json
import uuid
import datetime as dt

import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Chai & Calories", page_icon="☕", layout="wide")
S = st.session_state

# ───────────────────────── Constants ─────────────────────────
MODEL = "llama-3.1-8b-instant"  # free Groq model; change here if Groq renames it
ACTIVITY = {
    "Sedentary (desk job, little exercise)": 1.2,
    "Lightly active (exercise 1-3 days/week)": 1.375,
    "Moderately active (exercise 3-5 days/week)": 1.55,
    "Very active (exercise 6-7 days/week)": 1.725,
    "Extra active (physical job + training)": 1.9,
}
GOALS = {
    "Maintain weight": 0,
    "Gradual loss (about 0.4 kg/week)": -400,
    "Gradual gain (about 0.3 kg/week)": 300,
}
MIN_KCAL = {"Male": 1500, "Female": 1200}  # never go below these
MEALS = ["Breakfast", "Lunch", "Dinner", "Snacks"]
MEAL_ICON = {"Breakfast": "🌅", "Lunch": "☀️", "Dinner": "🌙", "Snacks": "🍪"}
SPLIT = {"p": 0.20, "c": 0.50, "f": 0.30}   # share of calories
KCAL_PER_G = {"p": 4, "c": 4, "f": 9}
FALLBACK_TIP = ("You're doing a lovely job by simply keeping track. Try to include a "
                "protein (daal, egg, chicken or dahi) and some vegetables or fruit in "
                "each meal, and sip water through the day.")

# name | household portion | grams | kcal | protein | carbs | fat   (per ONE portion)
RAW_FOODS = """Roti (whole wheat)|1 medium roti|40|115|3.5|23|0.8
Phulka|1 phulka|30|85|2.7|17|0.4
Naan|1 medium naan|90|260|8|45|5
Paratha (plain)|1 paratha|80|260|5|34|11
Aloo paratha|1 paratha|120|300|6|40|13
Puri|1 puri|35|120|2.5|14|6
Boiled rice (chawal)|1 cup|160|205|4.3|45|0.4
Chicken biryani|1 plate|300|490|22|60|17
Vegetable pulao|1 cup|200|320|8|48|10
Daal masoor|1 katori|150|170|9|20|6
Daal chana|1 katori|150|210|10|24|8
Daal mash|1 katori|150|190|9|20|8
Chicken karahi|1 katori|150|300|24|6|20
Chicken salan|1 katori|150|280|22|6|18
Beef salan|1 katori|150|330|22|6|24
Mutton curry|1 katori|150|360|21|6|28
Aloo gosht|1 katori|200|330|16|16|22
Nihari|1 bowl|250|450|28|8|34
Haleem|1 bowl|250|330|20|28|15
Chana masala (chole)|1 katori|150|230|9|30|8
Aloo gobi|1 katori|150|150|3|17|8
Aloo matar|1 katori|150|160|4|20|7
Bhindi (okra)|1 katori|150|130|3|10|9
Palak paneer|1 katori|150|220|10|8|17
Seekh kebab|1 piece|60|130|9|2|9
Chapli kebab|1 piece|90|230|13|8|16
Shami kebab|1 piece|50|110|6|7|7
Chicken tikka|2 pieces|100|165|25|3|6
Chicken shawarma roll|1 roll|200|430|22|38|20
Plain yogurt (dahi)|1 katori|150|90|5|7|5
Raita|1 katori|100|60|3|5|3
Sweet lassi|1 glass|250|190|6|32|4
Chai (doodh patti, 1 tsp sugar)|1 cup|150|55|2|8|2
Milk (full cream)|1 glass|240|150|8|12|8
Egg (boiled)|1 egg|50|78|6|0.6|5
Omelette (2 eggs, oil)|1 plate|120|200|13|1.5|15
Oats with milk|1 bowl|250|220|9|32|6
Samosa (fried)|1 piece|60|160|3|16|9
Pakora|4 pieces|60|190|5|16|12
Chana chaat|1 plate|150|210|9|32|5
Fruit chaat|1 bowl|150|110|1|26|0.5
Banana|1 medium|118|105|1.3|27|0.4
Apple|1 medium|180|95|0.5|25|0.3
Mango|1 cup sliced|165|100|1.4|25|0.6
Dates (khajoor)|3 pieces|24|66|0.6|18|0
Kheer|1 katori|150|240|6|34|9
Gulab jamun|1 piece|40|150|2|22|6
Suji halwa|1 katori|100|260|3|38|11
Jalebi|2 pieces|50|180|1|32|5
Roasted chana|1 small handful|30|110|6|18|2
Peanuts (roasted)|1 small handful|30|170|7|5|14
Tea biscuits|2 pieces|20|90|1.3|14|3.5
Salad (cucumber, tomato, onion)|1 plate|100|25|1|5|0.2
Nimbu pani (sweet)|1 glass|250|80|0|20|0"""
ACT_EMOJI = dict(zip(ACTIVITY, ["🪑", "🚶", "🏃", "🏋️", "🔥"]))
GOAL_EMOJI = dict(zip(GOALS, ["⚖️", "🌱", "💪"]))
BLOCK_AGE = ("Calorie targets are not provided under 18, because growing bodies have different needs. "
             "Please speak with a doctor or registered dietitian for personal guidance. 💛")
BLOCK_PREG = ("Needs during pregnancy and breastfeeding are different and very individual. "
              "Please ask your doctor or a registered dietitian for a target that is right for you. 💛")
EMOJI = [("biryani", "🍛"), ("pulao", "🍛"), ("shawarma", "🌯"), ("paratha", "🫓"), ("roti", "🫓"), ("phulka", "🫓"),
         ("naan", "🫓"), ("puri", "🫓"), ("rice", "🍚"), ("chawal", "🍚"), ("daal", "🍲"), ("nihari", "🍲"),
         ("haleem", "🍲"), ("karahi", "🍗"), ("tikka", "🍢"), ("kebab", "🍢"), ("chicken", "🍗"), ("beef", "🥩"),
         ("mutton", "🥩"), ("gosht", "🥩"), ("curry", "🍛"), ("chaat", "🥗"), ("salad", "🥗"), ("chana", "🫘"),
         ("raita", "🥣"), ("yogurt", "🥣"), ("dahi", "🥣"), ("oats", "🥣"), ("lassi", "🥛"), ("milk", "🥛"),
         ("chai", "☕"), ("omelette", "🍳"), ("egg", "🥚"), ("samosa", "🥟"), ("pakora", "🧆"), ("banana", "🍌"),
         ("apple", "🍎"), ("mango", "🥭"), ("dates", "🌴"), ("kheer", "🍮"), ("halwa", "🍮"), ("gulab", "🍩"),
         ("jalebi", "🍥"), ("peanut", "🥜"), ("biscuit", "🍪"), ("nimbu", "🍋"), ("bhindi", "🥬"),
         ("palak", "🥬"), ("aloo", "🥔")]


def emo(name):
    n = name.lower()
    return next((e for k, e in EMOJI if k in n), "🍽️")


KEYS = ["name", "portion", "grams", "kcal", "p", "c", "f"]
BASE_FOODS = []
for line in RAW_FOODS.splitlines():
    parts = line.split("|")
    BASE_FOODS.append(dict(zip(KEYS, parts[:2] + [float(x) for x in parts[2:]])))

# ───────────────────────── State ─────────────────────────
S.setdefault("log", [])       # list of entries (values stored per ONE portion)
S.setdefault("custom", [])    # user-defined foods
S.setdefault("tip", None)
S.setdefault("blocked", None)
S.setdefault("profile", None)
S.setdefault("step", 0)
S.setdefault("done", False)
S.setdefault("sel", None)
S.setdefault("more", False)
S.setdefault("pf", dict(age=30, sex="Male", preg=False, unit="cm", height=170.0, ft=5, inch=7.0,
                        weight=70.0, act=list(ACTIVITY)[1], goal=list(GOALS)[0]))


def all_foods():
    return BASE_FOODS + S.custom


def label(f):
    star = "⭐ " if f in S.custom else ""
    return f"{star}{f['name']} - {f['portion']} ({f['kcal']:.0f} kcal)"


def esc(x):
    return html.escape(str(x))


# ───────────────────────── Calculations ─────────────────────────
def calc_target(p):
    """Mifflin-St Jeor BMR -> x activity factor -> goal adjustment -> safety floor."""
    s = 5 if p["sex"] == "Male" else -161
    bmr = 10 * p["weight"] + 6.25 * p["height"] - 5 * p["age"] + s
    tdee = bmr * p["af"]
    raw = tdee + p["adj"]
    floor = MIN_KCAL[p["sex"]]
    target = round(max(raw, floor) / 10) * 10
    return dict(s=s, bmr=bmr, tdee=tdee, raw=raw, floor=floor, target=target)


def totals(entries):
    return {k: sum(e[k] * e["qty"] for e in entries) for k in ("kcal", "p", "c", "f")}


def day_entries(d):
    return [e for e in S.log if e["date"] == d.isoformat()]


# ───────────────────────── Groq (key only from secrets, never shown) ─────────────────────────
def coach_tip(summary):
    try:
        from groq import Groq
        client = Groq(api_key=st.secrets["GROQ_API_KEY"])
        r = client.chat.completions.create(
            model=MODEL, temperature=0.7, max_tokens=200,
            messages=[
                {"role": "system", "content": (
                    "You are a warm, encouraging nutrition buddy for Pakistani adults. "
                    "Never shame, never use guilt words (bad, cheat, junk, failed). Give no medical "
                    "claims. In under 70 words, give one gentle observation and one practical idea "
                    "using household Pakistani foods (roti, daal, sabzi, dahi, fruit, etc.).")},
                {"role": "user", "content": summary}])
        return r.choices[0].message.content.strip() or FALLBACK_TIP
    except Exception:
        return FALLBACK_TIP


# ───────────────────────── Sidebar ─────────────────────────
with st.sidebar:
    st.markdown("### ☕ Chai & Calories")
    dark = st.toggle("🌙 Dark mode", value=False)
    day = st.date_input("Day to view / log", value=dt.date.today(), key="day")
    st.markdown("---")
    st.caption("Your data lives in this browser session. Download a backup to keep it.")
    st.download_button("⬇️ Download backup", json.dumps({"log": S.log, "custom": S.custom}),
                       file_name="chai_calories_backup.json", mime="application/json")
    up = st.file_uploader("Restore backup", type="json", label_visibility="collapsed")
    if up is not None and S.get("restored") != up.file_id:
        try:
            data = json.load(up)
            S.log, S.custom = list(data.get("log", [])), list(data.get("custom", []))
            S.restored = up.file_id
            st.success("Backup restored")
        except Exception:
            st.warning("That file could not be read.")

# ───────────────────────── Theme + CSS ─────────────────────────
THEMES = {
    False: dict(bg="#FBF5EC", card="#FFFFFF", ink="#3B2A20", muted="#7A6455",
                acc="#B5651D", acc2="#2F7D6B", track="#EADCCB", line="#E6D5C0"),
    True: dict(bg="#17110D", card="#241A14", ink="#F3E7DA", muted="#B9A594",
               acc="#E0A060", acc2="#5CC4A8", track="#3A2B20", line="#3A2B20"),
}
t = THEMES[dark]
root = ":root{" + "".join(f"--{k}:{v};" for k, v in t.items()) + "}"
CSS = """
.stApp{background:radial-gradient(circle at 15% 0%,color-mix(in srgb,var(--acc) 14%,var(--bg)),var(--bg) 55%);}
.stApp,.stApp p,.stApp label,.stApp span,.stApp li,.stApp h1,.stApp h2,.stApp h3,.stApp h4,
[data-testid="stMarkdownContainer"]{color:var(--ink);}
section[data-testid="stSidebar"]{background:var(--card);}
header[data-testid="stHeader"]{background:transparent;}
input,textarea,div[data-baseweb="select"]>div,div[data-baseweb="input"],div[data-baseweb="base-input"]{
  background:var(--card)!important;color:var(--ink)!important;border-color:var(--line)!important;}
div[data-baseweb="popover"] *{background:var(--card);color:var(--ink);}
[data-testid="stExpander"],[data-testid="stForm"]{background:var(--card);border:1px solid var(--line)!important;border-radius:16px;}
button[kind],button[data-testid^="stBaseButton"]{border-radius:12px!important;border:1px solid var(--line)!important;
  background:var(--card)!important;color:var(--ink)!important;}
button[data-testid="stBaseButton-primary"]{background:var(--acc)!important;color:#fff!important;border:none!important;}
button[role="tab"] p{font-weight:600;}
.hero{padding:26px 28px;border-radius:24px;color:#fff!important;margin-bottom:14px;
  background:linear-gradient(120deg,#6B3A1E,#B5651D 55%,#E0A060);box-shadow:0 10px 30px rgba(107,58,30,.25);}
.hero h1,.hero p{color:#fff!important;margin:0;}
.card{background:var(--card);border:1px solid var(--line);border-radius:20px;padding:18px 20px;margin-bottom:12px;}
.muted{color:var(--muted)!important;font-size:.9rem;}
.calc{font-family:ui-monospace,Menlo,monospace;font-size:.92rem;line-height:1.7;}
.calc b{color:var(--acc);}
.ring{--p:0;width:190px;height:190px;border-radius:50%;margin:auto;display:grid;place-items:center;
  background:conic-gradient(var(--acc) calc(var(--p)*1%),var(--track) 0);position:relative;transition:.6s;}
.ring:before{content:"";position:absolute;inset:16px;border-radius:50%;background:var(--card);}
.ring div{position:relative;text-align:center;} .ring b{font-size:2rem;display:block;color:var(--ink);}
.ring small{color:var(--muted);}
.mrow{margin:10px 0;} .mrow .top{display:flex;justify-content:space-between;font-size:.9rem;}
.mbar{height:12px;border-radius:8px;background:var(--track);overflow:hidden;margin-top:4px;}
.mbar i{display:block;height:100%;border-radius:8px;background:linear-gradient(90deg,var(--acc),var(--acc2));}
.trend{position:relative;height:190px;display:flex;align-items:flex-end;gap:10px;margin:8px 0 30px;
  border-bottom:2px solid var(--line);}
.bcol{position:relative;flex:1;height:100%;display:flex;align-items:flex-end;justify-content:center;}
.bar{width:70%;border-radius:10px 10px 0 0;background:linear-gradient(180deg,var(--acc),var(--acc2));
  min-height:2px;text-align:center;font-size:.7rem;color:#fff;overflow:hidden;}
.bcol small{position:absolute;bottom:-22px;color:var(--muted);}
.tline{position:absolute;left:0;right:0;border-top:2px dashed var(--acc);z-index:2;}
.tline span{position:absolute;right:0;top:-18px;font-size:.72rem;color:var(--acc);}
.ftab{width:100%;border-collapse:collapse;font-size:.88rem;} .ftab th{color:var(--acc);text-align:left;}
.ftab td,.ftab th{padding:6px 8px;border-bottom:1px solid var(--line);}
.tip{border-left:5px solid var(--acc2);}
/* Coffee cup that fills as you scroll */
#coffee-cup{position:fixed;right:22px;bottom:26px;width:84px;z-index:999;text-align:center;pointer-events:none;
  font:600 .75rem system-ui;color:var(--ink);}
#coffee-cup .mug{position:relative;width:70px;height:84px;margin:auto;border:4px solid var(--ink);
  border-radius:6px 6px 30px 30px;overflow:hidden;background:color-mix(in srgb,var(--card) 80%,transparent);}
#coffee-cup .liquid{position:absolute;bottom:0;left:0;right:0;height:0;transition:height .15s linear;
  background:linear-gradient(180deg,#A0622D,#4A2A15);}
#coffee-cup .liquid:before{content:"";position:absolute;top:-6px;left:-20%;width:140%;height:12px;border-radius:50%;
  background:#C98A52;animation:wave 2s ease-in-out infinite alternate;}
#coffee-cup .handle{position:absolute;right:-4px;top:26px;width:20px;height:34px;border:4px solid var(--ink);
  border-left:none;border-radius:0 18px 18px 0;}
#coffee-cup .steam{height:22px;display:flex;justify-content:center;gap:9px;}
#coffee-cup .steam i{width:5px;height:22px;border-radius:5px;background:var(--muted);opacity:.0;animation:steam 2.4s infinite;}
#coffee-cup .steam i:nth-child(2){animation-delay:.6s}#coffee-cup .steam i:nth-child(3){animation-delay:1.2s}
#coffee-cup .box{position:relative;width:70px;margin:auto;}
@keyframes wave{to{transform:translateX(-12%)}}
@keyframes steam{0%{opacity:0;transform:translateY(8px) scaleY(.6)}50%{opacity:.5}100%{opacity:0;transform:translateY(-8px) scaleY(1.1)}}

html,body,.stApp{font-size:18px;}
.block-container{max-width:980px;padding-top:2rem;}
input,div[data-baseweb="select"]>div{min-height:58px!important;font-size:1.15rem!important;border-radius:14px!important;}
[data-testid="stWidgetLabel"] p{font-size:1.08rem!important;font-weight:600;}
button[data-testid^="stBaseButton"]{min-height:56px;font-size:1.05rem;padding:0 24px;}
div[role="radiogroup"]{gap:10px;}
div[role="radiogroup"] label{background:var(--card);border:2px solid var(--line);border-radius:16px;padding:14px 18px;
  flex:1 1 180px;cursor:pointer;transition:.15s;}
div[role="radiogroup"] label:hover{border-color:var(--acc);}
div[role="radiogroup"] label:has(input:checked){border-color:var(--acc);background:color-mix(in srgb,var(--acc) 16%,var(--card));}
div[role="radiogroup"] label p{font-size:1.1rem!important;}
.q{font-size:1.9rem;font-weight:700;margin:6px 0 14px;}
.sheet{display:flex;align-items:center;gap:18px;}
.sheet .big{font-size:3.4rem;line-height:1;}
.st-key-tiles button,.st-key-recent button{min-height:128px;border-radius:20px!important;white-space:normal;line-height:1.35;
  border:2px solid var(--line)!important;transition:.15s;}
.st-key-recent button{min-height:56px;border-radius:30px!important;}
.st-key-tiles button:hover,.st-key-recent button:hover{border-color:var(--acc)!important;transform:translateY(-3px);}
@media(max-width:700px){#coffee-cup{transform:scale(.7);transform-origin:bottom right;right:8px;bottom:8px;}}
"""
st.markdown(f"<style>{root}{CSS}</style>", unsafe_allow_html=True)

CUP_JS = """<script>
const p=window.parent,d=p.document;
if(!d.getElementById('coffee-cup')){
  const c=d.createElement('div');c.id='coffee-cup';
  c.innerHTML='<div class="steam"><i></i><i></i><i></i></div><div class="box"><div class="mug"><div class="liquid"></div></div><div class="handle"></div></div><div class="pct">0%</div>';
  d.body.appendChild(c);
}
p.__cupUpd=function(){
  const sc=d.querySelector('[data-testid="stMain"]')||d.querySelector('section.main')||d.documentElement;
  const max=sc.scrollHeight-sc.clientHeight, r=max>0?Math.min(1,sc.scrollTop/max):0;
  const L=d.querySelector('#coffee-cup .liquid'),P=d.querySelector('#coffee-cup .pct');
  if(L){L.style.height=(r*100)+'%';P.textContent=Math.round(r*100)+'% brewed';}
};
if(!p.__cupBound){p.__cupBound=true;d.addEventListener('scroll',()=>p.__cupUpd(),true);}
p.__cupUpd();
</script>"""
if hasattr(st, "iframe"):
    st.iframe(CUP_JS, height=1)
else:
    components.html(CUP_JS, height=0)

# ───────────────────────── Header ─────────────────────────
st.markdown('<div class="hero"><h1>☕ Chai &amp; Calories</h1>'
            '<p>Track your desi meals in household portions. Scroll down and watch your cup fill up.</p></div>',
            unsafe_allow_html=True)

tab_p, tab_l, tab_d, tab_f = st.tabs(["👤 Profile", "🍽️ Food Log", "📊 Dashboard", "📖 Foods"])

# ───────────────────────── Profile ─────────────────────────
def derive():
    pf = S.pf
    h = pf["height"] if pf["unit"] == "cm" else (pf["ft"] * 12 + pf["inch"]) * 2.54
    if pf["age"] < 18:
        S.blocked = BLOCK_AGE
    elif pf["preg"]:
        S.blocked = BLOCK_PREG
    else:
        S.blocked = None
        S.profile = dict(age=pf["age"], sex=pf["sex"], weight=pf["weight"], height=h, af=ACTIVITY[pf["act"]],
                         adj=GOALS[pf["goal"]], goal=pf["goal"], act=pf["act"])
        S.calc = calc_target(S.profile)


def nav(d):
    for k in ("age", "sex", "unit", "height", "ft", "inch", "weight", "act", "goal"):
        if f"w_{k}" in S:
            S.pf[k] = S[f"w_{k}"]
    S.pf["preg"] = bool(S.get("w_preg")) and S.pf["sex"] == "Female" if S.step == 0 else S.pf["preg"]
    S.step = max(0, min(4, S.step + d))
    derive()
    if S.step == 4 and not S.blocked:
        S.done = True


with tab_p:
    derive()
    pf, step, ok = S.pf, S.step, True
    st.progress(step / 4, text=f"Step {min(step + 1, 4)} of 4" if step < 4 else "All done 🎉")
    if step == 0:
        st.markdown('<div class="q">Let’s start with you 👋</div>', unsafe_allow_html=True)
        age = st.number_input("How old are you?", 1, 100, pf["age"], key="w_age")
        sex = st.radio("Sex (used in the equation)", ["Male", "Female"], horizontal=True, key="w_sex",
                       index=["Male", "Female"].index(pf["sex"]), format_func=lambda x: ("👨 " if x == "Male" else "👩 ") + x)
        preg = st.checkbox("I am pregnant or breastfeeding", value=pf["preg"], key="w_preg") if sex == "Female" else False
        if age < 18 or preg:
            st.info(BLOCK_AGE if age < 18 else BLOCK_PREG)
            ok = False
    elif step == 1:
        st.markdown('<div class="q">Your height and weight 📏</div>', unsafe_allow_html=True)
        unit = st.radio("Height unit", ["cm", "ft / in"], horizontal=True, key="w_unit", index=["cm", "ft / in"].index(pf["unit"]))
        if unit == "cm":
            st.number_input("Height (cm)", 120.0, 230.0, pf["height"], 0.5, key="w_height")
        else:
            a1, a2 = st.columns(2)
            a1.number_input("Feet", 3, 7, pf["ft"], key="w_ft")
            a2.number_input("Inches", 0.0, 11.5, pf["inch"], 0.5, key="w_inch")
        st.number_input("Weight (kg)", 30.0, 250.0, pf["weight"], 0.5, key="w_weight")
    elif step == 2:
        st.markdown('<div class="q">How active is your usual week? 🚶</div>', unsafe_allow_html=True)
        st.radio("Activity level", list(ACTIVITY), index=list(ACTIVITY).index(pf["act"]), key="w_act",
                 format_func=lambda x: f"{ACT_EMOJI[x]}  {x}", label_visibility="collapsed")
    elif step == 3:
        st.markdown('<div class="q">What would you like to do? 🎯</div>', unsafe_allow_html=True)
        st.radio("Goal", list(GOALS), index=list(GOALS).index(pf["goal"]), key="w_goal",
                 format_func=lambda x: f"{GOAL_EMOJI[x]}  {x}", label_visibility="collapsed")
    else:
        if S.blocked:
            st.info(S.blocked)
        else:
            r, p = S.calc, S.profile
            sgn = "+" if r["s"] > 0 else "−"
            st.markdown(f"""<div class="card calc"><b>How your daily target is calculated</b><br>
<b>1. BMR</b> (Mifflin-St Jeor) = 10 × {p['weight']:.1f} kg + 6.25 × {p['height']:.1f} cm − 5 × {p['age']} {sgn} {abs(r['s'])}
 = <b>{r['bmr']:.0f} kcal</b><br>
<b>2. Maintenance</b> = BMR × activity factor {p['af']} = <b>{r['tdee']:.0f} kcal</b><br>
<b>3. Goal</b>: {esc(p['goal'])} → {p['adj']:+d} kcal = {r['raw']:.0f} kcal<br>
<b>4. Safety floor</b>: never below {r['floor']} kcal for {p['sex'].lower()}s
 {'(your target was raised to this floor)' if r['raw'] < r['floor'] else '(you are above it ✓)'}<br>
<b>Daily target ≈ {r['target']:.0f} kcal</b> · Macro split: 20% protein, 50% carbs, 30% fat</div>
<p class="muted">An estimate for healthy adults, not medical advice. Head to the <b>Food Log</b> tab to start. 🍽️</p>""",
                        unsafe_allow_html=True)
    n1, n2, _ = st.columns([1, 1.4, 2])
    if step > 0:
        n1.button("← Back", on_click=nav, args=(-1,), key="back")
    if step < 4:
        n2.button("See my target ✨" if step == 3 else "Next →", type="primary", on_click=nav, args=(1,),
                  disabled=not ok, key="next")


def need_profile():
    if S.blocked:
        st.info(S.blocked)
        return True
    if not S.done:
        st.info("Please finish the 4 quick profile questions first 👤")
        return True
    return False


# ───────────────────────── Food log ─────────────────────────
def pick_food(lbl):
    S.sel = lbl


def clear_sel():
    S.sel = None


def toggle_more():
    S.more = not S.more


def add_entry():
    f = {label(x): x for x in all_foods()}[S.sel]
    S.log.append(dict(id=uuid.uuid4().hex[:8], date=S.day.isoformat(), meal=S.meal_pick, name=f["name"],
                      portion=f["portion"], qty=S.portion_pick, kcal=f["kcal"], p=f["p"], c=f["c"], f=f["f"]))
    S.last_meal, S.sel = S.meal_pick, None
    st.toast("Added ✓")


def save_entry(eid):
    for e in S.log:
        if e["id"] == eid:
            e["qty"], e["meal"] = S[f"q{eid}"], S[f"m{eid}"]


def delete_entry(eid):
    S.log = [e for e in S.log if e["id"] != eid]


with tab_l:
    if not need_profile():
        st.markdown(f"#### Logging for **{day:%A, %d %b %Y}**")
        foods = all_foods()
        if S.sel:  # step 2: portions + meal
            f = {label(x): x for x in foods}[S.sel]
            st.markdown(f'<div class="card sheet"><div class="big">{emo(f["name"])}</div><div><b style="font-size:1.4rem">'
                        f'{esc(f["name"])}</b><br><span class="muted">1 portion = {esc(f["portion"])} · {f["grams"]:.0f} g · '
                        f'{f["kcal"]:.0f} kcal · P {f["p"]:g} · C {f["c"]:g} · F {f["f"]:g}</span></div></div>',
                        unsafe_allow_html=True)
            st.radio("How many portions?", [0.5, 1, 1.5, 2, 3], index=1, horizontal=True, key="portion_pick",
                     format_func=lambda x: f"{x:g}")
            st.radio("Which meal?", MEALS, index=MEALS.index(S.get("last_meal", "Breakfast")), horizontal=True,
                     key="meal_pick", format_func=lambda m: f"{MEAL_ICON[m]} {m}")
            c1, c2, _ = st.columns([1.6, 1, 2])
            c1.button("➕ Add to my log", type="primary", on_click=add_entry)
            c2.button("Cancel", on_click=clear_sel)
        else:  # step 1: tap a food tile
            q = st.text_input("🔍 Search food", placeholder="roti, biryani, daal...", key="q")
            by_name = {x["name"]: x for x in foods}
            recent = list(dict.fromkeys(e["name"] for e in reversed(S.log) if e["name"] in by_name))[:5]
            if recent and not q:
                st.caption("Recent")
                with st.container(key="recent"):
                    for col, nm in zip(st.columns(len(recent)), recent):
                        col.button(f"{emo(nm)} {nm}", key=f"r{nm}", on_click=pick_food, args=(label(by_name[nm]),))
            hits = [x for x in foods if q.lower().strip() in x["name"].lower()]
            shown = hits if (S.more or q) else hits[:16]
            st.caption("Tap a food to add it" if hits else "No match yet. You can add your own in the Foods tab.")
            with st.container(key="tiles"):
                for i in range(0, len(shown), 4):
                    for col, x in zip(st.columns(4), shown[i:i + 4]):
                        col.button(f"{emo(x['name'])}  \n**{x['name']}**  \n{x['portion']}", key=f"t{x['name']}",
                                   on_click=pick_food, args=(label(x),), use_container_width=True)
            if not q and len(hits) > 16:
                st.button("Show fewer ▴" if S.more else "Show all foods ▾", on_click=toggle_more)

        st.markdown("---")
        entries = day_entries(day)
        for m in MEALS:
            items = [e for e in entries if e["meal"] == m]
            st.markdown(f"**{MEAL_ICON[m]} {m}** · {totals(items)['kcal']:.0f} kcal")
            if not items:
                st.caption("Nothing here yet.")
            for e in items:
                with st.expander(f"{emo(e['name'])} {e['name']} × {e['qty']:g} ({e['portion']}) — {e['kcal'] * e['qty']:.0f} kcal"):
                    x, y, z, w = st.columns([1.2, 1.4, 1, 1])
                    x.number_input("Portions", 0.25, 20.0, float(e["qty"]), 0.25, key=f"q{e['id']}")
                    y.selectbox("Meal", MEALS, index=MEALS.index(e["meal"]), key=f"m{e['id']}")
                    z.button("💾 Save", key=f"s{e['id']}", on_click=save_entry, args=(e["id"],))
                    w.button("🗑️ Delete", key=f"d{e['id']}", on_click=delete_entry, args=(e["id"],))

# ───────────────────────── Dashboard ─────────────────────────
with tab_d:
    if not need_profile():
        target = S.calc["target"]
        tot = totals(day_entries(day))
        left = target - tot["kcal"]
        pct = min(100, tot["kcal"] / target * 100)
        c1, c2 = st.columns([1, 1.4])
        with c1:
            msg = f"{abs(left):.0f}" if left >= 0 else f"+{abs(left):.0f}"
            sub = "kcal left" if left >= 0 else "kcal above target"
            st.markdown(f'<div class="card"><div class="ring" style="--p:{pct:.0f}"><div><b>{msg}</b>'
                        f'<small>{sub}</small></div></div><p class="muted" style="text-align:center;margin-top:12px">'
                        f'{tot["kcal"]:.0f} eaten of {target:.0f} kcal</p></div>', unsafe_allow_html=True)
            if left < 0:
                st.caption("A little extra is perfectly normal. Tomorrow is a fresh start 💛")
        with c2:
            rows = ""
            for k, name in (("p", "Protein"), ("c", "Carbs"), ("f", "Fat")):
                goal_g = target * SPLIT[k] / KCAL_PER_G[k]
                w = min(100, tot[k] / goal_g * 100)
                rows += (f'<div class="mrow"><div class="top"><span>{name}</span><span>{tot[k]:.0f} / {goal_g:.0f} g'
                         f'</span></div><div class="mbar"><i style="width:{w:.0f}%"></i></div></div>')
            st.markdown(f'<div class="card"><b>Macros today</b>{rows}</div>', unsafe_allow_html=True)

        days = [(day - dt.timedelta(days=i)) for i in range(6, -1, -1)]
        vals = [(d, totals(day_entries(d))["kcal"]) for d in days]
        top = max([target] + [v for _, v in vals]) * 1.1
        bars = "".join(f'<div class="bcol"><div class="bar" style="height:{v / top * 100:.0f}%">{round(v) if v else ""}'
                       f'</div><small>{d:%a}</small></div>' for d, v in vals)
        st.markdown(f'<div class="card"><b>Last 7 days</b><div class="trend"><div class="tline" '
                    f'style="bottom:{target / top * 100:.0f}%"><span>target {target:.0f}</span></div>{bars}</div></div>',
                    unsafe_allow_html=True)

        if st.button("✨ Get my friendly daily tip"):
            summ = (f"Target {target:.0f} kcal. Eaten {tot['kcal']:.0f} kcal; protein {tot['p']:.0f} g, "
                    f"carbs {tot['c']:.0f} g, fat {tot['f']:.0f} g. Foods: "
                    + ", ".join(e["name"] for e in day_entries(day)) + ". Goal: " + S.profile["goal"])
            with st.spinner("Brewing a tip..."):
                S.tip = coach_tip(summ)
        if S.tip:
            st.markdown(f'<div class="card tip">{esc(S.tip)}</div>', unsafe_allow_html=True)

# ───────────────────────── Food database + custom foods ─────────────────────────
with tab_f:
    with st.expander("➕ Add your own food"):
        with st.form("custom_food_form", clear_on_submit=True):
            n = st.text_input("Food name")
            pt = st.text_input("Household portion (e.g. 1 katori, 1 piece)")
            g1, g2, g3, g4, g5 = st.columns(5)
            gr = g1.number_input("Grams", 1.0, 2000.0, 100.0)
            kc = g2.number_input("Calories", 0.0, 3000.0, 100.0)
            pr = g3.number_input("Protein g", 0.0, 200.0, 0.0)
            cb = g4.number_input("Carbs g", 0.0, 400.0, 0.0)
            ft_ = g5.number_input("Fat g", 0.0, 200.0, 0.0)
            if st.form_submit_button("Save food", type="primary"):
                if n.strip() and kc > 0:
                    S.custom.append(dict(name=n.strip(), portion=pt.strip() or "1 portion", grams=gr,
                                         kcal=kc, p=pr, c=cb, f=ft_))
                    st.success("Saved. Find it in the food list with a ⭐")
                else:
                    st.warning("Please add a name and calories.")
    body = "".join(f"<tr><td>{'⭐ ' if f in S.custom else ''}{esc(f['name'])}</td><td>{esc(f['portion'])}</td>"
                   f"<td>{f['grams']:.0f}</td><td>{f['kcal']:.0f}</td><td>{f['p']:g}</td><td>{f['c']:g}</td>"
                   f"<td>{f['f']:g}</td></tr>" for f in all_foods())
    st.markdown(f'<div class="card"><table class="ftab"><tr><th>Food</th><th>Portion</th><th>g</th><th>kcal</th>'
                f'<th>Protein</th><th>Carbs</th><th>Fat</th></tr>{body}</table></div>'
                '<p class="muted">Values are typical home-cooked estimates per one portion; your recipe may differ.</p>',
                unsafe_allow_html=True)

st.markdown("<div style='height:45vh'></div>", unsafe_allow_html=True)  # room to scroll and fill the cup
