import re
import os
import requests
from datetime import datetime
from bs4 import BeautifulSoup
import pandas as pd


dt_day = f'0{datetime.today().day}' if datetime.today().day < 10 else str(datetime.today().day)
dt_month = f'0{datetime.today().month}' if datetime.today().month < 10 else str(datetime.today().month)
dt_year = datetime.today().year

# url = f"https://tge.pl/energia-elektryczna-rdn?dateShow={dt_day}-{dt_month}-{dt_year}&dateAction=next"

def web_scrapping_data_from_tge(url):
    # Description of the function
    directory = "Fixing"
    second_directory = "Base_h"
    third_directory = "Base_D"
    parent_dir = r"C:\Users\wojciech.maniak\OneDrive - NEC Group\Documents\Projects\2025.12.05 Energy Prices\TGE"
    
    # 1. Download HTML
    fixing_response = requests.get(url)
    if fixing_response.status_code == 200:
        soup = BeautifulSoup(fixing_response.text, "lxml")
        # Finding the date related to prices:
        date_section = soup.find('h4', class_='kontrakt-date')
        fixing_table = soup.find('table', id="rdn")
        tge_base_D_table = soup.find('table', id="footable_indeksy_0")
        tge_base_h_link_element = soup.find('a', class_='more show-indeksy-0')
        
        # Finding the date
        if date_section:
            # Extract the date information
            date_str = date_section.find('small').text.strip()
            # Use a regular expression to extract the date pattern
            match = re.search(r'\b\d{1,2}-\d{1,2}-\d{4}\b', date_str)
            if match:
                extracted_date = match.group()
                year = extracted_date[6:]
                month = extracted_date[3:5]
                day = extracted_date[0:2]
                
                # Create the full directory path
                full_path = os.path.join(parent_dir, directory, year, month)
                os.makedirs(full_path, exist_ok=True)
                
                # Create the filename
                fixing_filename = f"{year}-{month}-{day}.csv"
                fixing_filepath = os.path.join(full_path, fixing_filename)
                
            else:
                print("Date not found in the string.")
                return
        else:
            print("No date section found.")
            return
            
        # Processing the table with Fixing 1 & Fixing 2 prices and volumes
        if fixing_table is not None:
            if os.path.exists(fixing_filepath):
                print(f"File already exists, skipping: {fixing_filepath}")
            else:
                dfs = pd.read_html(str(fixing_table), decimal=",", thousands=" ", header=[0, 1])
                df = dfs[0]
                
                # Combine multi-level headers
                new_columns = []
                for col in df.columns:
                    level_0, level_1 = col
                    # Skip "Unnamed" columns and just use the second level
                    if "Unnamed" in level_0:
                        new_columns.append(level_1)
                    else:
                        # Combine both levels with a space
                        new_columns.append(f"{level_0} {level_1}".strip())
                
                df.columns = new_columns
                
                # Save the DataFrame to CSV
                df.to_csv(fixing_filepath, index=False, encoding='utf-8-sig')
                print(f"Data saved successfully to: {fixing_filepath}")
        else:
            print("No table found with Fixing 1 & 2")
        
        # Processing the table with TGE Base hourly prices
        if tge_base_h_link_element is not None:
            tge_base_h_link = tge_base_h_link_element['href']
            
            # Construct the full URL properly
            if tge_base_h_link.startswith('/'):
                base_h_url = f'https://tge.pl{tge_base_h_link}'
            else:
                base_h_url = f'https://tge.pl/{tge_base_h_link}'
            
            print(f"Fetching Base_h data from: {base_h_url}")
            
            # Request the Base_h page
            base_h_response = requests.get(base_h_url)
            if base_h_response.status_code == 200:
                base_h_soup = BeautifulSoup(base_h_response.text, 'lxml')
                base_h_table = base_h_soup.find('table', id="footable_kontrakty_godzinowe")
                
                if base_h_table is not None:
                    # Create the directory path for Base_h
                    base_h_path = os.path.join(parent_dir, second_directory, year, month)
                    os.makedirs(base_h_path, exist_ok=True)
                    
                    # Create the filename
                    base_h_filename = f"{year}-{month}-{day}.csv"
                    base_h_filepath = os.path.join(base_h_path, base_h_filename)
                    
                    if os.path.exists(base_h_filepath):
                        print(f"File already exists, skipping: {base_h_filepath}")
                    else:
                        # Use pandas to read the table
                        base_h_dfs = pd.read_html(str(base_h_table), decimal=",", thousands=" ")
                        base_h_df = base_h_dfs[0]
                        
                        # Rename columns to match your desired output
                        base_h_df.columns = ['Czas', 'Kurs [PLN/MWh]', 'Wolumen [MWh]']
                        
                        # Insert date column at the beginning
                        base_h_df.insert(0, 'Data', extracted_date)
                        
                        base_h_df.to_csv(base_h_filepath, index=False, encoding='utf-8-sig')
                        print(f"Base_h data saved successfully to: {base_h_filepath}")
                else:
                    print("No table found with id 'footable_kontrakty_godzinowe'")
            else:
                print(f"Failed to retrieve Base_h page. Status code: {base_h_response.status_code}")
        else:
            print("No Base_h link found")
        
        # Processing the table with TGE Base daily prices
        if tge_base_D_table is not None:
            print(f"Processing Base_D table...")
            
            # Create the directory path for Base_D
            base_D_path = os.path.join(parent_dir, third_directory, year, month)
            os.makedirs(base_D_path, exist_ok=True)
            
            # Create the filename
            base_D_filename = f"TGE_base_D_{year}-{month}-{day}.csv"
            base_D_filepath = os.path.join(base_D_path, base_D_filename)
            
            if os.path.exists(base_D_filepath):
                print(f"File already exists, skipping: {base_D_filepath}")
            else:
                # Use pandas to read the table
                base_D_dfs = pd.read_html(str(tge_base_D_table), decimal=",", thousands=" ")
                base_D_df = base_D_dfs[0]
                
                # Insert date column at the beginning
                base_D_df.insert(0, 'Data', extracted_date)
                
                base_D_df.to_csv(base_D_filepath, index=False, encoding='utf-8-sig')
                print(f"Base_D data saved successfully to: {base_D_filepath}")
        else:
            print("No table found with id 'footable_indeksy_0'")

    else:
        print(f"Failed to retrieve data. Status code: {fixing_response.status_code}")

#url = "https://tge.pl/energia-elektryczna-rdn?dateShow=01-12-2025&dateAction=prev"
#web_scrapping_data_from_tge(url)

for i in range(1,16):
    if i<10:
        url = f"https://tge.pl/energia-elektryczna-rdn?dateShow=0{i}-12-2025&dateAction=next"
    else:
        url = f"https://tge.pl/energia-elektryczna-rdn?dateShow={i}-12-2025&dateAction=next"    
    web_scrapping_data_from_tge(url)