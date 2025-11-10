from nsepython import nse_optionchain_scrapper

try:
    data = nse_optionchain_scrapper('NIFTY')
    print(data)
except Exception as e:
    print(f"Error: {e}") 