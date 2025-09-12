# Vancouver condo market tracker 

## About

An interactive Tableau dashboard that provides key statistics about City of Vancouver's condo market alongside other indicators of the Canadian mortgage market, providing real estate market participants a holistic market view to support informed decisions. 

Data are sourced from publically available data provided by the Bank of Canada (BoC) and the Canada Mortgage and Housing Corporation (CMHC).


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
