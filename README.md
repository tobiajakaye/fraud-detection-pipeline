# Catch Me If You Can: Fraud Detection Pipeline

Detects fraud in PaySim (6M+ simulated bank transactions, <1% fraud).

## Approach
- SQL feature engineering: balance errors, destination-account history
- Logistic regression (L2, class-weighted) vs. gradient boosting
- Time-based train/validation/test split; 5-fold cross-validation
- Decision threshold chosen by cost (missed fraud $ vs. review cost)

## Results (test set)
Model	Threshold	Precision	Recall	F1
Logistic regression	0.5	0.25	0.96	0.40
Logistic regression	best-F1	0.96	0.79	0.86
Gradient boosting	0.5	0.994	0.9998	0.997
Gradient boosting	cost-tuned	0.85	1.00	0.92


## Run it
pip install duckdb pandas scikit-learn matplotlib
python run_sql_duckdb.py <paysim.csv>
python train.py features.csv

Data: Kaggle "Synthetic Financial Datasets For Fraud Detection"
