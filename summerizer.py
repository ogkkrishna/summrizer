import re
import sys
from collections import Counter

import requests
from bs4 import BeautifulSoup

STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "then", "of", "to", "in", "on", "for",
    "with", "at", "by", "from", "is", "are", "was", "were", "be", "been", "it", "its",
    "this", "that", "these", "those", "as", "we", "you", "your", "our", "they", "their",
    "i", "he", "she", "his", "her", "not", "no", "can", "will", "have", "has", "had",
    "do", "does", "about", "more", "all", "any", "so", "than", "also", "into", "up",
}


def clean_url(raw):
    raw = raw.strip()
    if not raw.startswith(("http://", "https://")):
        raw = "https://" + raw
    return raw


def fetch_page(url):
    headers = {"User-Agent": "Mozilla/5.0 (compatible; SiteSummarizer/1.0)"}
    response = requests.get(url, headers=headers, timeout=15)
    response.raise_for_status()
    return response.text


def extract_content(html):
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "form"]):
        tag.decompose()

    title = soup.title.get_text(strip=True) if soup.title else "No title"

    description = ""
    meta = soup.find("meta", attrs={"name": "description"})
    if meta and meta.get("content"):
        description = meta["content"].strip()

    paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all("p")]
    paragraphs = [p for p in paragraphs if len(p.split()) > 6]

    return title, description, " ".join(paragraphs)


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [s.strip() for s in parts if len(s.split()) > 5]


def summarize(text, count=5):
    sentences = split_sentences(text)
    if len(sentences) <= count:
        return sentences

    words = re.findall(r"[a-zA-Z]{3,}", text.lower())
    freq = Counter(w for w in words if w not in STOPWORDS)

    scored = []
    for index, sentence in enumerate(sentences):
        tokens = re.findall(r"[a-zA-Z]{3,}", sentence.lower())
        if not tokens:
            continue
        score = sum(freq[t] for t in tokens) / len(tokens)
        scored.append((score, index, sentence))

    top = sorted(scored, reverse=True)[:count]
    top.sort(key=lambda item: item[1])
    return [s for _, _, s in top]


def main():
    if len(sys.argv) > 1:
        site = sys.argv[1]
    else:
        site = input("Enter a website (e.g. example.com): ")

    url = clean_url(site)

    try:
        html = fetch_page(url)
    except requests.exceptions.RequestException as error:
        print(f"Couldn't open {url}: {error}")
        return

    title, description, body = extract_content(html)

    print(f"\nSite: {url}")
    print(f"Title: {title}")
    if description:
        print(f"Description: {description}")

    if not body:
        print("\nNot enough readable text on this page to summarize.")
        return

    print("\nSummary:")
    for line in summarize(body):
        print(f"- {line}")


if __name__ == "__main__":
    main()
