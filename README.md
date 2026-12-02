# Catch Me If You Can: Fraud Detection Pipeline

Detects fraud in PaySim (6M+ simulated bank transactions, <1% fraud).

## Approach
- SQL feature engineering: balance errors, destination-account history
- Logistic regression (L2, class-weighted) vs. gradient boosting
- Time-based train/validation/test split; 5-fold cross-validation
- Decision threshold chosen by cost (missed fraud $ vs. review cost)

## Results (test set)
| Model | F1 | Precision | Recall | PR-AUC |
|---|---|---|---|---|
| Logistic regression | [ ] | [ ] | [ ] | [ ] |
| Gradient boosting | [ ] | [ ] | [ ] | [ ] |

## Run it
pip install duckdb pandas scikit-learn matplotlib
python run_sql_duckdb.py <paysim.csv>
python train.py features.csv

Data: Kaggle "Synthetic Financial Datasets For Fraud Detection"
