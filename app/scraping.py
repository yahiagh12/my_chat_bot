import requests
from bs4 import BeautifulSoup

def scrape_articles(urls):
    """Scrape des articles liés aux voitures et à la mécanique depuis plusieurs sites."""
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"}  
    all_articles = []
    
    for url in urls:
        response = requests.get(url, headers=headers)
        
        if response.status_code != 200:
            print(f"Erreur {response.status_code} lors de l'accès à {url}")
            continue
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        for article in soup.find_all('article'):
            title = article.find('h2') or article.find('h3')
            link = article.find('a', href=True)
            excerpt = article.find('p')  
            date = article.find('time') 
            image = article.find('img', src=True) 
            tags = article.find_all('a', class_='tag')  
            
           
            if title and link:
                all_articles.append({
                    "title": title.get_text(strip=True),
                    "url": link['href'],
                    "excerpt": excerpt.get_text(strip=True) if excerpt else "",
                    "date": date['datetime'] if date else "Date non trouvée",
                    "image_url": image['src'] if image else "Aucune image",
                    "tags": [tag.get_text(strip=True) for tag in tags] if tags else [],
                })
    
    return all_articles


target_urls = [
    "https://www.caradisiac.com/",
    "https://www.autoplus.fr/",
    "https://www.largus.fr/",
    "https://www.motor1.com/",
    "https://www.autocar.co.uk/",
    "https://www.autobahnautomobiles.com/",  
    "https://www.mecanique-auto.com/",  
]

scraped_data = scrape_articles(target_urls)

for article in scraped_data:
    print(f"Titre: {article['title']}")
    print(f"URL: {article['url']}")
    print(f"Résumé: {article['excerpt']}")
    print(f"Date: {article['date']}")
    print(f"Image: {article['image_url']}")
    print(f"Tags: {', '.join(article['tags']) if article['tags'] else 'Aucun tag'}")
    print("-" * 40)
