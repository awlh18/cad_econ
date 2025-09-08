"""
Run all ETL functions for CMHC data.

This script orchestrates the ETL pipeline for various CMHC datasets.
"""
import os 
import sys
import pandas as pd

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from src.CMHC_data_functions import *

def safe_run(ETL_function, name: str, **kwargs):
    try: 
        ETL_function(**kwargs)
        print(f"{name} ran successfully.")
    except Exception as e:
        print(f"{name} failed: {e}.")

ETL_config = {
    "housing_starts": {
        "func": run_housing_start_etl,
        "args": {
            "ts_filepath": "data/processed/starts_ts_van_df.csv",
            "group_filepath": "data/processed/starts_grouped_neighbourhood_van_df.csv",
        },
    },
    "housing_completions": {
        "func": run_housing_completion_etl,
        "args": {
            "ts_filepath": "data/processed/completion_ts_van_df.csv",
            "group_filepath": "data/processed/completion_grouped_neighbourhood_van_df.csv",
        },
    },
    "unabsorbed": {
        "func": run_unabsorbed_etl,
        "args": {
            "ts_filepath": "data/processed/unabsorbed_ts_van_df.csv",
            "group_filepath": "data/processed/unabsorbed_grouped_neighbourhood_van_df.csv",
        },
    },
    "under_construction": {
        "func": run_uc_etl,
        "args": {
            "ts_filepath": "data/processed/uc_ts_van_df.csv",
            "group_filepath": "data/processed/uc_grouped_neighbourhood_van_df.csv",
        },
    },
    "combined construction data": {
        "func": build_combined_construction,
        "args": {"starts_filepath": "data/processed/starts_grouped_neighbourhood_van_df.csv", 
                 "completion_filepath": "data/processed/completion_grouped_neighbourhood_van_df.csv",
                 "unabsorbed_filepath": "data/processed/unabsorbed_grouped_neighbourhood_van_df.csv",
                 "uc_filepath": "data/processed/uc_grouped_neighbourhood_van_df.csv",
                 "combined_filepath": "data/processed/combined_neighbourhood_construction_van_df.csv"},  
    },

    "vacancy data": {
        "func": vacancy_etl,
        "args": {"filepath": "data/processed/vacancy_van_df.csv"},  
    },
    "average rent data": {
        "func": avg_rent_etl,
        "args": {"filepath": "data/processed/avg_rent_van_df.csv"},  
    },
    "combined markets metric data": {
        "func": build_combined_market_metrics,
        "args": {"vacancy_filepath": "data/processed/vacancy_van_df.csv", 
                 "avg_rent_filepath": "data/processed/avg_rent_van_df.csv",
                 "combined_filepath": "data/processed/combined_market_metrics_van_df.csv"},  
    }
}

def main():
    """Run all ETL pipelines."""

    for dataset, config in ETL_config.items():
        safe_run(config['func'], dataset, **config["args"])

if __name__ == '__main__':
    main()