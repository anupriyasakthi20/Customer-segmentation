
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(
    page_title="Customer Segmentation & Churn Risk",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Customer Segmentation & Churn-Risk Dashboard")
st.caption(
    "Behavior-based customer groups, transparent risk scoring, "
    "validation checks, and retention recommendations"
)

# ---------------- DATA LOADING ----------------
@st.cache_data
def load_data():
    data = pd.read_csv("customer_churn_sample.csv")
    data.columns = [
        str(col).strip().replace(" ", "").replace("_", "").lower()
        for col in data.columns
    ]
    return data

uploaded_file = st.sidebar.file_uploader(
    "Or upload the customer churn CSV",
    type=["csv"]
)

try:
    if uploaded_file is not None:
        df = pd.read_csv(uploaded_file)
        df.columns = [
            str(col).strip().replace(" ", "").replace("_", "").lower()
            for col in df.columns
        ]
    else:
        df = load_data()

except Exception as e:
    st.error("Could not load the dataset.")
    st.write("Download the CSV from the task page and place it beside app.py.")
    st.code(str(e))
    st.stop()

if df.empty:
    st.error("The dataset has no records.")
    st.stop()

# ---------------- FEATURE DETECTION ----------------
def find_col(*names):
    for name in names:
        key = name.replace(" ", "").replace("_", "").lower()
        if key in df.columns:
            return key
    return None


tenure_col = find_col("tenure", "tenuremonths", "tenureinmonths")
charge_col = find_col("monthlycharges", "monthlycharge", "monthlyfee")
contract_col = find_col("contract", "contracttype", "contractlength")
payment_col = find_col("paymentmethod", "payment_method", "payment")
support_col = find_col("techsupport", "technicalsupport", "support")
security_col = find_col("onlinesecurity", "security")
churn_col = find_col("churn", "customerstatus", "exited", "churnflag")
id_col = find_col("customerid", "customer_id", "userid", "id")

# Convert numeric columns safely
for col in [tenure_col, charge_col]:
    if col:
        df[col] = pd.to_numeric(df[col], errors="coerce")

# Convert numeric churn flags to Yes/No when applicable
if churn_col:
    df[churn_col] = df[churn_col].astype("string").str.strip()

    df[churn_col] = df[churn_col].replace({
        "1": "Yes",
        "0": "No",
        "1.0": "Yes",
        "0.0": "No",
        "True": "Yes",
        "False": "No",
        "true": "Yes",
        "false": "No"
    })

# Remove duplicate customer IDs when an ID is available
original_rows = len(df)
duplicate_count = 0

if id_col:
    duplicate_count = int(df.duplicated(subset=[id_col]).sum())
    df = df.drop_duplicates(subset=[id_col], keep="first").copy()


# ---------------- SEGMENTATION ----------------
if tenure_col:
    df["Customer Segment"] = pd.cut(
        df[tenure_col],
        bins=[-float("inf"), 6, 12, 24, float("inf")],
        labels=[
            "New (0-6 months)",
            "Early (7-12 months)",
            "Established (13-24 months)",
            "Loyal (25+ months)"
        ]
    ).astype("object").fillna("Unknown tenure")
else:
    df["Customer Segment"] = "General Customer"

# ---------------- TRANSPARENT RISK SCORE ----------------
df["Risk Score"] = 0
df["Risk Reasons"] = ""

def add_risk(condition, points, reason):
    """Add points only where a risk condition is known to be true."""
    global df

    condition = condition.fillna(False)
    df.loc[condition, "Risk Score"] += points

    existing = df.loc[condition, "Risk Reasons"]
    df.loc[condition, "Risk Reasons"] = existing.apply(
        lambda old: f"{old}; {reason}".strip("; ")
    )


# Rule 1: Short tenure
if tenure_col:
    add_risk(
        df[tenure_col].le(6),
        30,
        "Very short tenure (6 months or less)"
    )
    add_risk(
        df[tenure_col].gt(6) & df[tenure_col].le(12),
        20,
        "Short tenure (7-12 months)"
    )

# Rule 2: Month-to-month contract
if contract_col:
    add_risk(
        df[contract_col].astype("string").str.contains(
            "month.to.month|monthly", case=False, na=False, regex=True
        ),
        25,
        "Month-to-month contract"
    )

# Rule 3: Higher-than-median monthly charge
if charge_col and df[charge_col].notna().any():
    median_charge = df[charge_col].median()
    add_risk(
        df[charge_col].gt(median_charge),
        15,
        "Monthly charge above dataset median"
    )

# Rule 4: Electronic check payment
if payment_col:
    add_risk(
        df[payment_col].astype("string").str.contains(
            "electronic check", case=False, na=False
        ),
        15,
        "Uses electronic check"
    )

# Rule 5: No technical support
if support_col:
    add_risk(
        df[support_col].astype("string").str.strip().str.lower().eq("no"),
        10,
        "No technical support"
    )

# Rule 6: No online security
if security_col:
    add_risk(
        df[security_col].astype("string").str.strip().str.lower().eq("no"),
        5,
        "No online security"
    )

# Keep scores within 0-100
df["Risk Score"] = df["Risk Score"].clip(0, 100).astype(int)

df["Risk Level"] = pd.cut(
    df["Risk Score"],
    bins=[-1, 29, 59, 100],
    labels=["Low", "Medium", "High"]
).astype(str)

df.loc[df["Risk Reasons"].eq(""), "Risk Reasons"] = (
    "No listed risk rules triggered"
)

# ---------------- SIDEBAR FILTERS ----------------
st.sidebar.header("Customer Filters")

if "Risk Level" in df:
    risk_options = ["Low", "Medium", "High"]
    selected_risks = st.sidebar.multiselect(
        "Risk Level",
        risk_options,
        default=risk_options
    )
else:
    selected_risks = ["Low", "Medium", "High"]

segment_options = sorted(
    df["Customer Segment"].dropna().astype(str).unique().tolist()
)
selected_segments = st.sidebar.multiselect(
    "Customer Segment",
    segment_options,
    default=segment_options
)

filtered = df[
    df["Risk Level"].isin(selected_risks)
    & df["Customer Segment"].astype(str).isin(selected_segments)
].copy()

if filtered.empty:
    st.warning("No customers match these filters. Select more segments or risk levels.")
    st.stop()

# ---------------- KPI CARDS ----------------
total = len(filtered)
high_risk_count = int(filtered["Risk Level"].eq("High").sum())
medium_risk_count = int(filtered["Risk Level"].eq("Medium").sum())
average_score = filtered["Risk Score"].mean()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Customers Analyzed", f"{total:,}")
c2.metric("High-Risk Customers", f"{high_risk_count:,}")
c3.metric("Medium-Risk Customers", f"{medium_risk_count:,}")
c4.metric("Average Risk Score", f"{average_score:.1f}/100")

st.caption(
    "Scores are rule-based prioritization indicators, not calibrated "
    "probabilities of churn."
)

# ---------------- CHARTS ----------------
st.subheader("1. Customer Segments")
segment_counts = (
    filtered["Customer Segment"]
    .astype(str)
    .value_counts()
    .rename_axis("Customer Segment")
    .reset_index(name="Customers")
)

fig1 = px.bar(
    segment_counts,
    x="Customer Segment",
    y="Customers",
    color="Customer Segment",
    title="Number of Customers by Tenure Segment",
    labels={"Customers": "Number of Customers"}
)
st.plotly_chart(fig1, use_container_width=True)

st.subheader("2. Churn-Risk Levels")
risk_counts = (
    filtered["Risk Level"]
    .value_counts()
    .reindex(["Low", "Medium", "High"], fill_value=0)
    .rename_axis("Risk Level")
    .reset_index(name="Customers")
)

fig2 = px.bar(
    risk_counts,
    x="Risk Level",
    y="Customers",
    color="Risk Level",
    category_orders={"Risk Level": ["Low", "Medium", "High"]},
    title="Customer Count by Rule-Based Risk Level",
    labels={"Customers": "Number of Customers"}
)
st.plotly_chart(fig2, use_container_width=True)

st.subheader("3. Average Risk Score by Segment")
score_by_segment = (
    filtered.groupby("Customer Segment", observed=False)["Risk Score"]
    .mean()
    .reset_index()
)

fig3 = px.bar(
    score_by_segment,
    x="Customer Segment",
    y="Risk Score",
    title="Average Risk Score Across Customer Segments",
    labels={"Risk Score": "Average Score (0-100)"}
)
st.plotly_chart(fig3, use_container_width=True)

# Compare score against recorded outcomes, if available
if churn_col:
    st.subheader("4. Risk Level vs Recorded Churn")

    outcome = df[churn_col].astype("string").str.lower()
    valid = outcome.isin(["yes", "no"])

    if valid.any():
        compare_df = df.loc[valid].copy()
        compare_df["Recorded Outcome"] = (
            compare_df[churn_col].astype("string").str.lower()
            .map({"yes": "Churned", "no": "Retained"})
        )

        compare = (
            compare_df.groupby(
                ["Risk Level", "Recorded Outcome"], observed=False
            )
            .size()
            .reset_index(name="Customers")
        )

        fig4 = px.bar(
            compare,
            x="Risk Level",
            y="Customers",
            color="Recorded Outcome",
            barmode="group",
            title="Historical Outcomes Across Risk Levels",
            labels={"Customers": "Number of Customers"}
        )
        st.plotly_chart(fig4, use_container_width=True)
    else:
        st.info(
            "A churn column was found, but its values could not be "
            "recognized as Yes/No or 1/0 for comparison."
        )

# ---------------- VALIDATION ----------------
st.subheader("5. Data Quality and Edge-Case Checks")

missing_cells = int(df.isna().sum().sum())
missing_tenure = (
    int(df[tenure_col].isna().sum()) if tenure_col else None
)
zero_tenure = (
    int(df[tenure_col].eq(0).sum()) if tenure_col else None
)

validation = {
    "Rows before duplicate removal": original_rows,
    "Duplicate customer IDs removed": duplicate_count,
    "Rows after duplicate removal": len(df),
    "Missing cells remaining": missing_cells,
    "Risk scores within 0-100": bool(df["Risk Score"].between(0, 100).all()),
    "Risk score has no missing values": bool(df["Risk Score"].notna().all())
}

if tenure_col:
    validation["Missing tenure values"] = missing_tenure
    validation["Customers with zero tenure"] = zero_tenure

validation_df = pd.DataFrame(
    list(validation.items()),
    columns=["Validation Check", "Result"]
)
st.dataframe(validation_df, use_container_width=True, hide_index=True)

st.caption(
    "Missing values are not automatically treated as evidence of risk. "
    "Zero tenure is retained and receives the short-tenure rule."
)

# ---------------- RECOMMENDATIONS ----------------
st.subheader("6. Retention Recommendations")

st.markdown("""
- **High risk:** Prioritize a personal check-in, review service issues,
  and consider a suitable retention offer.
- **Medium risk:** Check contract fit, billing concerns, and support needs.
- **Low risk:** Maintain service quality and consider loyalty benefits.
- **New customers:** Offer onboarding guidance and early support.
- **Established and loyal customers:** Recognize loyalty and monitor
  changes in engagement or account behavior.
""")

st.info(
    "Risk rules: tenure <= 6 months +30; tenure 7-12 months +20; "
    "month-to-month contract +25; monthly charges above the dataset "
    "median +15; electronic check +15; no technical support +10; "
    "no online security +5. Low = 0-29, Medium = 30-59, High = 60-100. "
    "Only rules supported by available columns are applied."
)

# ---------------- CUSTOMER TABLE / EXPORT ----------------
st.subheader("7. Customer-Level Results")

display_cols = []
for col in [
    id_col, tenure_col, contract_col, charge_col, payment_col,
    "Customer Segment", "Risk Score", "Risk Level", "Risk Reasons",
    churn_col
]:
    if col and col in df.columns and col not in display_cols:
        display_cols.append(col)

st.dataframe(
    filtered[display_cols],
    use_container_width=True,
    hide_index=True
)

csv = filtered[display_cols].to_csv(index=False).encode("utf-8")
st.download_button(
    "Download Segmentation and Risk Results",
    data=csv,
    file_name="customer_segmentation_risk_results.csv",
    mime="text/csv"
)
