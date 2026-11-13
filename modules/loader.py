import os
from typing import List
from langchain_core.documents import Document

import pandas as pd
import pypdf
import docx
import requests
from bs4 import BeautifulSoup


def text_to_doc(text: str, source: str = "inline") -> Document:
    return Document(page_content=text, metadata={"source": source})


def load_txt(path: str) -> List[Document]:
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()
    return [text_to_doc(text, source=os.path.abspath(path))]


def load_pdf(path: str) -> List[Document]:
    reader = pypdf.PdfReader(path)
    docs = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        docs.append(text_to_doc(text, source=f"{os.path.abspath(path)}: page: {i + 1}"))
    return docs


def load_docx(path: str) -> List[Document]:
    doc = docx.Document(path)
    paragraphs = [p.text for p in doc.paragraphs if p.text and p.text.strip()]
    text = "\n\n".join(paragraphs)
    return [text_to_doc(text, source=os.path.abspath(path))]


def load_url(url: str) -> List[Document]:
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    elements = soup.find_all(["p", "h1", "h2", "h3", "li"])
    text = "\n\n".join([e.get_text(separator=" ", strip=True) for e in elements if e.get_text(strip=True)])

    return [text_to_doc(text, source=url)]


def load_excel(path: str) -> List[Document]:
    if not os.path.exists(path):
        raise FileNotFoundError(path)

    docs = []
    excel_file = pd.ExcelFile(path)
    absolute_path = os.path.abspath(path)

    for sheet_name in excel_file.sheet_names:
        df = pd.read_excel(
            excel_file,
            sheet_name=sheet_name
        ).fillna("")

        for row_index, row in df.iterrows():
            row_text = "\n".join(
                f"{column}: {value}"
                for column, value in row.items()
                if str(value).strip()
            )

            if not row_text.strip():
                continue

            docs.append(
                Document(
                    page_content=row_text,
                    metadata={
                        "source": absolute_path,
                        "file_type": "excel",
                        "sheet_name": str(sheet_name),
                        "row_number": int(row_index) + 2
                    }
                )
            )

    return docs
def load_csv(path: str) -> List[Document]:
    if not os.path.exists(path):
        raise FileNotFoundError(path)

    df = pd.read_csv(path, encoding="utf-8-sig").fillna("")
    docs = []
    absolute_path = os.path.abspath(path)

    for row_index, row in df.iterrows():
        row_text = "\n".join(
            f"{column}: {value}"
            for column, value in row.items()
            if str(value).strip()
        )

        if not row_text.strip():
            continue

        docs.append(
            Document(
                page_content=row_text,
                metadata={
                    "source": absolute_path,
                    "file_type": "csv",
                    "row_number": int(row_index) + 2
                }
            )
        )

    return docs


def load_document(path_or_url: str) -> List[Document]:
    if path_or_url.startswith(("http://", "https://")):
        return load_url(path_or_url)

    if not os.path.exists(path_or_url):
        raise FileNotFoundError(
            f"File not found at: {path_or_url}"
        )

    ext = os.path.splitext(path_or_url)[1].lower()

    if ext in [".txt", ".md"]:
        return load_txt(path_or_url)

    elif ext == ".pdf":
        return load_pdf(path_or_url)

    elif ext == ".docx":
        return load_docx(path_or_url)

    elif ext in [".xlsx", ".xls"]:
        return load_excel(path_or_url)

    elif ext == ".csv":
        return load_csv(path_or_url)

    else:
        raise ValueError(
            f"Unsupported file type: {ext}"
        )


