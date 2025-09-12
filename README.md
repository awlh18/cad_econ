# Vancouver condo market tracker 

## About

An interactive Tableau dashboard that provides a holistic view on City of Vancouver's condo market alongside other indicators of the Canadian mortgage market. 

The dashboard highlights Vancouver’s condo market activities, such as housing starts, completions, and inventory levels. It also tracks mortgage rate trends, origination volumes, and household financial vulnerability, offering a comprehensive view of market sentiment. The objective is to help real estate market participants, such as realtors, investors, renters and policymakers make more informed decisions. 

Data are sourced from publically available data provided by the Bank of Canada (BoC) and the Canada Mortgage and Housing Corporation (CMHC) via public APIs.


### Dashboard 

The dashboard is available on Tableau Public and can be accessed [here](https://public.tableau.com/app/profile/alex.wong4969/viz/Vancondomonitor/Dashboard1).

![screenshot1](images/screenshot_van_tracker.png)


![screenshot2](images/screenshot_market_pulse.png)


## Repository structure

The repository is structured as follows: 

- `data/`:
Contains processed datasets used for the dashboard.

- `images/`:
Stores screenshots for illustration purposes.

- `scripts/`:
Contains scripts for extracting, transforming, and loading data from external sources (e.g., BOC and CMHC) into structured formats for the dashboard.

- `src/`:
Contains reusable functions that support the extract, transform, load (ETL) pipeline. 
