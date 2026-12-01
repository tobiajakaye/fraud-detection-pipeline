-- Run in psql:  psql -d fraud -f sql/01_load.sql
-- PaySim CSV (Kaggle: "Synthetic Financial Datasets For Fraud Detection") -> staging table
DROP TABLE IF EXISTS transactions CASCADE;
CREATE TABLE transactions (
    step            INT,
    type            TEXT,
    amount          NUMERIC,
    name_orig       TEXT,
    old_bal_orig    NUMERIC,
    new_bal_orig    NUMERIC,
    name_dest       TEXT,
    old_bal_dest    NUMERIC,
    new_bal_dest    NUMERIC,
    is_fraud        SMALLINT,
    is_flagged      SMALLINT
);

-- Change the path to wherever you saved the CSV
\copy transactions FROM 'PS_20174392719_1491204439457_log.csv' CSV HEADER

CREATE INDEX idx_tx_dest_step ON transactions (name_dest, step);
CREATE INDEX idx_tx_type ON transactions (type);
ANALYZE transactions;

-- Sanity checks (screenshot these for yourself; know the numbers)
SELECT COUNT(*) AS n_rows, SUM(is_fraud) AS n_fraud,
       ROUND(100.0 * SUM(is_fraud) / COUNT(*), 4) AS fraud_pct
FROM transactions;

SELECT type, COUNT(*) AS n, SUM(is_fraud) AS fraud
FROM transactions GROUP BY type ORDER BY n DESC;
