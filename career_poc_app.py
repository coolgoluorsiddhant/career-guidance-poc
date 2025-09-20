
"""
career_poc_app.py
A simple Streamlit POC for a career guidance app.
Run locally with:
    python -m streamlit run /path/to/career_poc_app.py

This POC:
 - Collects basic profile and preference inputs from the user
 - Scores a small static career database against the user's preferences
 - Shows the top matched careers with explanations and suggested next steps
 - Lets the user download their profile + results as JSON
"""

import streamlit as st
import pandas as pd
import json
from math import isfinite

st.set_page_config(page_title="Career Guidance POC", layout="wide")

# --- Simple static career database (small sample for POC) ---
CAREERS = [
    {
        "id": "software_engineer",
        "title": "Software Engineer",
        "attributes": {"tech": 1.0, "people": 0.3, "creativity": 0.6, "maths": 0.7, "hands_on": 0.2, "stability": 0.7},
        "market_score": 0.9,
        "salary_range": "₹5 - 20 LPA (varies widely)",
        "description": "Designs, builds and maintains software applications. Strong logic and coding skills help.",
        "skills": ["programming", "data structures", "algorithms", "team collaboration"],
        "education": "BSc/BTech in CS or related; many self-taught routes exist"
    },
    {
        "id": "data_scientist",
        "title": "Data Scientist",
        "attributes": {"tech": 0.9, "people": 0.4, "creativity": 0.6, "maths": 0.9, "hands_on": 0.2, "stability": 0.7},
        "market_score": 0.85,
        "salary_range": "₹6 - 25 LPA",
        "description": "Analyzes data to extract insights; strong statistics and programming needed.",
        "skills": ["statistics", "python", "ml", "visualization"],
        "education": "BSc/MSc in Statistics/CS/Maths, or bootcamps"
    },
    {
        "id": "ux_designer",
        "title": "UX / Product Designer",
        "attributes": {"tech": 0.5, "people": 0.7, "creativity": 0.9, "maths": 0.3, "hands_on": 0.3, "stability": 0.6},
        "market_score": 0.7,
        "salary_range": "₹4 - 18 LPA",
        "description": "Focuses on user experience, visual design and product interactions.",
        "skills": ["design thinking", "prototyping", "user research", "visual design"],
        "education": "Design degree or portfolios + courses"
    },
    {
        "id": "nurse",
        "title": "Nurse",
        "attributes": {"tech": 0.3, "people": 1.0, "creativity": 0.2, "maths": 0.4, "hands_on": 0.9, "stability": 0.9},
        "market_score": 0.8,
        "salary_range": "₹2 - 8 LPA",
        "description": "Patient care in clinical settings; requires empathy and hands-on medical tasks.",
        "skills": ["patient care", "medical knowledge", "communication", "organisation"],
        "education": "Diploma/degree in nursing and licensing"
    },
    {
        "id": "teacher",
        "title": "Teacher / Educator",
        "attributes": {"tech": 0.3, "people": 0.9, "creativity": 0.6, "maths": 0.4, "hands_on": 0.3, "stability": 0.8},
        "market_score": 0.7,
        "salary_range": "₹2 - 10 LPA",
        "description": "Teaching and mentoring students in schools or higher education.",
        "skills": ["communication", "subject knowledge", "patience", "lesson planning"],
        "education": "BEd/BA/BSc and teaching certifications depending on level"
    },
    {
        "id": "graphic_designer",
        "title": "Graphic Designer",
        "attributes": {"tech": 0.4, "people": 0.5, "creativity": 1.0, "maths": 0.2, "hands_on": 0.2, "stability": 0.5},
        "market_score": 0.6,
        "salary_range": "₹3 - 12 LPA",
        "description": "Creates visual content, branding, and marketing assets.",
        "skills": ["illustration", "typography", "adobe suite", "creativity"],
        "education": "Design diplomas, BDes, or portfolio-based hiring"
    },
    {
        "id": "civil_engineer",
        "title": "Civil Engineer",
        "attributes": {"tech": 0.8, "people": 0.4, "creativity": 0.5, "maths": 0.8, "hands_on": 0.8, "stability": 0.8},
        "market_score": 0.6,
        "salary_range": "₹4 - 15 LPA",
        "description": "Designs and oversees construction of infrastructure projects.",
        "skills": ["engineering principles", "project mgmt", "technical drawing"],
        "education": "BTech in Civil Engineering"
    },
    {
        "id": "hr_specialist",
        "title": "HR / People Operations",
        "attributes": {"tech": 0.2, "people": 1.0, "creativity": 0.4, "maths": 0.3, "hands_on": 0.2, "stability": 0.8},
        "market_score": 0.6,
        "salary_range": "₹3 - 15 LPA",
        "description": "Handles hiring, onboarding, and employee relations.",
        "skills": ["communication", "conflict resolution", "recruiting"],
        "education": "BA/BCom and HR certifications"
    },
    {
        "id": "accountant",
        "title": "Accountant / Finance",
        "attributes": {"tech": 0.4, "people": 0.3, "creativity": 0.3, "maths": 0.9, "hands_on": 0.2, "stability": 0.9},
        "market_score": 0.7,
        "salary_range": "₹3 - 20 LPA",
        "description": "Manages financial records, reporting, and compliance.",
        "skills": ["accounting", "excel", "attention to detail", "tax rules"],
        "education": "BCom/CA/ICWA or professional accountancy qualifications"
    },
    {
        "id": "digital_marketer",
        "title": "Digital Marketer",
        "attributes": {"tech": 0.6, "people": 0.6, "creativity": 0.8, "maths": 0.4, "hands_on": 0.2, "stability": 0.6},
        "market_score": 0.75,
        "salary_range": "₹3 - 18 LPA",
        "description": "Promotes products/services online using data-driven campaigns.",
        "skills": ["analytics", "SEO", "content creation", "ads"],
        "education": "Marketing degrees or practical experience"
    },
]

# --- Helper functions ---
def normalize_attr(d):
    """Ensure attributes are floats and in 0..1"""
    return {k: float(v) for k, v in d.items()}

for c in CAREERS:
    c["attributes"] = normalize_attr(c["attributes"])

def compute_score(user_vec, career, weights=None):
    """
    Simple scoring:
      score = sum(weights[i] * user_vec[i] * career.attributes[i]) + 0.3 * career.market_score
    """
    if weights is None:
        weights = {"tech": 2.0, "people": 1.8, "creativity": 1.5, "maths": 1.2, "hands_on": 1.0, "stability": 1.6}
    s = 0.0
    for k, w in weights.items():
        uv = user_vec.get(k, 0.0)
        cv = career["attributes"].get(k, 0.0)
        s += w * uv * cv
    # add market bias (normalized)
    s += 0.3 * career.get("market_score", 0.5)
    return s

def build_user_vector(inputs):
    """
    Map user inputs into the same attribute space as careers.
    Inputs is a dict from UI widgets.
    """
    # default zeros
    v = {"tech": 0.0, "people": 0.0, "creativity": 0.0, "maths": 0.0, "hands_on": 0.0, "stability": 0.0}
    # direct mappings
    if inputs.get("likes_tech"):
        v["tech"] = 1.0
    if inputs.get("likes_coding"):
        v["tech"] = max(v["tech"], 0.9)
    if inputs.get("likes_people"):
        v["people"] = 1.0
    if inputs.get("creative"):
        v["creativity"] = 1.0
    if inputs.get("good_at_maths"):
        v["maths"] = 1.0
    if inputs.get("likes_building"):
        v["hands_on"] = 1.0
    # stability preference as 0..1 (mapped from a slider 1..10)
    stability_pref = inputs.get("stability_pref", 5)
    v["stability"] = float(stability_pref - 1) / 9.0
    return v

def explain_match(user_vec, career):
    reasons = []
    for k in ["tech", "people", "creativity", "maths", "hands_on", "stability"]:
        uv = user_vec.get(k, 0)
        cv = career["attributes"].get(k, 0)
        if uv >= 0.6 and cv >= 0.6:
            reasons.append(f"High match on {k} (you and the role both score high).")
        elif uv >= 0.6 and cv >= 0.4:
            reasons.append(f"Good match on {k}.")
    if career.get("market_score", 0) >= 0.7:
        reasons.append("Role is currently in-demand (market indicator).")
    return reasons if reasons else ["This role has some potential alignment with your profile."]

# --- Streamlit UI ---
st.title("Career Guidance — POC")
st.markdown("A small proof-of-concept app that suggests career options based on a short questionnaire.")

with st.sidebar:
    st.header("Student profile")
    name = st.text_input("Name (optional)")
    age = st.number_input("Age", min_value=12, max_value=80, value=18)
    education = st.selectbox("Current education level", ["High school", "Diploma", "Bachelor's", "Master's", "Other"])
    # Interests and skills
    st.subheader("Interests & strengths")
    likes_tech = st.checkbox("I enjoy technology / gadgets / computers")
    likes_coding = st.checkbox("I like coding / scripting / logic puzzles")
    likes_people = st.checkbox("I enjoy working with people / helping others")
    creative = st.checkbox("I enjoy creative/artistic tasks")
    good_at_maths = st.checkbox("I am good at maths / statistics")
    likes_building = st.checkbox("I enjoy working with physical objects / tools")
    stability_pref = st.slider("How important is job stability to you?", min_value=1, max_value=10, value=6)
    willingness_relocate = st.radio("Willing to relocate for work?", ["Yes", "No", "Maybe"])

    st.markdown("---")
    st.markdown("**Quick profile summary**")
    st.write(f"Name: {name or '(not provided)'}")
    st.write(f"Age: {age}, Education: {education}")
    if st.button("Reset choices"):
        # Soft reset: clear the page by reloading (simple POC)
        st.experimental_rerun()

# Collect inputs into a dict
inputs = {
    "likes_tech": likes_tech,
    "likes_coding": likes_coding,
    "likes_people": likes_people,
    "creative": creative,
    "good_at_maths": good_at_maths,
    "likes_building": likes_building,
    "stability_pref": stability_pref,
    "willingness_relocate": willingness_relocate,
}

user_vec = build_user_vector(inputs)

# Score careers
scored = []
for c in CAREERS:
    s = compute_score(user_vec, c)
    scored.append({"career": c, "score": s})

scored_sorted = sorted(scored, key=lambda x: x["score"], reverse=True)

# Show results
st.header("Suggested career matches")
col1, col2 = st.columns([1, 1])
with col1:
    st.subheader("Top matches")
    top_n = st.number_input("Number of results to show", min_value=1, max_value=10, value=5)
    for idx, item in enumerate(scored_sorted[:top_n]):
        c = item["career"]
        s = item["score"]
        st.metric(label=f"{idx+1}. {c['title']}", value=f"Score: {s:.2f}")
        # short explanation
        reasons = explain_match(user_vec, c)
        st.write(" • " + " • ".join(reasons))
        with st.expander("More details"):
            st.write(c["description"])
            st.write("Key skills: " + ", ".join(c["skills"]))
            st.write("Typical education path: " + c["education"])
            st.write("Salary / market note: " + c["salary_range"])
with col2:
    st.subheader("Profile — how your prefs map to attributes")
    df = pd.DataFrame([user_vec])
    st.table(df.T.rename(columns={0: "value"}))
    st.subheader("How matching is computed (POC)")
    st.markdown("""
    - We map your preferences to a small set of attributes (tech, people, creativity, maths, hands-on, stability).  
    - Each career has attribute scores and a market score.  
    - We compute a weighted dot-product between your preferences and career attributes, and add a market bias.  
    - This is a simple explainable approach for a POC; later we can replace this with ML or rule-based engines.
    """)

# Let user download profile + results
output = {
    "profile": {
        "name": name,
        "age": age,
        "education": education,
        "inputs": inputs
    },
    "results": [
        {
            "title": item["career"]["title"],
            "score": item["score"],
            "description": item["career"]["description"]
        } for item in scored_sorted[:top_n]
    ]
}
st.download_button("Download profile & results (JSON)", data=json.dumps(output, indent=2), file_name="career_profile_results.json")

st.markdown("---")
st.subheader("Next steps (for you)")
st.markdown("""
1. Try different combinations of choices to see how the recommendations change.  
2. Click **Download** to save your profile and share it with a mentor.  
3. To expand the POC: we can add more careers, collect training data, and build a recommender model or rules engine for higher quality suggestions.  
""")
