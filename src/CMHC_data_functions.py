import pandas as pd
import numpy as np 
from typing import Dict, Tuple

# R to python
import rpy2.robjects as ro
from rpy2.robjects import pandas2ri, r
from rpy2.robjects.packages import importr
from rpy2.robjects import StrVector

# ---Define column mappings---
dwelling_type_mapping = {
    1: 'Single',
    2: 'Semi-Detached', 
    3: 'Row',
    4: 'Apartment',
    5: 'All'
}

bedroom_type_mapping = {
    1: 'Bachelor',
    2: '1 Bedroom', 
    3: '2 Bedroom',
    4: '3 Bedroom +',
    5: 'Total'
}

van_neighbourhood_mapping = {
    'Cedar Cottage': 'Cedar Cottage',
    'Collingwood': 'Collingwood',
    'Downtown Central': 'Downtown',
    'Downtown Eastside/Strathcona': 'Strathcona',
    'Downtown North': 'Downtown',
    'English Bay': 'West End',
    'Fraser View/Killarny': 'Fraser View/Killarny',
    'Hastings/Sunrise/Grandview/Woodlands': 'Hastings-Sunrise',
    'Kerrisdale': 'Kerrisale',
    'Kitsilano/Point Grey North': 'Kitsilano',
    'Kitsilano/Point Grey South': 'Kitsilano',
    'Marpole Remainder': 'Marpole',
    'Marpole South': 'Marpole',
    'Mount Pleasant': 'Mount Pleasant',
    'North False Creek': 'False Creek',
    'Point Grey': 'Point Grey',
    'Renfrew': 'Renfrew',
    'Riley Park': 'Riley Park',
    'South Cambie': 'South Cambie',
    'South False Creek': 'False Creek',
    'South Granville': 'South Granville',
    'Sunset': 'Sunset',
    'West End/Stanley Park South': 'West End',
    'Westside/Kerrisdale Remainder': 'Westside'
}

van_lat_lon_mapping = {
    'Cedar Cottage': (49.2463833, -123.0736849), 
    'Collingwood': (49.25809097290039,-123.04418182373047), 
    'Downtown': (49.278696, -123.119153), 
    'False Creek': (49.268665, -123.110586),
    'Fraser View/Killarny': (49.2114308,-123.0626591), 
    'Hastings-Sunrise': (49.2775935,-123.0439199), 
    'Kerrisale': (49.2337984,-123.155269),
    'Kitsilano': (49.267726, -123.168479), 
    'Marpole': (49.211767, -123.130277), 
    'Mount Pleasant': (49.262570, -123.101071), 
    'Point Grey': (49.263611, -123.199719), 
    'Renfrew': (49.250381, -123.040740),
    'Riley Park': (49.241645, -123.101557), 
    'South Granville': (49.244768, -123.139248), 
    'South Cambie': (49.249091, -123.121380), 
    'Strathcona': (49.28304672241211,-123.08951568603516),
    'Sunset': (49.217014, -123.090871), 
    'Westside': (49.251395, -123.173137),
    'West End': (49.289705, -123.138006) 
}

# ---Define general functions---
def save_csv(df: pd.DataFrame, filepath: str):
    """Save processed DataFrame to CSV."""
    df.to_csv(filepath, index=False)

def transform_construction_ts_data(
    raw_df: pd.DataFrame,
    drop_cols: list[str] = None,
    rename_cols: dict[str, str] = None,
    value_col: str = None,
    date_col: str = None,
    date_unit: str = None,
    date_origin: str = None,
    mappings: dict = None,
    mapping_col: str = None,
) -> pd.DataFrame:
    """Transform raw construction time series data into a cleaned DataFrame."""

    df = raw_df.copy()

    if drop_cols:
        df.drop(columns=drop_cols, inplace=True)

    if rename_cols:
        df.rename(columns=rename_cols, inplace=True)

    if value_col:
        df[value_col] = pd.to_numeric(df[value_col], errors="coerce").fillna(0)

    if date_col:
        df[date_col] = pd.to_datetime(
            df[date_col], unit=date_unit, origin=date_origin
        )

    if mappings:
        df[mapping_col] = df[mapping_col].map(mappings)

    return df

def transform_neighbourhood_grouped_construction_data(
    raw_df: pd.DataFrame,
    drop_cols: list[str] = None,
    rename_cols: dict = None,
    value_col: str = None,
    date_col: str = None,
    date_unit: str = None,
    date_origin: str = None,
    mappings: dict = None,
    mapping_col: str = None,
    neighbourhood_mappings: dict = None,
    lat_lon_mappings: dict = None,
    group_cols: list[str] = None,
    agg_dict: Dict[str, Tuple[str, str]] = None,
) -> pd.DataFrame:
    """Transform raw housing start by neighbourhood into a cleaned DataFrame."""
    df = raw_df.copy()

    # Dropping unncessary columns 
    if drop_cols:
        df.drop(columns=drop_cols, inplace=True)

    # Remove blank from column name 
    if rename_cols:
        df.rename(columns=rename_cols, inplace=True)

    # Clean and convert value to numeric 
    if value_col:
        df[value_col] = pd.to_numeric(df[value_col], errors='coerce').fillna(0)

    # Map dwelling index to names  
    if mappings:
        df[mapping_col] = df[mapping_col].map(mappings) 

    # Drop total counts (blank under Neighbourhoods column) and create new neighbourhood areas
    if neighbourhood_mappings:
        df = df[df['Neighbourhoods'].notna()]
        df['New_Neighbourhoods'] = df['Neighbourhoods'].map(neighbourhood_mappings) 

    # Group by with re-grouped Neighbourhoods
    df_grouped = df.groupby(group_cols, as_index=False).agg(**agg_dict)
    df_grouped.rename(columns={'New_Neighbourhoods':'Neighbourhoods'}, inplace=True)

    # Attach latitude/longitude for mapping
    if lat_lon_mappings:
        df_grouped['lat_lon'] = df_grouped['Neighbourhoods'].map(lat_lon_mappings)
        df_grouped[['lat', 'lon']] = pd.DataFrame(df_grouped['lat_lon'].tolist())
        df_grouped.drop(columns=['lat_lon'], inplace=True)

    return df_grouped

def transform_market_metrics(
    oct_survey_raw: pd.DataFrame, 
    apr_survey_raw: pd.DataFrame,
    drop_cols: list[str] = None,
    rename_cols: dict = None,
    bedroom_mapping: dict = None,
    series_name: str = None
 )-> pd.DataFrame:
    """Transform raw market metric data into a cleaned DataFrame."""

    #---October survey---
    oct_survey = oct_survey_raw.copy()

    # Drop unnecessary columns
    oct_survey.drop(columns=drop_cols, inplace=True)

    # Remove blank from column name
    oct_survey.rename(columns=rename_cols, inplace=True)

    # Convert CMHC date (stored as days since 1970-01-01) to datetime
    oct_survey['Date'] = pd.to_datetime(oct_survey['Date'], unit='d', origin='1970-01-01')

    # Map bedroom index to names
    oct_survey['Bedroom_Type'] = oct_survey['Bedroom_Type'].map(bedroom_mapping)

    # Clean and convert value to numeric
    oct_survey['Value'] = pd.to_numeric(oct_survey['Value'], errors='coerce')

    #---April survey---
    apr_survey = apr_survey_raw.copy()
    apr_survey.drop(columns=drop_cols, inplace=True)
    apr_survey.rename(columns=rename_cols, inplace=True)
    apr_survey['Date'] = pd.to_datetime(apr_survey['Date'], unit='d', origin='1970-01-01')
    apr_survey['Bedroom_Type'] = apr_survey['Bedroom_Type'].map(bedroom_mapping)
    apr_survey['Value'] = pd.to_numeric(apr_survey['Value'], errors='coerce')

    # Combine both October and April surveys
    merged_df = pd.concat([oct_survey, apr_survey])

    # Sort records by date
    merged_df.sort_values(by='Date', inplace=True)

    # Forward fill missing values within each bedroom type
    merged_df['Value'] = merged_df.groupby('Bedroom_Type')['Value'].ffill()

    # Rename Value column 
    merged_df.rename(columns={'Value': series_name}, inplace=True)

    return merged_df


# ---Housing start functions---
def run_housing_start_etl(
    ts_filepath: str = "data/processed/starts_ts_van_df.csv",
    group_filepath: str = "data/processed/starts_grouped_neighbourhood_van_df.csv",
) -> None:
    """ETL pipeline for housing start data."""

    ro.r(
        '''
        library('cmhc')

        starts_ts_van <- get_cmhc(
            survey = 'Scss',
            series = 'Starts',
            dimension = "Dwelling Type",
            breakdown = 'Historical Time Periods',
            geo_uid = "5915022"
        )

        starts_neighbourhood_van <- get_cmhc(
            survey = 'Scss',
            series = 'Starts',
            dimension = "Dwelling Type",
            breakdown = 'Neighbourhoods',
            geo_uid = "5915022"
        )
        '''
    )

    raw_ts = pandas2ri.rpy2py(r["starts_ts_van"])
    raw_neighbourhood = pandas2ri.rpy2py(r["starts_neighbourhood_van"])

    ts_df = transform_construction_ts_data(
        raw_df=raw_ts,
        drop_cols=["DateString", "Survey"],
        rename_cols={"Dwelling Type": "Dwelling_Type"},
        value_col="Value",
        date_col="Date",
        date_unit="d",
        date_origin="1970-01-01",
        mappings=dwelling_type_mapping,
        mapping_col="Dwelling_Type",
    )

    neighbourhood_df = transform_neighbourhood_grouped_construction_data(
        raw_df=raw_neighbourhood,
        drop_cols=["Survey"],
        rename_cols={"Dwelling Type": "Dwelling_Type"},
        value_col="Value",
        mappings=dwelling_type_mapping,
        mapping_col="Dwelling_Type",
        neighbourhood_mappings=van_neighbourhood_mapping,
        lat_lon_mappings=van_lat_lon_mapping,
        group_cols=["New_Neighbourhoods", "Dwelling_Type"],
        agg_dict={"housing_starts": ("Value", "sum")},
    )

    save_csv(ts_df, ts_filepath)
    print(f"Housing start time series data saved to {ts_filepath}")

    save_csv(neighbourhood_df, group_filepath)
    print(f"Housing start neighbourhood data saved to {group_filepath}")


# ---Housing completion function---
def run_housing_completion_etl(
    ts_filepath: str = "data/processed/completion_ts_van_df.csv", 
    group_filepath: str = "data/processed/completion_grouped_neighbourhood_van_df.csv"
) -> None:
    """ETL pipeline for housing completion data."""

    ro.r('''
    library('cmhc')

    completion_ts_van <- get_cmhc(
            survey='Scss', 
            series='Completions', 
            dimension = "Dwelling Type", 
            breakdown = 'Historical Time Periods', 
            geo_uid = "5915022"
        )

    completions_neighbourhood_van <- get_cmhc(
            survey='Scss', 
            series='Completions', 
            dimension = "Dwelling Type", 
            breakdown = 
            'Neighbourhoods', 
            geo_uid = "5915022"
        )
    '''
    )

    raw_ts = pandas2ri.rpy2py(r['completion_ts_van'])
    raw_neighbourhood = pandas2ri.rpy2py(r['completions_neighbourhood_van'])

    ts_df = transform_construction_ts_data(
            raw_df=raw_ts,
            drop_cols=["DateString", "Survey"],
            rename_cols={"Dwelling Type": "Dwelling_Type"},
            value_col="Value",
            date_col="Date",
            date_unit="d",
            date_origin="1970-01-01",
            mappings=dwelling_type_mapping,
            mapping_col="Dwelling_Type"
        )

    neighbourhood_df = transform_neighbourhood_grouped_construction_data(
            raw_df=raw_neighbourhood,
            drop_cols=["Survey"],
            rename_cols={"Dwelling Type": "Dwelling_Type"},
            value_col="Value",
            mappings=dwelling_type_mapping,
            mapping_col="Dwelling_Type",
            neighbourhood_mappings=van_neighbourhood_mapping,
            lat_lon_mappings=van_lat_lon_mapping,
            group_cols=["New_Neighbourhoods", "Dwelling_Type"],
            agg_dict={"completion": ("Value", "sum")}
        )

    save_csv(ts_df, ts_filepath)
    print(f"Completion time series data saved to {ts_filepath}")

    save_csv(neighbourhood_df, group_filepath)
    print(f"Completion neighbourhood data saved to {group_filepath}")

# ---Unabsorbed inventory function---
def run_unabsorbed_etl(
    ts_filepath: str = "data/processed/unabsorbed_ts_van_df.csv", 
    group_filepath: str = "data/processed/unabsorbed_grouped_neighbourhood_van_df.csv"
    ) -> None:
    """ETL pipeline for unabsorbed inventory data."""

    ro.r('''
    library('cmhc')

    unabsorbed_ts_van <- get_cmhc(
            survey='Scss', 
            series='Unabsorbed Inventory', 
            dimension = "Dwelling Type", 
            breakdown = 'Historical Time Periods', 
            geo_uid = "5915022"
        )

    unabsorbed_neighbourhood_van <- get_cmhc(
            survey='Scss', 
            series='Unabsorbed Inventory', 
            dimension = "Dwelling Type", 
            breakdown = 'Neighbourhoods', 
            geo_uid = "5915022"
        )
    '''
    )

    raw_ts = pandas2ri.rpy2py(r['unabsorbed_ts_van'])
    raw_neighbourhood = pandas2ri.rpy2py(r['unabsorbed_neighbourhood_van'])

    ts_df = transform_construction_ts_data(
            raw_df=raw_ts,
            drop_cols=["DateString", "Survey"],
            rename_cols={"Dwelling Type": "Dwelling_Type"},
            value_col="Value",
            date_col="Date",
            date_unit="d",
            date_origin="1970-01-01",
            mappings=dwelling_type_mapping,
            mapping_col="Dwelling_Type"
        )

    neighbourhood_df = transform_neighbourhood_grouped_construction_data(
            raw_df=raw_neighbourhood,
            drop_cols=["Survey"],
            rename_cols={"Dwelling Type": "Dwelling_Type"},
            value_col="Value",
            mappings=dwelling_type_mapping,
            mapping_col="Dwelling_Type",
            neighbourhood_mappings=van_neighbourhood_mapping,
            lat_lon_mappings=van_lat_lon_mapping,
            group_cols=["New_Neighbourhoods", "Dwelling_Type"],
            agg_dict={"unabsorbed_inventory": ("Value", "sum")}
        )

    save_csv(ts_df, ts_filepath)
    print(f"Unabsorbed inventory time series data saved to {ts_filepath}")

    save_csv(neighbourhood_df, group_filepath)
    print(f"Unabsorbed inventory neighbourhood data saved to {group_filepath}")

# --- Under construction function ---
def run_uc_etl(
    ts_filepath: str = "data/processed/uc_ts_van_df.csv", 
    group_filepath: str = "data/processed/uc_grouped_neighbourhood_van_df.csv"
) -> None:
    """ETL pipeline for under construction data."""

    ro.r('''
    library('cmhc')

    uc_ts_van <- get_cmhc(
            survey='Scss', 
            series='Under Construction',
            dimension = "Dwelling Type", 
            breakdown = 'Historical Time Periods', 
            geo_uid = "5915022"
        )

    uc_neighbourhood_van <- get_cmhc(
            survey='Scss', series='Under Construction', 
            dimension = "Dwelling Type", 
            breakdown = 'Neighbourhoods', 
            geo_uid = "5915022"
        )
    '''
    )

    raw_ts = pandas2ri.rpy2py(r['uc_ts_van'])
    raw_neighbourhood = pandas2ri.rpy2py(r['uc_neighbourhood_van'])

    ts_df = transform_construction_ts_data(
            raw_df=raw_ts,
            drop_cols=["DateString", "Survey"],
            rename_cols={"Dwelling Type": "Dwelling_Type"},
            value_col="Value",
            date_col="Date",
            date_unit="d",
            date_origin="1970-01-01",
            mappings=dwelling_type_mapping,
            mapping_col="Dwelling_Type"
        )

    neighbourhood_df = transform_neighbourhood_grouped_construction_data(
            raw_df=raw_neighbourhood,
            drop_cols=["Survey"],
            rename_cols={"Dwelling Type": "Dwelling_Type"},
            value_col="Value",
            mappings=dwelling_type_mapping,
            mapping_col="Dwelling_Type",
            neighbourhood_mappings=van_neighbourhood_mapping,
            lat_lon_mappings=van_lat_lon_mapping,
            group_cols=["New_Neighbourhoods", "Dwelling_Type"],
            agg_dict={"under_construction": ("Value", "sum")}
        )

    save_csv(ts_df, ts_filepath)
    print(f"Under construction time series data saved to {ts_filepath}")

    save_csv(neighbourhood_df, group_filepath)
    print(f"Under construction neighbourhood data saved to {group_filepath}")


def build_combined_construction(
    starts_filepath: str = "data/processed/starts_grouped_neighbourhood_van_df.csv", 
    completion_filepath: str = "data/processed/completion_grouped_neighbourhood_van_df.csv",
    unabsorbed_filepath: str = "data/processed/unabsorbed_grouped_neighbourhood_van_df.csv",
    uc_filepath: str = "data/processed/uc_grouped_neighbourhood_van_df.csv",
    combined_filepath: str = "data/processed/combined_neighbourhood_construction_van_df"
) -> None:

    """Building dataframe with starts, completion, unabsorbed, under construction data combined."""

    starts_df = pd.read_csv(starts_filepath)
    completion_df = pd.read_csv(completion_filepath)
    unabsorbed_df = pd.read_csv(unabsorbed_filepath)
    uc_df = pd.read_csv(uc_filepath)

    construction_merged_df = (
        starts_df.merge(
            completion_df[["Neighbourhoods", "Dwelling_Type", "completion"]],
            on=["Neighbourhoods", "Dwelling_Type"],
            how="left",
        )
        .merge(
            unabsorbed_df[
                ["Neighbourhoods", "Dwelling_Type", "unabsorbed_inventory"]
            ],
            on=["Neighbourhoods", "Dwelling_Type"],
            how="left",
        )
        .merge(
            uc_df[["Neighbourhoods", "Dwelling_Type", "under_construction"]],
            on=["Neighbourhoods", "Dwelling_Type"],
            how="left",
        )
    )

    save_csv(construction_merged_df, combined_filepath)
    print(f"Combined construction data saved to {combined_filepath}")


# ---Vacancy data funciton---
def vacancy_etl(filepath: str = "data/processed/vacancy_van_df.csv") -> None:
    """ETL pipeline for vacancy rate data."""
    
    ro.r('''
    library('cmhc')

    vacancy_ts_van <- get_cmhc(
            survey='Rms', 
            series='Vacancy Rate', 
            dimension = "Bedroom Type", 
            breakdown = 'Historical Time Periods', 
            geo_uid = "5915022", 
            filters = list("season"="October")
        )

    vacancy_ts_van2 <- get_cmhc(
            survey='Rms', 
            series='Vacancy Rate', 
            dimension = "Bedroom Type", 
            breakdown = 'Historical Time Periods', 
            geo_uid = "5915022", 
            filters = list("season"="April")
        )
    '''
    )

    raw_oct = pandas2ri.rpy2py(r['vacancy_ts_van'])
    raw_apr = pandas2ri.rpy2py(r['vacancy_ts_van2'])

    vacancy_van_df = transform_market_metrics(
                             oct_survey_raw = raw_oct, 
                             apr_survey_raw = raw_apr,
                             drop_cols = ['DateString', 'Survey', 'Quality'],
                             rename_cols = {'Bedroom Type': 'Bedroom_Type'},
                             bedroom_mapping = bedroom_type_mapping,
                             series_name = 'Vacancy'
                             )
    
    save_csv(vacancy_van_df, filepath)
    print(f"Vacancy rate data saved to {filepath}")

# ---Average rent ETL---
def avg_rent_etl(filepath: str = "data/processed/avg_rent_van_df.csv") -> None:
    """ETL pipeline for vacancy rate data."""
    
    ro.r('''
    library('cmhc')

    avg_rent_ts_van <- get_cmhc(
            survey='Rms', 
            series='Average Rent', 
            dimension = "Bedroom Type", 
            breakdown = 'Historical Time Periods', 
            geo_uid = "5915022", 
            filters = list("season"="October")
        )

    avg_rent_ts_van2 <- get_cmhc(
            survey='Rms', 
            series='Average Rent', 
            dimension = "Bedroom Type", 
            breakdown = 'Historical Time Periods', 
            geo_uid = "5915022", 
            filters = list("season"="April")
        )
    '''
    )

    raw_oct = pandas2ri.rpy2py(r['avg_rent_ts_van'])
    raw_apr = pandas2ri.rpy2py(r['avg_rent_ts_van2'])

    avg_rent_van_df = transform_market_metrics(
                             oct_survey_raw = raw_oct, 
                             apr_survey_raw = raw_apr,
                             drop_cols = ['DateString', 'Survey', 'Quality'],
                             rename_cols = {'Bedroom Type': 'Bedroom_Type'},
                             bedroom_mapping = bedroom_type_mapping,
                             series_name = 'Avg_Rent'
                             )
    
    save_csv(avg_rent_van_df, filepath)
    print(f"Average rent data saved to {filepath}")


def build_combined_market_metrics(
    vacancy_filepath: str = "data/processed/vacancy_van_df.csv", 
    avg_rent_filepath: str = "data/processed/avg_rent_van_df.csv",
    combined_filepath: str = "data/processed/combined_market_metrics_van_df"
) -> None:

    """Building dataframe with vacancy and average rent data combined."""

    vacancy_df = pd.read_csv(vacancy_filepath)
    avg_rent_df = pd.read_csv(avg_rent_filepath)

    merged_df = vacancy_df.merge(avg_rent_df[['Date', 'Bedroom_Type', 'Avg_Rent']], on=['Date', 'Bedroom_Type'], how='left')
               
    # caclulate YOY change 
    merged_df['prev_Avg_Rent'] = merged_df.groupby('Bedroom_Type')['Avg_Rent'].shift(1)
    merged_df['prev_Vacancy'] = merged_df.groupby('Bedroom_Type')['Vacancy'].shift(1)
    merged_df['Avg_Rent_YOY'] = (merged_df['Avg_Rent'] - merged_df['prev_Avg_Rent']) / merged_df['prev_Avg_Rent']
    merged_df['Vacancy_YOY'] = (merged_df['Vacancy'] - merged_df['prev_Vacancy'])

    save_csv(merged_df, combined_filepath)
    print(f"Combined market metrics data saved to {combined_filepath}")