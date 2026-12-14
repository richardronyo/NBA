import requests
import pandas as pd
import time

from datetime import date
from io import StringIO
from bs4 import BeautifulSoup

URL = 'https://www.espn.com/nba/salaries'
session = requests.Session()
session.headers.update({'User-Agent': 'Mozilla/5.0'})

def fetch(url, retries = 4):
    for attempt in range(retries):
        try:
            r = session.get(url, timeout = 15)
            r.raise_for_status()
            time.sleep(1)
            return r.text
        except requets.exceptions.RequestException as e:
            wait = 2 ** attempt * 2
            print(f"{url} failed {type(e).__name__}, retrying in {wait} s")
            time.sleep(wait)
        raise RuntimeError(f"Giving up on {url}")
            
def season_urls(URL: str) -> list[str]:
    '''
    This function gets the URLS for all of the seasons where NBA salary data is available. The default URL is the URL regarding the latest season, so 2027 for example.

    The first value in our list is the same as the value stored in the variable URL
    '''

    HTML = requests.get(URL, headers = {'User-Agent': 'Mozilla/5.0'}).text
    soup = BeautifulSoup(HTML, 'html.parser')
    options = soup.select('form.js-goto select option')
   
    
    raw_urls = ['https:' + option['value'] for option in options]
    urls = raw_urls[1:] 

    #Getting the correct year for the first value of the URL list. The value returned is the same as the overarching URL variable.
    #This URL does not cooperate well with the rest of the web scraping code

    year = date.today().year
    if year == int(urls[1].split('/')[-1]):
        year += 1

    urls[0] += f'/_/year/{year}'
    return urls

def get_pages(URL: str) -> int:
    '''
    This function returns the number of pages of NBA salary data for the season held in the inputted URL
    '''
    HTML = requests.get(URL, headers = {'User-Agent': 'Mozilla/5.0'}).text
    soup = BeautifulSoup(HTML, 'html.parser')
    text = soup.select_one('div.page-numbers').text

    #The value stored in the page-numbers div is '1 of 13' for example. So we want to split this string and get the last value for the total number of pages
    pages = int(text.split(' of ')[-1])

    return pages

def get_salary_df(URL: str) -> pd.DataFrame:
    '''
    This function gets all of the NBA salary data for the season at the inputted URL. It returns a Pandas DataFrame of the data

    The inputted URL must be the first page of NBA salaries for the given year. For example:
        
        'https://www.espn.com/nba/salaries/_/year/<year_value>'
        
    '''
    HTML = requests.get(URL, headers = {'User-Agent': 'Mozilla/5.0'}).text    
    pages = get_pages(URL)
    page_dfs = []
    
    for i in range(1, pages + 1):
        page_url = f'{URL}/page/{i}'
        page_html = fetch(page_url)
        raw_df = pd.read_html(StringIO(page_html), header = 0)[0]
       
        #When since this is going page by page, the first row of the tables found on pages 2- is the same as the header, but it's stored as an actual row
        #These headers will have a salary value of SALARY
        raw_df = raw_df[raw_df['SALARY'] != 'SALARY']
        
        #Getting rid of the RK column which represents salary rank
        raw_df = raw_df.drop(columns = ['RK'])

        #The NAME column stores information as 'Stephen Curry, G.' This is creating 2 columns, NAME and POSITION instead.
        raw_df[['NAME', 'POSITION']] = raw_df['NAME'].str.extract(r'^(.*?)(?:,\s*(\w+))?$')

        
        #The SALARY column stores information as a string '$1,421,321' instead of the int 1421321. This converts it into an int
        raw_df['SALARY'] = raw_df['SALARY'].str.replace(r'[$,]', '', regex = True).astype(int)
        
        page_dfs.append(raw_df)
        

    return pd.concat(page_dfs)

def all_time_dfs(season_urls: str) -> None:
    '''
    This function saves all of the NBA salary data by season into CSV files in a folder called data
    '''
     
    for url in season_urls:
       year = int(url.split('/')[-1])
       print(f"Getting salary data for {year - 1} - {year} NBA Season!")
       df = get_salary_df(url)
       df.to_csv(f'data/salary_{year}.csv', index = False)
       print('\tComplete')

    return 

if __name__ == '__main__':
    HTML = requests.get(URL, headers = {'User-Agent': 'Mozilla/5.0'}).text
    ''' 
    df = pd.read_html(StringIO(HTML), header = 0)[0]
    df = df.drop(columns = ['RK'])

    print(df)
    '''
    
    print(all_time_dfs(season_urls(URL)))
