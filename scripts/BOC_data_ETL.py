"""
Run all ETL functions for BOC data.

This script orchestrates the ETL pipelines for various BOC datasets.
"""
import os 
import sys
import pandas as pd
from pyvalet import ValetInterpreter
import requests 

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from src.BOC_data_functions import *

def safe_run(ETL_function, name: str, **kwargs):
    try: 
        ETL_function(**kwargs)
        print(f"{name} ran successfully.")
    except Exception as e:
        print(f"{name} failed: {e}.")

ETL_config = {
    "Policy rate": {
        "func": run_policy_rate_etl,
        "args": {
              "filepath": "data/processed/policy_rate_df.csv",
              "q_filepath": "data/processed/quarterly_policy_rate_df.csv"}
    },
    "Mortgage rates": {
        "func": run_mortgage_rates_etl,
        "args": {
              "filepath": "data/processed/mortgage_rates_df.csv"}
    },
    "Mortgage origination": {
        "func": run_mortgage_origination_etl,
        "args": {
              "filepath": "data/processed/mortgage_origination_df.csv"}
    },
    "Loan to income ratio": {
        "func": run_loan_to_income_ratio_etl,
        "args": {
              "filepath": "data/processed/loan_to_income_df.csv"}
    },
    "Debt service ratio": {
        "func": run_debt_service_ratio_etl,
        "args": {
              "median_filepath": "data/processed/debt_service_median_df.csv",
              "GT25_filepath": "data/processed/debt_service_GT25_df.csv"}
    }
}

def main():
    """Run all ETL pipelines."""

    for dataset, config in ETL_config.items():
        safe_run(config['func'], dataset, **config['args'])

if __name__ == '__main__':
    main()