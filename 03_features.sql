-- Fraud only occurs in TRANSFER and CASH_OUT in PaySim, so model those two types.
-- Window functions use ONLY prior rows (ROWS ... 1 PRECEDING) so no future info leaks in.
DROP TABLE IF EXISTS features;
CREATE TABLE features AS
SELECT
    step,
    type,
    amount,
    (old_bal_orig - amount - new_bal_orig)               AS balance_err_orig,
    (old_bal_dest + amount - new_bal_dest)               AS balance_err_dest,
    CASE WHEN new_bal_orig = 0 THEN 1 ELSE 0 END         AS orig_emptied,
    CASE WHEN old_bal_dest = 0 AND new_bal_dest = 0 THEN 1 ELSE 0 END AS dest_zero_bal,
    (step % 24)                                          AS hour_of_day,
    COALESCE(COUNT(*)    OVER w, 0)                      AS dest_prior_txns,
    COALESCE(SUM(amount) OVER w, 0)                      AS dest_prior_amount,
    is_fraud
FROM transactions
WHERE type IN ('TRANSFER', 'CASH_OUT')
WINDOW w AS (PARTITION BY name_dest ORDER BY step
             ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING);
-- NOTE: is_flagged (the system's own rule) is deliberately excluded - it's a leaky proxy label.

SELECT COUNT(*) AS rows, SUM(is_fraud) AS fraud FROM features;

-- Export for Python (run inside psql):
\copy features TO 'features.csv' CSV HEADER
