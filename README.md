# Catch Me If You Can: Fraud Detection Pipeline

Detects fraudulent transactions in PaySim, a Kaggle dataset of 6M+ simulated bank transactions where fraud is well under 1% of rows.

Data: Kaggle, "Synthetic Financial Datasets For Fraud Detection"

## Approach
- **SQL feature engineering (DuckDB):** balance-mismatch features, emptied-account flags, hour of day, and destination-account history built from prior rows only, so no future information leaks in. Modeled the TRANSFER and CASH_OUT types, the only types where fraud occurs (~2.8M rows).
- **Models:** L2-regularized logistic regression (class-weighted) vs. gradient boosting (class-weighted).
- **Evaluation:** time-based 60/20/20 train/validation/test split, 5-fold cross-validation on the training window, and F1 / precision-recall instead of accuracy.
- **Threshold:** chosen on the validation set by dollar cost. A missed fraud costs the transaction amount, and each false alert costs $100 of analyst time (an assumption, easy to change in `train.py`).

## Results (held-out test set: ~552K transactions, 4,258 fraud)

| Model | Threshold | Precision | Recall | F1 |
|---|---|---|---|---|
| Logistic regression | 0.5 (default) | 0.25 | 0.96 | 0.40 |
| Logistic regression | best-F1 | 0.96 | 0.79 | 0.86 |
| Gradient boosting | 0.5 (default) | 0.994 | 0.9998 | 0.997 |
| Gradient boosting | cost-tuned | 0.85 | 1.00 | 0.92 |

- Gradient boosting at the cost-tuned threshold caught all 4,258 frauds with 735 false alerts out of ~548K legitimate transactions.
- Logistic regression at its cost-tuned threshold missed 194 frauds, about $75.9M in simulated losses.
- Train PR-AUC (0.998) vs. test PR-AUC (~0.9999) shows no overfitting under the time-based split.

## Limitations
- PaySim is synthetic and its balance-error features make fraud unusually easy to detect. These scores show the pipeline works, not what to expect on real bank data.
- The cost threshold depends on my assumed $100 review cost.
- Production use would need drift monitoring, human review of borderline cases, and explainability (e.g., SHAP).

## Run it
```
pip install duckdb pandas scikit-learn matplotlib
python run_sql_duckdb.py <paysim.csv>
python train.py features.csv
```
Results in this README were produced with `run_sql_duckdb.py`. The `.sql` files are the equivalent PostgreSQL version.
