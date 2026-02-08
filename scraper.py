import os
import time
import hashlib
import tempfile
import urllib.parse
from collections import deque

import requests
from bs4 import BeautifulSoup
from tqdm import tqdm
from pypdf import PdfReader

from db import init_db, upsert_document, document_exist_same_hash

# Page racine du Manuel de gestion (point de départ du crawl)
BASE = "https://www.uqac.ca/mgestion/"
ALLOWED_NETLOCS = {"www.uqac.ca", "uqac.ca"}


# User-Agent : utile pour identifier le bot côté serveur
HEADERS = {"User-Agent": "UQAC-RAG-BOT/1.0"}
SLEEP_SEC = 0.7  # politesse delais


def norm(url: str) -> str:
    """
    Normalise une URL :
    - rend l'URL absolue (join avec BASE)
    - supprime les fragments (#...)
    """
    url = urllib.parse.urljoin(BASE, url)
    p = urllib.parse.urlparse(url)
    return urllib.parse.urlunparse((p.scheme, p.netloc, p.path, p.params, p.query, ""))


def is_allowed_html(url: str) -> bool:
    """HTML : uniquement le manuel /mgestion/"""
    p = urllib.parse.urlparse(url)
    return p.netloc in ALLOWED_NETLOCS and p.path.startswith("/mgestion/")

def is_allowed_pdf(url: str) -> bool:
    """PDF : on autorise uniquement sur uqac.ca (certains PDF peuvent être hors /mgestion/)"""
    p = urllib.parse.urlparse(url)
    return p.netloc in ALLOWED_NETLOCS and is_pdf_url(url)


def is_pdf_url(url: str) -> bool:
    """Détecte un PDF par extension .pdf"""
    return url.lower().endswith(".pdf")


def sha256_text(txt: str) -> str:
    """Hash pour éviter de ré-enregistrer un document inchangé."""
    return hashlib.sha256(txt.encode("utf-8", errors="ignore")).hexdigest()


def extract_html_entry(html: bytes):
    """
    Extrait uniquement le contenu pertinent selon le cahier des charges :
    - <div class="entry-header"> : titre / en-tête
    - <div class="entry-content"> : contenu principal
    """
    soup = BeautifulSoup(html, "lxml")
    header = soup.select_one("div.entry-header")
    content = soup.select_one("div.entry-content")

    title = header.get_text(" ", strip=True) if header else ""
    body = content.get_text("\n", strip=True) if content else ""

    return title, body


def extract_pdf_text_from_bytes(pdf_bytes: bytes):
    """
    Télécharge temporairement le PDF (tempfile) puis extrait le texte page par page.
    Retour : liste [(page_no, texte), ...]
    """
    # Valide que le contenu est un vrai PDF (commence par %PDF)
    if not pdf_bytes.startswith(b"%PDF"):
        return []
    
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(pdf_bytes)
        tmp.flush()
        tmp_path = tmp.name
    
    try:
        reader = PdfReader(tmp_path)
        pages_text = []

        for i, page in enumerate(reader.pages):
            t = page.extract_text() or ""
            if t.strip():
                pages_text.append((i, t))

        return pages_text
    finally:
        os.unlink(tmp_path)


def get_links_from_html(html: bytes, current_url: str):
    """
    Récupère les liens <a href="..."> d'une page HTML.
    On normalise les URLs et on filtre sur:
    - uqac.ca/mgestion/...
    - ou PDFs (.pdf)
    """
    soup = BeautifulSoup(html, "lxml")

    for a in soup.select("a[href]"):
        href = a.get("href")
        if not href:
            continue

        # Ignorer les liens non-web
        if href.startswith(("mailto:", "tel:", "javascript:")):
            continue

        u = norm(urllib.parse.urljoin(current_url, href))

        if is_allowed_html(u) or is_allowed_pdf(u):
            yield u



def crawl_and_store(start_url=BASE, max_urls=600):
    """
    Crawl BFS à partir de start_url, extrait HTML/PDF, et persiste dans SQLite.
    - HTML: stocke title + body (entry-header / entry-content)
    - PDF: extrait texte via tempfile puis stocke le texte concaténé
    """
    init_db()

    queue = deque([norm(start_url)])
    seen = set()
    stored = 0

    while queue and len(seen) < max_urls:
        url = queue.popleft()
        if url in seen:
            continue
        seen.add(url)

        try:
            r = requests.get(url, headers=HEADERS, timeout=30)
            if r.status_code != 200:
                continue

            # Header correct : "Content-Type"
            ctype = (r.headers.get("Content-Type") or "").lower()

            # Détection PDF correcte
            is_pdf = is_pdf_url(url) or ("application/pdf" in ctype)

            if is_pdf:
                pages = extract_pdf_text_from_bytes(r.content)
                full_text = "\n\n".join(f"[page {p}] {t}" for p, t in pages).strip()

                if not full_text:
                    continue

                h = sha256_text(full_text)
                if not document_exist_same_hash(url, h):
                    # Persist PDF (doc_type="pdf", title=None)
                    upsert_document(url, "pdf", None, full_text, h)
                    stored += 1

            else:
                title, body = extract_html_entry(r.content)

                # Enqueue des liens from the current page
                for link in get_links_from_html(r.content, url):
                    if link not in seen:
                        queue.append(link)

                # If the page has relevant content, store it
                if body.strip():
                    h = sha256_text(title + "\n" + body)
                    if not document_exist_same_hash(url, h):
                        upsert_document(url, "html", title, body, h)
                        stored += 1

            time.sleep(SLEEP_SEC)

        except Exception as e:
            print(f"[WARN] {url} -> {e}")
            continue


    print(f"Documents stockés/MAJ : {stored} | URLs vues : {len(seen)}")

def main():
    crawl_and_store()

if __name__ == "__main__":
    main()

