import PyPDF2
import os

pdf_path = r"c:\xampp\htdocs\VM Monitoring\report_storage_usage-1.pdf"

if os.path.exists(pdf_path):
    try:
        with open(pdf_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            text = ""
            for page in reader.pages:
                text += page.extract_text()
            print("--- PDF CONTENT START ---")
            print(text)
            print("--- PDF CONTENT END ---")
    except Exception as e:
        print(f"Error reading PDF: {e}")
else:
    print(f"PDF not found at {pdf_path}")
