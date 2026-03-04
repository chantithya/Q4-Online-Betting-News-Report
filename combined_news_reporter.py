from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
import base64
import os
import pickle
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
import mimetypes
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time
import datetime
import pandas as pd

# FREE AI SUMMARIZER (HUGGINGFACE)
from transformers import pipeline

# Gmail API scope
SCOPES = ['https://www.googleapis.com/auth/gmail.send']

import requests

TELEGRAM_TOKEN = "8500425049:AAFPF4iTdEHuGmcLwC_Q37Cq_lWJC7yDpyA"
TELEGRAM_CHAT_ID = -5016818700   # <-- replace with your group chat ID

def shorten_url(long_url):
    try:
        api = "https://is.gd/create.php"
        params = {"format": "simple", "url": long_url}
        response = requests.get(api, params=params)
        return response.text.strip()
    except:
        return long_url  # fallback if API fails


def send_telegram_message(message: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    params = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message
    }
    try:
        requests.get(url, params=params)
        print("📨 Telegram message sent.")
    except Exception as e:
        print(f"❌ Telegram error: {e}")

# ============================================================
#              ✅ FREE AI SUMMARIZER (NO API KEY)
# ============================================================
def get_country_flag(country):
    flags = {
        "Cambodia": "🇰🇭",
        "Vietnam": "🇻🇳",
        "Thailand": "🇹🇭",
        "Philippines": "🇵🇭",
        "Malaysia": "🇲🇾",
        "Singapore": "🇸🇬",
        "Indonesia": "🇮🇩",
        "China": "🇨🇳",
        "Japan": "🇯🇵",
        "South Korea": "🇰🇷",
        "India": "🇮🇳",
        "United States": "🇺🇸",
        "United Kingdom": "🇬🇧"
    }
    return flags.get(country, "🌍")


class AISummarizer:
    def __init__(self):
        print("🤖 Loading free offline AI summarizer model...")
        try:
            # self.summarizer = pipeline("summarization", model="facebook/bart-large-cnn")
            # self.summarizer = pipeline("text2text-generation", model="facebook/bart-large-cnn")
            # self.summarizer = pipeline("text2text-generation", model="sshleifer/distilbart-cnn-12-6")
            self.summarizer = pipeline("text-generation",model="sshleifer/distilbart-cnn-12-6")
            print("✅ AI summarizer ready!")
        except Exception as e:
            print(f"❌ Failed to load summarizer: {e}")
            self.summarizer = None

    def summarize(self, title, link, publisher, country):
        if self.summarizer is None:
            return "⚠️ (AI unavailable — summarizer load failed)"

        full_text = f"{title}. Publisher: {publisher}. Country: {country}."

        try:
            # result = self.summarizer(full_text, max_length=80, min_length=25, do_sample=False)
            # summary = result[0]["summary_text"]

            result = self.summarizer(full_text, max_length=80, min_length=25, do_sample=False)
            summary = result[0]["generated_text"]

            today = datetime.datetime.now().strftime("%b %d, %Y")

            # ---- SHORT URL ----
            short_link = shorten_url(link)
            flag = get_country_flag(country)

            # ---- Telegram Message (NO markdown errors) ----
            telegram_text = (
                f"📰 AI NEWS Summary ({today})\n"
                f"📖 Headline: {title}\n\n"
                f"📍 From: {publisher} | {country} {flag} \n\n"
                f"📋 Key Points:\n{summary}\n\n"
                f"🔗 Full Article: {short_link}"
            )

            send_telegram_message(telegram_text)

            return summary

        except Exception as e:
            return f"⚠️ AI summarization failed: {e}"

# ============================================================
#                    NEWS SCRAPER
# ============================================================
class NewsScraper:
    def __init__(self):
        self.countries = ["Cambodia", "Vietnam", "Thailand", "Philippines"]
        self.all_results = []
        self.summarizer = AISummarizer()

    def setup_driver(self):
        print("🚀 Setting up Chrome WebDriver...")
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")

        service = Service(ChromeDriverManager().install())
        return webdriver.Chrome(service=service, options=chrome_options)

    def scrape_news(self):
        driver = self.setup_driver()

        try:
            for country in self.countries:
                print(f"\n🔍 Scraping news for {country}...")

                url = f"https://news.google.com/search?q=online%20betting%20country%3A%20{country}%20when%3A1d&hl=en-US&gl=US&ceid=US%3Aen"
                driver.get(url)
                time.sleep(3)

                # articles = driver.find_elements(By.TAG_NAME, "article")
                articles = driver.find_elements(By.CSS_SELECTOR, "c-wiz.PO9Zff.Ccj79.kUVvS")
                
                count = 0
 
                for article in articles:
                    try:
                        publisher = article.find_element(By.CSS_SELECTOR, "div.vr1PYe").text
                        title_el = article.find_element(By.CSS_SELECTOR, "a.JtKRv")
                        title = title_el.text
                        link = title_el.get_attribute("href")
                        time_el = article.find_element(By.CSS_SELECTOR, "time.hvbAAd")
                        published = time_el.text.strip()

                        # AI summary (FREE)
                        ai_summary = self.summarizer.summarize(title, link, publisher, country)

                        self.all_results.append({
                            "Date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "Country": country,
                            "Title": title,
                            "Link": link,
                            "Publisher": publisher,
                            "Published Time": published
                        })
                        count += 1

                    except:
                        continue

                print(f"✅ Found {count} articles.")

        except Exception as e:
            print(f"❌ Scrape error: {e}")
        finally:
            driver.quit()

    def process_and_save_data(self):
        if not self.all_results:
            print("❌ No results found.")
            return None

        df = pd.DataFrame(self.all_results)
        csv_path = "online_betting_news_sorted.csv"
        df.to_csv(csv_path, index=False, encoding="utf-8")

        print(f"📁 Saved: {csv_path}")
        return csv_path
    

    def save_country_txt_files(self):
        if not self.all_results:
            print("❌ No news to save.")
            return

        base_dir = "notebooklm_upload"
        os.makedirs(base_dir, exist_ok=True)

        today = datetime.datetime.now().strftime("%Y-%m-%d")
        df = pd.DataFrame(self.all_results)

        for country, group in df.groupby("Country"):
            country_dir = os.path.join(base_dir, country.lower())
            os.makedirs(country_dir, exist_ok=True)

            file_path = os.path.join(
                country_dir,
                f"{country.lower()}_{today}.txt"
            )

            with open(file_path, "w", encoding="utf-8") as f:
                flag = get_country_flag(country)
                f.write(f"{flag} {country.upper()} – DAILY ONLINE BETTING NEWS\n")
                f.write(f"Date: {today}\n")
                f.write("=" * 60 + "\n\n")

                for i, (_, row) in enumerate(group.iterrows(), 1):
                    f.write(f"{i}. {row['Title']}\n")
                    f.write(f"   Publisher: {row['Publisher']}\n")
                    f.write(f"   Published: {row['Published Time']}\n")
                    f.write(f"   Link: {row['Link']}\n\n")


            print(f"📘 NotebookLM file ready → {file_path}")



# ============================================================
#                    GMAIL AUTOMATION
# ============================================================
class GmailAutomator:
    def __init__(self, credentials_file='client_secret.json', token_file='token.pickle'):
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.service = None
        self.creds = None

    def authenticate(self):
        print("🔐 Authenticating Gmail...")

        if not os.path.exists(self.credentials_file):
            print("❌ Missing client_secret.json")
            return False

        if os.path.exists(self.token_file):
            with open(self.token_file, 'rb') as token:
                self.creds = pickle.load(token)

        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                self.creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(self.credentials_file, SCOPES)
                self.creds = flow.run_local_server(port=0)

            with open(self.token_file, 'wb') as token:
                pickle.dump(self.creds, token)

        self.service = build('gmail', 'v1', credentials=self.creds)
        return True

    def create_message(self, to, subject, body, attachments=None):
        message = MIMEMultipart()
        message['to'] = to
        message['subject'] = subject
        message.attach(MIMEText(body, 'plain'))

        if attachments:
            for file in attachments:
                ctype, enc = mimetypes.guess_type(file)
                if ctype is None or enc is not None:
                    ctype = 'application/octet-stream'
                maintype, subtype = ctype.split('/', 1)

                with open(file, 'rb') as f:
                    mime = MIMEBase(maintype, subtype)
                    mime.set_payload(f.read())
                    encoders.encode_base64(mime)
                    mime.add_header('Content-Disposition', f'attachment; filename={os.path.basename(file)}')
                    message.attach(mime)

        return message

    def send_email(self, to, subject, body, attachments=None):
        if not self.service:
            print("❌ Gmail not authenticated.")
            return None

        raw = base64.urlsafe_b64encode(
            self.create_message(to, subject, body, attachments).as_bytes()
        ).decode()

        sent = self.service.users().messages().send(userId='me', body={'raw': raw}).execute()
        print(f"📧 Email sent! ID: {sent['id']}")
        return sent


# ============================================================
#                            MAIN
# ============================================================
def main():
    print("\n🚀 Starting Automated News System...")

    scraper = NewsScraper()
    scraper.scrape_news()
    scraper.save_country_txt_files()
    csv_file = scraper.process_and_save_data()

    if not csv_file:
        return

    gmail = GmailAutomator()

    if gmail.authenticate():
        total = len(pd.read_csv(csv_file))
        today = datetime.datetime.now().strftime("%b %d, %Y")

        gmail.send_email(
            to="eden@agtoday.xyz",
            subject=f"Online Betting News Report ({today})",
            body=f"""
Dear Eden,

Please find attached the latest online betting news report for Southeast Asian countries.

📌 Total Articles: {total}
📌 Countries: Cambodia, Vietnam, Thailand, Philippines
📌 Date Generated: {today}

📈 CONTENTS:
• Sorted and analyzed betting news data
• Latest trends and insights from each country
• Curated information from various news sources
• Resource Example (Cambodia): Google News search query: online betting country: cambodia when:1d

The attached CSV file contains all the detailed information with article titles, publishers, and publication times.

Best regards,
Sya
""",
            attachments=[csv_file]
        )


if __name__ == '__main__':
    main()


# .\Scripts\activate