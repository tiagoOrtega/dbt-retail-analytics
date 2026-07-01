Key commands

# Run all models
.\.venv\Scripts\dbt run --profiles-dir .dbt

# Run only one layer
.\.venv\Scripts\dbt run --select bronze --profiles-dir .dbt
.\.venv\Scripts\dbt run --select silver --profiles-dir .dbt
.\.venv\Scripts\dbt run --select gold --profiles-dir .dbt

# Run tests
.\.venv\Scripts\dbt test --profiles-dir .dbt

# Regenerate source data (drops and recreates tables)
.\.venv\Scripts\python scripts\create_sample_data.py