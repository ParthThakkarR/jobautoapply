"""Fix: Parse the existing resume PDF and store the text in the database."""
import asyncio
import sqlite3
from pathlib import Path

async def main():
    # 1. Extract text from the PDF
    from PyPDF2 import PdfReader
    pdf_path = Path(r'd:\ApplyPilot\backend\data\resumes\Parth_Thakkar_aiml.pdf')
    reader = PdfReader(str(pdf_path))
    pages = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            pages.append(text)
    resume_text = "\n\n".join(pages)
    
    print(f"Extracted {len(resume_text)} characters from PDF")
    print("=" * 60)
    print(resume_text[:2000])
    print("=" * 60)
    
    # 2. Update the database
    conn = sqlite3.connect(r'd:\ApplyPilot\backend\data\placementflow.db')
    conn.execute(
        "UPDATE students SET resume_text = ?, resume_path = ? WHERE id = ?",
        (resume_text, str(pdf_path), "84d347ac-0721-433d-835a-1314b1e8f31f")
    )
    conn.commit()
    
    # Verify
    cur = conn.cursor()
    cur.execute("SELECT length(resume_text), resume_path FROM students WHERE id = '84d347ac-0721-433d-835a-1314b1e8f31f'")
    row = cur.fetchone()
    print(f"\nDB updated: resume_text length = {row[0]}, resume_path = {row[1]}")
    conn.close()

asyncio.run(main())
