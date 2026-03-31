import streamlit as st
from datetime import date

# =========================
# Rule engine
# =========================

def is_june_2026_or_later(exercise_date_str):
    try:
        y, m, d = map(int, exercise_date_str.split("-"))
        return date(y, m, d) >= date(2026, 6, 1)
    except Exception:
        return False


def is_senior(age):
    return age >= 55


def flat_eligibility_by_age_and_household(user):
    age = user["applicant_age"]
    family_type = user["family_nucleus_type"]
    wants_2room = user["wants_2room_flexi"]
    wants_3room = user["wants_3room"]
    wants_4room = user["wants_4room_or_bigger"]

    if family_type in [
        "married_couple_no_children",
        "married_couple_with_children",
        "divorced_or_widowed_with_children",
        "parent_and_child",
    ]:
        return True, "Eligible household profile for a family application path."

    if family_type == "fiance_fiancee":
        return True, "Eligible household profile under the Fiance/Fiancee Scheme, subject to HDB requirements."

    if family_type == "single":
        if age < 35:
            return False, "Single applicants generally must be at least 35 to buy a new flat from HDB."
        if wants_3room or wants_4room:
            return False, "Single applicants generally cannot buy 3-room or larger new flats from HDB on their own."
        if wants_2room:
            return True, "Single applicant aged 35 and above may apply for a new 2-room Flexi flat, subject to HDB conditions."
        return False, "Please select a flat type."

    if family_type == "senior_single":
        if age < 55:
            return False, "Senior household pathways apply from age 55 and above."
        return True, "Senior applicant aged 55 and above may apply under senior pathways, subject to HDB conditions."

    if family_type == "senior_couple":
        if age < 55:
            return False, "Senior household pathways apply from age 55 and above."
        return True, "Senior couple aged 55 and above may apply under senior pathways, subject to HDB conditions."

    return False, "Household profile is not currently mapped to a supported new-flat eligibility path in this prototype."


def eligible_ft_pmc(user):
    return user["is_first_timer"] and user["family_nucleus_type"] in [
        "married_couple_no_children",
        "married_couple_with_children",
        "divorced_or_widowed_with_children",
        "parent_and_child",
    ]


def eligible_fpps(user):
    return user["is_first_timer"] and user["family_nucleus_type"] in [
        "married_couple_no_children",
        "married_couple_with_children",
    ]


def eligible_fcs_proximity(user):
    return (
        user["parent_child_relation_for_fcs"]
        and (
            user["live_with_parent_or_child"]
            or (
                user["live_near_parent_or_child"] and user["distance_km"] <= 4
            )
        )
    )


def eligible_fcs_joint_balloting(user):
    return (
        user["application_mode"] == "BTO"
        and user["parent_child_relation_for_fcs"]
        and user["joint_balloting_with_parent_or_child"]
        and user["project_offers_joint_balloting_eligible_flats"]
    )


def eligible_tcps(user):
    if user["family_nucleus_type"] not in [
        "married_couple_with_children",
        "divorced_or_widowed_with_children",
    ]:
        return False

    if is_june_2026_or_later(user["exercise_date"]):
        return user["num_children"] >= 3 or user["expecting_third_child"]

    return user["num_children"] >= 3


def eligible_assist(user):
    return (
        (not user["is_first_timer"])
        and user["is_divorced_or_widowed"]
        and user["family_nucleus_type"] == "divorced_or_widowed_with_children"
        and user["has_child_18_or_below"]
    )


def eligible_sps(user):
    return (
        is_senior(user["applicant_age"])
        and user["wants_2room_flexi"]
        and (user["near_existing_home"] or user["near_family"])
    )


def eligible_tps(user):
    return user["is_rental_tenant"] and (
        user["wants_2room_flexi"] or user["wants_3room"]
    )


SCHEME_EXPLANATIONS = {
    "FPPS": "Family and Parenthood Priority Scheme",
    "FCS_PROXIMITY": "Family Care Scheme (Proximity)",
    "FCS_JOINT": "Family Care Scheme (Joint Balloting)",
    "TCPS": "Third Child Priority Scheme",
    "ASSIST": "Assistance Scheme for Second-Timers (Divorced/ Widowed Parents)",
    "SPS": "Senior Priority Scheme",
    "TPS": "Tenants' Priority Scheme",
    "FT_PMC": "First-Timer (Parents & Married Couples) category",
}

# =========================
# Streamlit UI
# =========================

st.set_page_config(page_title="HDB Priority Scheme Checker", page_icon="🏠", layout="wide")

st.title("🏠 HDB Priority Scheme Checker")
st.caption("Indicative checker for new-flat eligibility pathways and HDB priority schemes")

st.subheader("Applicant Profile")

application_mode = st.selectbox("Application Mode", ["BTO", "SBF", "Open Booking"])
exercise_date = st.text_input("Exercise Date (YYYY-MM-DD)", "2026-06-01")

col1, col2 = st.columns(2)

with col1:
    timer_status = st.radio("Application status", ["First-timer", "Second-timer"], horizontal=True)
    family_type = st.selectbox(
        "Household profile",
        [
            "fiance_fiancee",
            "married_couple_no_children",
            "married_couple_with_children",
            "divorced_or_widowed_with_children",
            "parent_and_child",
            "single",
            "senior_single",
            "senior_couple",
            "other",
        ],
    )
    age = st.number_input("Applicant Age", min_value=18, value=30)

with col2:
    has_children = st.radio("Do you currently have children?", ["No", "Yes"], horizontal=True)
    children = st.number_input(
        "Number of Children",
        min_value=0,
        value=0,
        disabled=has_children == "No",
    )
    if has_children == "No":
        children = 0

    has_child_under_18 = st.checkbox(
        "Has child aged 18 or below",
        disabled=has_children == "No",
    )
    if has_children == "No":
        has_child_under_18 = False

    expecting_third = st.checkbox(
        "Expecting third child",
        disabled=(has_children == "No") or children >= 3 or family_type not in ["married_couple_with_children", "divorced_or_widowed_with_children"],
    )
    is_divorced = st.checkbox(
        "Divorced / Widowed",
        disabled=family_type != "divorced_or_widowed_with_children",
    )
    is_rental = st.checkbox("Rental tenant household")

if family_type in ["married_couple_no_children", "fiance_fiancee", "single", "senior_single", "senior_couple", "other"] and has_children == "Yes":
    st.warning("You indicated that you have children, but the selected household profile does not currently reflect that. Consider choosing a household profile that includes children.")

if family_type in ["married_couple_with_children", "divorced_or_widowed_with_children"] and has_children == "No":
    st.warning("You selected a household profile with children, but indicated that you do not currently have children.")

st.subheader("Flat Type")
flat_col1, flat_col2, flat_col3 = st.columns(3)
with flat_col1:
    wants_2room = st.checkbox("Applying for 2-room Flexi")
with flat_col2:
    wants_3room = st.checkbox("Applying for 3-room")
with flat_col3:
    wants_4room = st.checkbox("Applying for 4-room or bigger")

st.subheader("Family Care / Proximity")
prox_col1, prox_col2 = st.columns(2)
with prox_col1:
    fcs_relation = st.checkbox("Parent-child relationship relevant for FCS")
    live_with = st.checkbox("Living with parent/child", disabled=not fcs_relation)
    live_near = st.checkbox("Living near parent/child", disabled=not fcs_relation)
with prox_col2:
    distance = st.number_input("Distance (km)", min_value=0.0, value=10.0, disabled=not (fcs_relation and live_near))
    joint_ballot = st.checkbox("Joint balloting with parent/child", disabled=not fcs_relation or application_mode != "BTO")
    project_joint = st.checkbox("Project offers eligible joint-balloting flat types", disabled=not joint_ballot)

st.subheader("Senior Priority Scheme")
senior_flag = is_senior(age)
sps_col1, sps_col2 = st.columns(2)
with sps_col1:
    near_existing = st.checkbox("Near current home", disabled=not senior_flag or not wants_2room)
with sps_col2:
    near_family = st.checkbox("Near parent or married child", disabled=not senior_flag or not wants_2room)

if not senior_flag:
    st.caption("SPS inputs are disabled because applicant age is below 55.")

if st.button("Run Simulation"):
    user = {
        "application_mode": application_mode,
        "exercise_date": exercise_date,
        "is_first_timer": timer_status == "First-timer",
        "family_nucleus_type": family_type,
        "applicant_age": age,
        "num_children": children,
        "expecting_third_child": expecting_third,
        "has_child_18_or_below": has_child_under_18,
        "is_divorced_or_widowed": is_divorced,
        "is_rental_tenant": is_rental,
        "wants_2room_flexi": wants_2room,
        "wants_3room": wants_3room,
        "wants_4room_or_bigger": wants_4room,
        "parent_child_relation_for_fcs": fcs_relation,
        "live_with_parent_or_child": live_with,
        "live_near_parent_or_child": live_near,
        "distance_km": distance,
        "joint_balloting_with_parent_or_child": joint_ballot,
        "project_offers_joint_balloting_eligible_flats": project_joint,
        "near_existing_home": near_existing,
        "near_family": near_family,
    }

    base_ok, base_reason = flat_eligibility_by_age_and_household(user)

    st.subheader("Results")

    if base_ok:
        st.success(f"Baseline new-flat eligibility path looks plausible: {base_reason}")
    else:
        st.error(f"Baseline new-flat eligibility path not triggered: {base_reason}")

    results = []
    flags = []

    if base_ok and eligible_fpps(user):
        results.append(("FPPS", "Likely because this is a first-timer married-couple household."))
    if base_ok and eligible_fcs_proximity(user):
        results.append(("FCS_PROXIMITY", "Likely because the parent-child proximity condition appears to be met."))
    if base_ok and eligible_fcs_joint_balloting(user):
        results.append(("FCS_JOINT", "Likely because this is a BTO joint-balloting case between parent and child."))
    if base_ok and eligible_tcps(user):
        results.append(("TCPS", "Likely because the household has 3 or more children, or is expecting the third child where applicable."))
    if base_ok and eligible_assist(user):
        results.append(("ASSIST", "Likely because this is a second-timer divorced/widowed household with child(ren)."))
    if base_ok and eligible_sps(user):
        results.append(("SPS", "Likely because applicant is 55 or above, is applying for a 2-room Flexi flat, and indicated qualifying proximity."))
    if base_ok and eligible_tps(user):
        results.append(("TPS", "Likely because this is a rental household applying for a qualifying flat type."))
    if base_ok and eligible_ft_pmc(user):
        flags.append(("FT_PMC", "Profile may fall under the First-Timer (Parents & Married Couples) category."))

    if results:
        for code, reason in results:
            st.write(f"✅ **{SCHEME_EXPLANATIONS[code]}**")
            st.caption(reason)
    else:
        st.warning("No priority schemes were triggered based on the current inputs.")

    if flags:
        st.markdown("### Additional Flag")
        for code, reason in flags:
            st.write(f"🔹 **{SCHEME_EXPLANATIONS[code]}**")
            st.caption(reason)

    st.info(
        "This is an indicative simulator only. Final eligibility depends on HDB verification, household details, flat type, and the relevant sales exercise."
    )
