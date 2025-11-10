import requests
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import pandas as pd
from datetime import datetime
import pytz
import time
import json
import logging
from typing import Dict, List, Tuple
import os
from dotenv import load_dotenv
from nsepython import nse_optionchain_scrapper, nse_eq

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

class NSEOptionChainUpdater:
    def __init__(self, credentials_path: str, sheet_name: str, update_interval: int = 300):
        """
        Initialize the NSE Option Chain Updater
        
        Args:
            credentials_path (str): Path to Google Service Account credentials JSON
            sheet_name (str): Name of the Google Sheet to update
            update_interval (int): Time interval between updates in seconds (default: 300 seconds = 5 minutes)
        """
        self.credentials_path = credentials_path
        self.sheet_name = sheet_name
        self.update_interval = update_interval
        self.setup_google_sheets()
        
    def setup_google_sheets(self):
        """Setup Google Sheets API connection"""
        try:
            scope = ['https://spreadsheets.google.com/feeds',
                    'https://www.googleapis.com/auth/drive']
            credentials = ServiceAccountCredentials.from_json_keyfile_name(
                self.credentials_path, scope)
            self.gc = gspread.authorize(credentials)
            self.worksheet = self.gc.open(self.sheet_name).sheet1
            logger.info("Successfully connected to Google Sheets")
        except Exception as e:
            logger.error(f"Failed to setup Google Sheets: {str(e)}")
            raise

    def fetch_nse_data(self) -> Tuple[float, float, List[Dict]]:
        """Fetch option chain data using nsepython"""
        try:
            # Get option chain data
            data = nse_optionchain_scrapper('NIFTY')
            records = data['records']
            current_price = float(records['underlyingValue'])
            # Fix for prevClose missing
            if 'prevClose' in records:
                prev_close = float(records['prevClose'])
            else:
                eq_data = nse_eq('NIFTY')
                if 'previousClose' in eq_data:
                    prev_close = float(eq_data['previousClose'])
                else:
                    prev_close = current_price  # Fallback to current price
            option_data = records['data']
            # Filter strikes within ±600 points
            filtered = [
                r for r in option_data
                if abs(float(r['strikePrice']) - current_price) <= 600
            ]
            return current_price, prev_close, filtered
        except Exception as e:
            logger.error(f"Failed to fetch NSE data: {str(e)}")
            raise

    def prepare_sheet_data(self, current_price: float, records: List[Dict]) -> List[List]:
        """
        Prepare data for Google Sheets update in CALLS | STRIKE | PUTS format (single header row) and filter empty rows
        """
        try:
            header = [
                'CE OI', 'CE Change OI', 'CE Volume', 'CE IV', 'CE LTP', 'CE CHNG', 'CE BID QTY', 'CE BID', 'CE ASK', 'CE ASK QTY',
                'Strike Price',
                'PE BID QTY', 'PE BID', 'PE ASK', 'PE ASK QTY', 'PE CHNG', 'PE LTP', 'PE IV', 'PE Volume', 'PE Change OI', 'PE OI'
            ]
            rows = [header]
            for record in records:
                strike = record['strikePrice']
                ce = record.get('CE', {})
                pe = record.get('PE', {})
                row = [
                    ce.get('openInterest', '-') if ce.get('openInterest', '-') not in [None, ''] else '-',
                    ce.get('changeinOpenInterest', '-') if ce.get('changeinOpenInterest', '-') not in [None, ''] else '-',
                    ce.get('totalTradedVolume', '-') if ce.get('totalTradedVolume', '-') not in [None, ''] else '-',
                    ce.get('impliedVolatility', '-') if ce.get('impliedVolatility', '-') not in [None, ''] else '-',
                    ce.get('lastPrice', '-') if ce.get('lastPrice', '-') not in [None, ''] else '-',
                    ce.get('change', '-') if ce.get('change', '-') not in [None, ''] else '-',
                    ce.get('bidQty', '-') if ce.get('bidQty', '-') not in [None, ''] else '-',
                    ce.get('bidprice', '-') if ce.get('bidprice', '-') not in [None, ''] else '-',
                    ce.get('askPrice', '-') if ce.get('askPrice', '-') not in [None, ''] else '-',
                    ce.get('askQty', '-') if ce.get('askQty', '-') not in [None, ''] else '-',
                    strike,
                    pe.get('bidQty', '-') if pe.get('bidQty', '-') not in [None, ''] else '-',
                    pe.get('bidprice', '-') if pe.get('bidprice', '-') not in [None, ''] else '-',
                    pe.get('askPrice', '-') if pe.get('askPrice', '-') not in [None, ''] else '-',
                    pe.get('askQty', '-') if pe.get('askQty', '-') not in [None, ''] else '-',
                    pe.get('change', '-') if pe.get('change', '-') not in [None, ''] else '-',
                    pe.get('lastPrice', '-') if pe.get('lastPrice', '-') not in [None, ''] else '-',
                    pe.get('impliedVolatility', '-') if pe.get('impliedVolatility', '-') not in [None, ''] else '-',
                    pe.get('totalTradedVolume', '-') if pe.get('totalTradedVolume', '-') not in [None, ''] else '-',
                    pe.get('changeinOpenInterest', '-') if pe.get('changeinOpenInterest', '-') not in [None, ''] else '-',
                    pe.get('openInterest', '-') if pe.get('openInterest', '-') not in [None, ''] else '-',
                ]
                # Only add the row if at least one value (besides Strike Price) is not '-'
                if any(cell != '-' for i, cell in enumerate(row) if i != 10):
                    rows.append(row)
            return rows
        except Exception as e:
            logger.error(f"Failed to prepare sheet data: {str(e)}")
            raise

    def update_sheet(self, data: List[List], current_price: float, prev_close: float):
        """
        Update Google Sheet with new data
        
        Args:
            data (List[List]): Formatted data for Google Sheets
            current_price (float): Current NIFTY price
            prev_close (float): Previous day's closing price
        """
        try:
            # Update summary information
            ist = pytz.timezone('Asia/Kolkata')
            current_time = datetime.now(ist).strftime('%Y-%m-%d %H:%M:%S')
            price_diff = current_price - prev_close
            price_diff_pct = (price_diff / prev_close) * 100
            
            summary_data = [
                ['NIFTY Option Chain Data'],
                ['Last Updated:', current_time],
                ['Current NIFTY Price:', current_price],
                ['Previous Close:', prev_close],
                ['Difference:', f'{price_diff:.2f} ({price_diff_pct:.2f}%)'],
                []  # Empty row for spacing
            ]
            
            # Update summary section
            self.worksheet.update('A1:B6', summary_data)
            
            # Update option chain data
            if len(data) > 0:
                self.worksheet.update('A7', data)
            
            logger.info("Successfully updated Google Sheet")
        except Exception as e:
            logger.error(f"Failed to update sheet: {str(e)}")
            raise

    def run(self):
        """Main execution method"""
        try:
            while True:
                try:
                    # Fetch and process data
                    current_price, prev_close, filtered_records = self.fetch_nse_data()
                    
                    # Prepare and update sheet
                    sheet_data = self.prepare_sheet_data(current_price, filtered_records)
                    self.update_sheet(sheet_data, current_price, prev_close)
                    
                    logger.info("Successfully completed data update cycle")
                    
                    # Wait for the specified interval before next update
                    logger.info(f"Waiting {self.update_interval} seconds before next update...")
                    time.sleep(self.update_interval)
                    
                except Exception as e:
                    logger.error(f"Error in update cycle: {str(e)}")
                    logger.info(f"Retrying in {self.update_interval} seconds...")
                    time.sleep(self.update_interval)
                    
        except KeyboardInterrupt:
            logger.info("Update process stopped by user")
        except Exception as e:
            logger.error(f"Main execution failed: {str(e)}")
            raise

def main():
    """Main function to run the updater"""
    try:
        # Get configuration from environment variables
        credentials_path = os.getenv('GOOGLE_CREDENTIALS_PATH')
        sheet_name = os.getenv('GOOGLE_SHEET_NAME')
        update_interval = int(os.getenv('UPDATE_INTERVAL', '300'))  # Default 5 minutes
        
        if not credentials_path or not sheet_name:
            raise ValueError("Missing required environment variables")
        
        updater = NSEOptionChainUpdater(credentials_path, sheet_name, update_interval)
        
        # Run the updater
        updater.run()
        
    except Exception as e:
        logger.error(f"Main execution failed: {str(e)}")
        raise

if __name__ == "__main__":
    main() 
    