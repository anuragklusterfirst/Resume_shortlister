
# import os
# import pdfplumber
# import docx
# import textract


# def extract_text_from_pdf(pdf_path):
#     text = ""
#     with pdfplumber.open(pdf_path) as pdf:
#         for page in pdf.pages:
#             page_text = page.extract_text()
#             if page_text:
#                 text += page_text + "\n"
#     return text


# def extract_text_from_docx(docx_path):
#     doc = docx.Document(docx_path)
#     return "\n".join([para.text for para in doc.paragraphs])


# def get_resume_text(file_path):
#     if file_path.lower().endswith(".pdf"):
#         return extract_text_from_pdf(file_path)
#     elif file_path.lower().endswith(".docx"):
#         return extract_text_from_docx(file_path)
#     else:
#         raise ValueError("Unsupported file format. Only PDF and DOCX are supported.")


import os
import pdfplumber
import docx

def extract_text_from_pdf(pdf_path):
    text = ""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception:
        pass  # Silent fail
    return text

def extract_text_from_docx(docx_path):
    try:
        doc = docx.Document(docx_path)
        return "\n".join([para.text for para in doc.paragraphs])
    except Exception:
        return ""

def extract_text_from_doc(doc_path):
    try:
        import mammoth
        with open(doc_path, "rb") as f:
            result = mammoth.convert_to_markdown(f)
            return result.value
    except ImportError:
        return "[ERROR] mammoth not installed. Please convert .doc to .docx."
    except Exception:
        return ""

def get_resume_text(file_path):
    file_path = file_path.lower()
    if file_path.endswith(".pdf"):
        return extract_text_from_pdf(file_path)
    elif file_path.endswith(".docx"):
        return extract_text_from_docx(file_path)
    elif file_path.endswith(".doc"):
        return extract_text_from_doc(file_path)
    else:
        return "[ERROR] Unsupported file format. Only PDF, DOCX, and DOC are supported."
