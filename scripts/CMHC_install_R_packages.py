"""
This script checks if the required R packages for the CMHC API are installed, and install them if needed. 
"""
import rpy2.robjects as ro
from rpy2.robjects import pandas2ri, r
from rpy2.robjects.packages import importr
from rpy2.robjects import StrVector

# Activate conversion between pandas and R
pandas2ri.activate()

# Get utils package (for installing/loading)
utils = importr('utils')

required_packages = ["cmhc", "systemfonts"]
installed_packages = list(utils.installed_packages())
packages_to_install = [p for p in required_packages if p not in installed_packages]

if packages_to_install:
    print(f"Installing missing R packages: {to_install}")
    utils.install_packages(StrVector(to_install))
else:
    print(f"All R packages are already installed.")