# NSE Option Chain Google Sheets Updater

This script automatically fetches NIFTY 50 Option Chain data from NSE India and updates a Google Sheet with the latest information.

## Features

- Fetches real-time NIFTY 50 Option Chain data from NSE India
- Filters option chain data to include strikes within ±600 points of current price
- Updates a Google Sheet with:
  - Current NIFTY price and previous day's data
  - Option chain data for both Call (CE) and Put (PE) sides
  - Open Interest, Volume, and Bid price information
- Includes error handling and logging
- Supports automated scheduling

## Prerequisites

- Python 3.7 or higher
- Google Cloud Project with Sheets API enabled
- Google Service Account credentials
- A Google Sheet with appropriate permissions

## Setup

1. Install required packages:
   ```bash
   pip install -r requirements.txt
   ```

2. Create a Google Cloud Project and enable the Google Sheets API

3. Create a Service Account and download the credentials JSON file

4. Create a copy of `.env.example` as `.env` and update the values:
   ```
   GOOGLE_CREDENTIALS_PATH=path/to/your/credentials.json
   GOOGLE_SHEET_NAME=Your Sheet Name
   ```

5. Share your Google Sheet with the Service Account email address

## Usage

Run the script:
```bash
python nse_option_chain_updater.py
```

### Scheduling

To run the script periodically, you can use:

1. Windows Task Scheduler
2. Linux CRON
3. Python scheduler (example):
   ```python
   import schedule
   import time
   
   def job():
       # Import and run the updater
       from nse_option_chain_updater import main
       main()
   
   # Run every 5 minutes
   schedule.every(5).minutes.do(job)
   
   while True:
       schedule.run_pending()
       time.sleep(1)
   ```

## Sheet Structure

The script updates the following information in the sheet:

1. Summary Section (A1:B6):
   - Title
   - Last Updated Time
   - Current NIFTY Price
   - Previous Close
   - Price Difference

2. Option Chain Data (A7 onwards):
   - Strike Price
   - Call (CE) and Put (PE) data including:
     - Open Interest
     - Change in OI
     - Volume
     - Bid Prices
     - Previous Day's Data

## Error Handling

The script includes comprehensive error handling and logging:
- API connection issues
- Data parsing errors
- Sheet update failures
- Configuration problems

All errors are logged with timestamps for debugging.

## Notes

- The script uses IST (Indian Standard Time) for timestamps
- NSE API has rate limits, so consider appropriate scheduling intervals
- Ensure your Google Sheet has enough rows for the data
- The script preserves existing sheet structure and only updates values 