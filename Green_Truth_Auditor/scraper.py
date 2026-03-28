import requests
from bs4 import BeautifulSoup

def scrape_text(url):
    try:
        html = requests.get(url).text
        soup = BeautifulSoup(html, "html.parser")
        return soup.get_text()
    except:
        return ""