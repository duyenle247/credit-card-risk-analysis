# Data attribution and license

The dataset is **Default of Credit Card Clients**, credited by UCI as:

Yeh, I. (2009). *Default of Credit Card Clients* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C55S3H

- Dataset page: https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients
- Original download: https://archive.ics.uci.edu/static/public/350/default%2Bof%2Bcredit%2Bcard%2Bclients.zip
- License: [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/)
- Local acquisition date: 2026-12-15.

`data/raw/credit_card_clients.csv` is a format conversion of the UCI Excel file. The top metadata row was omitted, source field names were retained, and `default payment next month` was renamed to `DEFAULT_NEXT_MONTH`. All 750,000 numeric cells were preserved. Derived files add descriptive features and reshape history; no source client rows were removed.

The data license and attribution apply to the public dataset and its derivatives; this file does not assign a new software license to the project code or to third-party references. No endorsement by UCI, the dataset creator or a bank is implied.
