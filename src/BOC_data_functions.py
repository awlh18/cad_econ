"""ETL pipelines for Bank of Canada financial and mortgage data."""

import requests
import pandas as pd
from pyvalet import ValetInterpreter


# --- General utility functions ---
def fetch_boc_series(url: str) -> dict:
    """Fetch single series JSON data from the Bank of Canada API."""
    response = requests.get(url)
    return response.json()


def fetch_boc_group(group: str) -> pd.DataFrame:
    """Fetch group series data from the Bank of Canada API."""
    vi = ValetInterpreter()
    df = pd.DataFrame(vi.get_group_observations(group, response_format="csv")[1])
    return df


def save_csv(df: pd.DataFrame, filepath: str) -> None:
    """Save a processed DataFrame to CSV."""
    df.to_csv(filepath, index=False)


def clean_date(
    df: pd.DataFrame, col: str = "date", freq: str = None) -> pd.DataFrame:
    """Convert a date column into datetime or PeriodIndex."""
    new_df = df.copy()
    if freq:
        new_df[col] = pd.PeriodIndex(new_df[col], freq=freq)
        new_df[col] = new_df[col].dt.to_timestamp()
    else:
        new_df[col] = pd.to_datetime(new_df[col], errors="coerce")
    return new_df


def clean_numeric(df: pd.DataFrame, exclude: list[str] = None) -> pd.DataFrame:
    """Convert all non-excluded columns to numeric, coercing errors to NaN."""
    if exclude is None:
        exclude = ["date"]

    new_df = df.copy()
    cols = [c for c in new_df.columns if c not in exclude]
    new_df[cols] = new_df[cols].apply(pd.to_numeric, errors="coerce")
    return new_df


# --- Policy rate functions ---
def transform_policy_rate(json_data: dict) -> pd.DataFrame:
    """Transform raw policy rate JSON into a cleaned DataFrame."""
    df = pd.json_normalize(json_data["observations"])
    df = df.rename(columns={"d": "date", "V122514.v": "POLICY_RATE"})

    df = clean_date(df)
    df = clean_numeric(df)

    df["delta"] = df["POLICY_RATE"].diff().round(4)
    df.ffill(inplace=True)
    return df

def create_quarterly_policy_rate(policy_df: pd.DataFrame) -> pd.DataFrame:
    """Create quarterly aggregated policy rate data"""
    
    df = policy_df.copy()
    quarterly_df = df.set_index('date').resample('QE').mean()
    quarterly_df.reset_index(inplace=True)
    quarterly_df = clean_date(quarterly_df, freq='Q')

    return quarterly_df


def run_policy_rate_etl(
    filepath: str = "data/processed/policy_rate_df.csv",
    q_filepath: str = "data/processed/quarterly_policy_rate_df.csv"
) -> None:
    """Run the ETL pipeline for policy rate data."""
    url = "https://www.bankofcanada.ca/valet/observations/V122514/json"
    raw = fetch_boc_series(url)
    df = transform_policy_rate(raw)
    quarterly_df = create_quarterly_policy_rate(df)
    save_csv(df, filepath)
    save_csv(quarterly_df, q_filepath) 
    print(f"Policy rate data saved to {filepath}")
    print(f"Quarterly policy rate data saved to {q_filepath}")


# --- Mortgage rates functions ---
def transform_mortgage_rate(json_data: dict, fixed: bool = True) -> pd.DataFrame:
    """Transform raw mortgage rate JSON into a cleaned DataFrame."""
    df = pd.json_normalize(json_data["observations"])

    if fixed:
        df.rename(columns={"d": "date", "FVI_MTG_RATE_5Y_FIX.v": "5Y_FIX"}, inplace=True)
        df = clean_date(df)
        df["5Y_FIX"] = pd.to_numeric(df["5Y_FIX"], errors="coerce").round(3)
        df.ffill(inplace=True)
    else:
        df.rename(columns={"d": "date", "FVI_MTG_RATE_5Y_VAR.v": "5Y_VAR"}, inplace=True)
        df = clean_date(df)
        df["5Y_VAR"] = pd.to_numeric(df["5Y_VAR"], errors="coerce").round(3)
        df.ffill(inplace=True)

    return df


def run_mortgage_rates_etl(filepath: str = "data/processed/mortgage_rates_df.csv") -> None:
    """Run the ETL pipeline for mortgage rate data."""

    url_fixed = "https://www.bankofcanada.ca/valet/observations/FVI_MTG_RATE_5Y_FIX/json"
    url_var = "https://www.bankofcanada.ca/valet/observations/FVI_MTG_RATE_5Y_VAR/json"
    
    fixed_raw = fetch_boc_series(url_fixed)
    var_raw = fetch_boc_series(url_var)

    fixed_df = transform_mortgage_rate(fixed_raw, fixed=True)
    var_df = transform_mortgage_rate(var_raw, fixed=False)

    mortgage_rates_df = pd.merge(fixed_df, var_df, how="left", on="date")
    mortgage_rates_df["SPREAD_FIX_VAR"] = mortgage_rates_df["5Y_FIX"] - mortgage_rates_df["5Y_VAR"]
    mortgage_rates_df["SPREAD_FIX_VAR"] = mortgage_rates_df["SPREAD_FIX_VAR"].round(3)
    save_csv(mortgage_rates_df, filepath)
    print(f"Mortgage rate data saved to {filepath}")

# --- Mortgage origination functions ---
def transform_mortgage_origination(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Transform raw mortgage origination DataFrame into a cleaned DataFrame."""
    df = raw_df.copy()

    df.rename(
        columns={
        '\r\ndate"': 'date',
        'FVI_MTG_ALL_AMORT_LT25Y': 'NEW_MORT_SHARE_ALL_AMORT_LT25Y', 
        'FVI_MTG_ALL_AMORT_25Y': 'NEW_MORT_SHARE_ALL_AMORT_25Y',
        'FVI_MTG_ALL_AMORT_GT25Y': 'NEW_MORT_SHARE_ALL_AMORT_GT25Y', 
        'FVI_MTG_ALL_ORIG': 'NUM_NEW_MORT_ORIG_ALL', 
        'FVI_MTG_ALL_VAR': 'NEW_MORT_SHARE_ALL_VAR_IN',
        'FVI_MTG_ALL_FIX_LT3Y': 'NEW_MORT_SHARE_ALL_FIX_LT3Y', 
        'FVI_MTG_ALL_FIX_3_TO_LT5Y': 'NEW_MORT_SHARE_ALL_FIX_3_TO_LT5Y',
        'FVI_MTG_ALL_FIX_GTE5Y': 'NEW_MORT_SHARE_ALL_FIX_GTE5Y', 
        'FVI_MTG_INS_AMORT_LT25Y': 'NEW_MORT_SHARE_INS_AMORT_LT25Y',
        'FVI_MTG_INS_AMORT_25Y': 'NEW_MORT_SHARE_INS_AMORT_25Y', 
        'FVI_MTG_INS_AMORT_GT25Y': 'NEW_MORT_SHARE_INS_AMORT_GT25Y', 
        'FVI_MTG_INS_ORIG': 'NUM_NEW_MORT_ORIG_INS',
        'FVI_MTG_INS_VAR': 'NEW_MORT_SHARE_INS_VAR', 
        'FVI_MTG_INS_FIX_LT3Y': 'NEW_MORT_SHARE_INS_FIX_LT3Y', 
        'FVI_MTG_INS_FIX_3_TO_LT5Y': 'NEW_MORT_SHARE_FIX_3_TO_LT5Y',
        'FVI_MTG_INS_FIX_GTE5Y': 'NEW_MORT_SHARE_FIX_GTE5Y', 
        'FVI_MTG_UNINS_AMORT_LT25Y': 'NEW_MORT_SHARE_UNINS_AMORT_LT25Y',
        'FVI_MTG_UNINS_AMORT_25Y': 'NEW_MORT_SHARE_UNINS_AMORT_25Y', 
        'FVI_MTG_UNINS_AMORT_GT25Y': 'NEW_MORT_SHARE_UNINS_AMORT_GT25Y',
        'FVI_MTG_UNINS_ORIG': 'NUM_NEW_MORT_ORIG_UNINS', 
        'FVI_MTG_UNINS_VAR': 'NEW_MORT_SHARE_UNINS_VAR', 
        'FVI_MTG_UNINS_FIX_LT3Y': 'NEW_MORT_SHARE_UNINS_FIX_LT3Y',
        'FVI_MTG_UNINS_FIX_3_TO_LT5Y': 'NEW_MORT_SHARE_UNINS_FIX_3_TO_LT5Y', 
        'FVI_MTG_UNINS_FIX_GTE5Y': 'NEW_MORT_SHARE_UNINS_FIX_GTE5Y',
        'FVI_MTG_ALL_AMORT_LT25Y_MI_RESL2': 'NEW_MORT_SHARE_ALL_AMORT_LT25Y_RESL2', 
        'FVI_MTG_ALL_AMORT_25Y_MI_RESL2': 'NEW_MORT_SHARE_ALL_AMORT_25Y_RESL2',
        'FVI_MTG_ALL_AMORT_GT25Y_MI_RESL2': 'NEW_MORT_SHARE_ALL_AMORT_GT25Y_RESL2', 
        'FVI_MTG_ALL_ORIG_MI_RESL2': 'NUM_NEW_MORT_ORIG_ALL_RESL2',
        'FVI_MTG_ALL_VAR_MI_RESL2': 'NEW_MORT_SHARE_ALL_VAR_IN_RESL2', 
        'FVI_MTG_ALL_FIX_LT3Y_MI_RESL2': 'NEW_MORT_SHARE_ALL_FIX_LT3Y_RESL2',
        'FVI_MTG_ALL_FIX_3_TO_LT5Y_MI_RESL2': 'NEW_MORT_SHARE_ALL_FIX_3_TO_LT5Y_RESL2', 
        'FVI_MTG_ALL_FIX_GTE5Y_MI_RESL2': 'NEW_MORT_SHARE_ALL_FIX_GTE5Y_RESL2',
        'FVI_MTG_UNINS_AMORT_LT25Y_RESL2': 'NEW_MORT_SHARE_UNINS_AMORT_LT25Y_RESL2', 
        'FVI_MTG_UNINS_AMORT_25Y_RESL2': 'NEW_MORT_SHARE_UNINS_AMORT_25Y_RESL2',
        'FVI_MTG_UNINS_AMORT_GT25Y_RESL2': 'NEW_MORT_SHARE_UNINS_AMORT_GT25Y_RESL2', 
        'FVI_MTG_UNINS_ORIG_RESL2': 'NUM_NEW_MORT_ORIG_UNINS_RESL2',
        'FVI_MTG_UNINS_VAR_RESL2': 'NEW_MORT_SHARE_UNINS_VAR_RESL2', 
        'FVI_MTG_UNINS_FIX_LT3Y_RESL2': 'NEW_MORT_SHARE_UNINS_FIX_LT3Y_RESL2',
        'FVI_MTG_UNINS_FIX_3_TO_LT5Y_RESL2': 'NEW_MORT_SHARE_UNINS_FIX_3_TO_LT5Y_RESL2', 
        'FVI_MTG_UNINS_FIX_GTE5Y_RESL2': 'NEW_MORT_SHARE_UNINS_FIX_GTE5Y_RESL2'
    },
        inplace=True,
    )

    # keep only share of new mortgages by interest rate and terms
    cols = ['date', 'NEW_MORT_SHARE_ALL_VAR_IN', 'NEW_MORT_SHARE_ALL_FIX_LT3Y', 'NEW_MORT_SHARE_ALL_FIX_3_TO_LT5Y', 'NEW_MORT_SHARE_ALL_FIX_GTE5Y', 
            'NEW_MORT_SHARE_ALL_VAR_IN_RESL2', 'NEW_MORT_SHARE_ALL_FIX_LT3Y_RESL2', 'NEW_MORT_SHARE_ALL_FIX_3_TO_LT5Y_RESL2', 'NEW_MORT_SHARE_ALL_FIX_GTE5Y_RESL2']

    df = clean_date(df, freq='Q')
    df = clean_numeric(df)

    pivoted_df = pd.wide_to_long(df[cols], ['NEW_MORT_SHARE_ALL'], i='date', j='category', sep='_', suffix='.+')
    pivoted_df.reset_index(inplace=True)

    return pivoted_df


def run_mortgage_origination_etl(filepath: str = "data/processed/mortgage_origination_df.csv") -> None:
    """Run the ETL pipeline for mortgage origination data."""
    group_name = "FVI_CHARACTERISTICS_MORTGAGE_ORIGINATION_ALL"
    raw = fetch_boc_group(group_name)
    df = transform_mortgage_origination(raw)
    save_csv(df, filepath)
    print(f"Mortgage origination data saved to {filepath}")


# --- Loan-to-Income functions ---
def transform_loan_to_income_ratio(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Transform raw LTI DataFrame into a cleaned DataFrame."""
    df = raw_df.copy()

    df.rename(
        columns={
            '\r\ndate"': 'date', 
            'FVI_MEDIAN_LTI_FTHB': 'MEDIAN_LTI_FTHB', 
            'FVI_MEDIAN_LTI_REPEAT': 'MEDIAN_LTI_REPEAT',
            'FVI_MEDIAN_LTI_INVESTORS': 'MEDIAN_LTI_INVESTORS',
            'FVI_MEDIAN_LTI_MTG_INS': 'MEDIAN_LTI_MTG_INS',
            'FVI_MEDIAN_LTI_MTG_UNINS': 'MEDIAN_LTI_MTG_UNINS',
            'FVI_MEDIAN_LTI_MTG_ALL': 'MEDIAN_LTI_MTG_ALL',
            'FVI_MTG_LTI450_INS': 'LTI450_INS',
            'FVI_MTG_LTI450_UNINS': 'LTI450_UNINS', 
            'FVI_MTG_LTI450_ALL': 'LTI450_ALL',
            'FVI_MTG_LTI450_FTHB': 'LTI450_FTHB',
            'FVI_MTG_LTI450_REPEAT': 'LTI450_REPEAT',
            'FVI_MTG_LTI450_INVESTORS': 'LTI450_INVESTORS', 
            'FVI_MEDIAN_LTI_FTHB_RESL2': 'MEDIAN_LTI_FTHB_RESL2',
            'FVI_MEDIAN_LTI_REPEAT_RESL2': 'MEDIAN_LTI_REPEAT_RESL2',
            'FVI_MEDIAN_LTI_INVESTORS_RESL2': 'MEDIAN_LTI_INVESTORS_RESL2',
            'FVI_MEDIAN_LTI_MTG_UNINS_RESL2': 'MEDIAN_LTI_MTG_UNINS_RESL2',
            'FVI_MEDIAN_LTI_MTG_ALL_MI_RESL2': 'MEDIAN_LTI_MTG_ALL_MI_RESL2',
            'FVI_MTG_LTI450_UNINS_RESL2': 'LTI450_UNINS_RESL2',
            'FVI_MTG_LTI450_ALL_MI_RESL2': 'LTI450_ALL_MI_RESL2', 
            'FVI_MTG_LTI450_FTHB_RESL2': 'LTI450_FTHB_RESL2',
            'FVI_MTG_LTI450_REPEAT_RESL2': 'LTI450_REPEAT_RESL2',
            'FVI_MTG_LTI450_INVESTORS_RESL2': 'LTI450_INVESTORS_RESL2'
        },
        inplace=True,
    )

    # keep median cols only
    cols = ['date', 'MEDIAN_LTI_FTHB', 'MEDIAN_LTI_REPEAT', 'MEDIAN_LTI_INVESTORS', 'MEDIAN_LTI_MTG_INS',
            'MEDIAN_LTI_MTG_UNINS', 'MEDIAN_LTI_MTG_ALL', 'MEDIAN_LTI_FTHB_RESL2', 'MEDIAN_LTI_REPEAT_RESL2',
            'MEDIAN_LTI_INVESTORS_RESL2', 'MEDIAN_LTI_MTG_UNINS_RESL2', 'MEDIAN_LTI_MTG_ALL_MI_RESL2']

    df = clean_date(df, freq='Q')
    df = clean_numeric(df)

    #pivot 
    pivoted_df = pd.wide_to_long(df[cols], ['MEDIAN_LTI'], i='date', j='category', sep='_', suffix='.+')
    pivoted_df.reset_index(inplace=True)

    return pivoted_df


def run_loan_to_income_ratio_etl(filepath: str = "data/processed/loan_to_income_ratio_df.csv") -> None:
    """Run the ETL pipeline for loan-to-income ratio data."""
    group_name = 'FVI_LOAN_TO_INCOME_RATIO_ALL'
    raw = fetch_boc_group(group_name)
    df = transform_loan_to_income_ratio(raw)
    save_csv(df, filepath)
    print(f"Loan-to-income ratio data saved to {filepath}")

# --- Debt Service Ratio functions ---
def transform_debt_service_ratio_median(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Transform raw DSR DataFrame into a cleaned DataFrame."""
    df = raw_df.copy()

    df.rename(
        columns = {
            '\r\ndate"': 'date',

            # % of mortages with DSR over 25 - by mortgage type 
            'FVI_MTG_MDSR_GT25_ALL': 'MDSR_GT25_ALL',
            'FVI_MTG_MDSR_GT25_UNINS': 'MDSR_GT25_UNINS',
            'FVI_MTG_MDSR_GT25_INS': 'MDSR_GT25_INS',

            # Median DSR - by mortgage type 
            'FVI_MEDIAN_MDSR_ALL': 'MEDIAN_MDSR_ALL',
            'FVI_MEDIAN_MDSR_UNINS': 'MEDIAN_MDSR_UNINS',
            'FVI_MEDIAN_MDSR_INS': 'MEDIAN_MDSR_INS',

            # % of mortages with DSR over 25 - by borrower type 
            'FVI_MTG_MDSR_GT25_FTHB': 'MDSR_GT25_FTHB',
            'FVI_MTG_MDSR_GT25_INVESTORS': 'MDSR_GT25_INVESTORS',
            'FVI_MTG_MDSR_GT25_REPEAT': 'MDSR_GT25_REPEAT',

            # Median DSR - by mortgage type 
            'FVI_MEDIAN_MDSR_FTHB': 'MEDIAN_MDSR_FTHB',
            'FVI_MEDIAN_MDSR_INVESTORS': 'MEDIAN_MDSR_INVESTORS',
            'FVI_MEDIAN_MDSR_REPEAT': 'MEDIAN_MDSR_REPEAT',

            # RESL2 versions
            'FVI_MTG_MDSR_GT25_ALL_MI_RESL2': 'MDSR_GT25_ALL_MI_RESL2',
            'FVI_MTG_MDSR_GT25_UNINS_RESL2': 'MDSR_GT25_UNINS_RESL2',
            'FVI_MEDIAN_MDSR_ALL_MI_RESL2': 'MEDIAN_MDSR_ALL_MI_RESL2',
            'FVI_MEDIAN_MDSR_UNINS_RESL2': 'MEDIAN_MDSR_UNINS_RESL2',
            'FVI_MTG_MDSR_GT25_FTHB_RESL2': 'MDSR_GT25_FTHB_RESL2',
            'FVI_MTG_MDSR_GT25_INVESTORS_RESL2': 'MDSR_GT25_INVESTORS_RESL2',
            'FVI_MTG_MDSR_GT25_REPEAT_RESL2': 'MDSR_GT25_REPEAT_RESL2',
            'FVI_MEDIAN_MDSR_FTHB_RESL2': 'MEDIAN_MDSR_FTHB_RESL2',
            'FVI_MEDIAN_MDSR_INVESTORS_RESL2': 'MEDIAN_MDSR_INVESTORS_RESL2',
            'FVI_MEDIAN_MDSR_REPEAT_RESL2': 'MEDIAN_MDSR_REPEAT_RESL2'
        },
        inplace=True,
    )
    # keep median cols only 
    cols = ['date','MEDIAN_MDSR_FTHB', 'MEDIAN_MDSR_INVESTORS', 'MEDIAN_MDSR_REPEAT', 
            'MEDIAN_MDSR_ALL', 'MEDIAN_MDSR_UNINS', 'MEDIAN_MDSR_INS', 'MEDIAN_MDSR_ALL_MI_RESL2',
            'MEDIAN_MDSR_UNINS_RESL2', 'MEDIAN_MDSR_FTHB_RESL2', 'MEDIAN_MDSR_INVESTORS_RESL2', 
            'MEDIAN_MDSR_REPEAT_RESL2']
    
    df = clean_date(df, freq='Q')
    df = clean_numeric(df)

    # pivot 
    pivoted_df = pd.wide_to_long(df[cols], ['MEDIAN_MDSR'], i='date', j='category', sep='_', suffix='.+')
    pivoted_df.reset_index(inplace=True)

    return pivoted_df 

def transform_debt_service_ratio_GT25(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Transform raw DSR DataFrame into a cleaned DataFrame."""
    df = raw_df.copy()

    df.rename(
        columns = {
            '\r\ndate"': 'date',

            # % of mortages with DSR over 25 - by mortgage type 
            'FVI_MTG_MDSR_GT25_ALL': 'MDSR_GT25_ALL',
            'FVI_MTG_MDSR_GT25_UNINS': 'MDSR_GT25_UNINS',
            'FVI_MTG_MDSR_GT25_INS': 'MDSR_GT25_INS',

            # Median DSR - by mortgage type 
            'FVI_MEDIAN_MDSR_ALL': 'MEDIAN_MDSR_ALL',
            'FVI_MEDIAN_MDSR_UNINS': 'MEDIAN_MDSR_UNINS',
            'FVI_MEDIAN_MDSR_INS': 'MEDIAN_MDSR_INS',

            # % of mortages with DSR over 25 - by borrower type 
            'FVI_MTG_MDSR_GT25_FTHB': 'MDSR_GT25_FTHB',
            'FVI_MTG_MDSR_GT25_INVESTORS': 'MDSR_GT25_INVESTORS',
            'FVI_MTG_MDSR_GT25_REPEAT': 'MDSR_GT25_REPEAT',

            # Median DSR - by mortgage type 
            'FVI_MEDIAN_MDSR_FTHB': 'MEDIAN_MDSR_FTHB',
            'FVI_MEDIAN_MDSR_INVESTORS': 'MEDIAN_MDSR_INVESTORS',
            'FVI_MEDIAN_MDSR_REPEAT': 'MEDIAN_MDSR_REPEAT',

            # RESL2 versions
            'FVI_MTG_MDSR_GT25_ALL_MI_RESL2': 'MDSR_GT25_ALL_MI_RESL2',
            'FVI_MTG_MDSR_GT25_UNINS_RESL2': 'MDSR_GT25_UNINS_RESL2',
            'FVI_MEDIAN_MDSR_ALL_MI_RESL2': 'MEDIAN_MDSR_ALL_MI_RESL2',
            'FVI_MEDIAN_MDSR_UNINS_RESL2': 'MEDIAN_MDSR_UNINS_RESL2',
            'FVI_MTG_MDSR_GT25_FTHB_RESL2': 'MDSR_GT25_FTHB_RESL2',
            'FVI_MTG_MDSR_GT25_INVESTORS_RESL2': 'MDSR_GT25_INVESTORS_RESL2',
            'FVI_MTG_MDSR_GT25_REPEAT_RESL2': 'MDSR_GT25_REPEAT_RESL2',
            'FVI_MEDIAN_MDSR_FTHB_RESL2': 'MEDIAN_MDSR_FTHB_RESL2',
            'FVI_MEDIAN_MDSR_INVESTORS_RESL2': 'MEDIAN_MDSR_INVESTORS_RESL2',
            'FVI_MEDIAN_MDSR_REPEAT_RESL2': 'MEDIAN_MDSR_REPEAT_RESL2'
        },
        inplace=True,
    )
    # keep GT25 cols only 
    cols = ['date','MDSR_GT25_ALL', 'MDSR_GT25_UNINS', 'MDSR_GT25_INS',
            'MDSR_GT25_FTHB', 'MDSR_GT25_INVESTORS', 'MDSR_GT25_REPEAT', 
            'MDSR_GT25_ALL_MI_RESL2', 'MDSR_GT25_UNINS_RESL2', 'MDSR_GT25_FTHB_RESL2',
            'MDSR_GT25_INVESTORS_RESL2', 'MDSR_GT25_REPEAT_RESL2']
    
    df = clean_date(df, freq='Q')
    df = clean_numeric(df)

    # pivot 
    pivoted_df = pd.wide_to_long(df[cols], ['MDSR_GT25'], i='date', j='category', sep='_', suffix='.+')
    pivoted_df.reset_index(inplace=True)

    return pivoted_df


def run_debt_service_ratio_etl(
    median_filepath: str = "data/processed/debt_service_ratio_median_df.csv",
    GT25_filepath: str = "data/processed/debt_service_ratio_GT25_df.csv"
    ) -> None:
    """Run the ETL pipeline for debt service ratio data."""
    group_name = 'FVI_MORTGAGE_DEBT_SERVICE_RATIO_ALL'
    raw = fetch_boc_group(group_name)
    median_df = transform_debt_service_ratio_median(raw)
    GT25_df = transform_debt_service_ratio_GT25(raw)
    save_csv(median_df, median_filepath)
    save_csv(GT25_df, GT25_filepath)
    print(f"Debt service ratio median data saved to {median_filepath}")
    print(f"Debt service ratio median data saved to {GT25_filepath}")