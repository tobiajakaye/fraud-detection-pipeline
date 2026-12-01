"""No-install SQL step (replaces sql/01-03 if you skip Postgres).
Usage: python run_sql_duckdb.py PS_20174392719_1491204439457_log.csv
Writes features.csv and prints the sanity checks + segment analysis."""
import sys, duckdb
con = duckdb.connect()
con.execute(f"""CREATE TABLE transactions AS SELECT step, type, amount,
    nameOrig AS name_orig, oldbalanceOrg AS old_bal_orig, newbalanceOrig AS new_bal_orig,
    nameDest AS name_dest, oldbalanceDest AS old_bal_dest, newbalanceDest AS new_bal_dest,
    isFraud AS is_fraud, isFlaggedFraud AS is_flagged FROM read_csv_auto('{sys.argv[1]}')""")
print(con.sql("SELECT COUNT(*) n_rows, SUM(is_fraud) n_fraud, ROUND(100.0*SUM(is_fraud)/COUNT(*),4) fraud_pct FROM transactions"))
print(con.sql("SELECT type, COUNT(*) n, SUM(is_fraud) fraud FROM transactions GROUP BY type ORDER BY n DESC"))
# LEFT JOIN segment analysis (interview Q5/Q6)
con.execute("""CREATE TABLE accounts AS SELECT DISTINCT name_dest AS account_id,
    CASE WHEN name_dest LIKE 'M%' THEN 'merchant' ELSE 'customer' END AS segment FROM transactions""")
print(con.sql("""SELECT a.segment, COUNT(DISTINCT a.account_id) accounts, COUNT(t.step) txn_count,
    COALESCE(SUM(t.is_fraud),0) fraud_count
    FROM accounts a LEFT JOIN transactions t ON t.name_dest = a.account_id GROUP BY a.segment"""))
con.execute("""COPY (SELECT step, type, amount,
    (old_bal_orig - amount - new_bal_orig) AS balance_err_orig,
    (old_bal_dest + amount - new_bal_dest) AS balance_err_dest,
    CASE WHEN new_bal_orig = 0 THEN 1 ELSE 0 END AS orig_emptied,
    CASE WHEN old_bal_dest = 0 AND new_bal_dest = 0 THEN 1 ELSE 0 END AS dest_zero_bal,
    (step % 24) AS hour_of_day,
    COALESCE(COUNT(*) OVER w, 0) AS dest_prior_txns,
    COALESCE(SUM(amount) OVER w, 0) AS dest_prior_amount, is_fraud
    FROM transactions WHERE type IN ('TRANSFER','CASH_OUT')
    WINDOW w AS (PARTITION BY name_dest ORDER BY step ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING))
    TO 'features.csv' (HEADER, DELIMITER ',')""")
print("wrote features.csv")
