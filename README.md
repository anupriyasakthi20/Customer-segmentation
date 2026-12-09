# Customer Segmentation and Churn-Risk Model

## Project Overview

This project segments customers based on account behavior and assigns a transparent, rule-based churn-risk score. An interactive dashboard helps users understand customer groups, review risk factors, validate data quality, and identify possible retention actions.

## Objectives

- Identify meaningful customer segments using account features.
- Calculate a reproducible churn-risk score from 0 to 100.
- Explain the rules contributing to each customer's score.
- Validate duplicate records, missing values, zero tenure, and score boundaries.
- Recommend appropriate customer retention actions.

## Tools and Technologies

- Python
- Pandas
- Streamlit
- Plotly Express

## Dataset

Customer churn sample dataset provided for the EdVyro Data Analytics Task 3.

Source: https://edvyro.in/datasets/customer_churn_sample.csv

## Customer Segmentation

Customers are grouped by tenure:

- New: 0–6 months
- Early: 7–12 months
- Established: 13–24 months
- Loyal: 25 or more months
- Unknown tenure: tenure is missing

## Rule-Based Churn-Risk Score

| Risk factor | Points |
|---|---:|
| Tenure of 6 months or less | +30 |
| Tenure of 7–12 months | +20 |
| Month-to-month contract | +25 |
| Monthly charge above dataset median | +15 |
| Electronic check payment | +15 |
| No technical support | +10 |
| No online security | +5 |

Only rules supported by available dataset columns are applied.

### Risk Categories

- Low risk: 0–29
- Medium risk: 30–59
- High risk: 60–100

The score is a transparent prioritization indicator, not a calibrated probability of churn.

## Validation

The application checks duplicate customer IDs, missing values, zero tenure, missing risk scores, and whether all scores remain within the 0–100 range.

## Dashboard Features

- Customer segment distribution
- Risk-level distribution
- Average risk score by segment
- Comparison with recorded churn outcomes, when available
- Customer-level risk explanations
- Downloadable segmentation results
- Retention recommendations

## How to Run

Install the required packages:

```bash
py -m pip install -r requirements.txt
```

Start the dashboard:

```bash
py -m streamlit run app.py
```

Open the local address displayed in the terminal, usually http://localhost:8501.

## Limitations

The score uses manually defined rules and does not represent a trained machine-learning model. A high score does not guarantee that a customer will churn. The usefulness of the results depends on the quality and availability of the dataset features.

## Conclusion

This project demonstrates customer segmentation, interpretable churn-risk scoring, data validation, and retention recommendations through an interactive analytics dashboard.
