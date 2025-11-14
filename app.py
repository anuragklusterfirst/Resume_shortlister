
# import os
# import re
# import io
# import json
# import zipfile
# import shutil
# import asyncio
# from dotenv import load_dotenv
# from fastapi import FastAPI, UploadFile, File, Form, Request, HTTPException
# from fastapi.responses import JSONResponse, HTMLResponse, StreamingResponse
# from fastapi.staticfiles import StaticFiles
# from fastapi.templating import Jinja2Templates
# from concurrent.futures import ThreadPoolExecutor, as_completed

# # Load environment variables as early as possible
# load_dotenv()

# from utils import get_resume_text
# from resume_parser import score_resume_with_jd  # imports after load_dotenv to load API key properly

# app = FastAPI()

# # Create folders for uploads and temp
# UPLOAD_FOLDER = "resumes"
# os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# # Templates and static directories
# templates = Jinja2Templates(directory="templates")
# app.mount("/static", StaticFiles(directory="static"), name="static")

# _resume_cache = {}
# MAX_WORKERS = min(32, (os.cpu_count() or 4) * 2)


# def normalize_candidate(fname, fpath, result_json):
#     try:
#         match = re.search(r'({[\s\S]*?})', result_json) or re.search(r'(\[[\s\S]*?\])', result_json)
#         if not match:
#             return None
#         json_block = match.group(1)
#         json_block = json_block.replace("'", '"')
#         json_block = re.sub(r',\s*([}\]])', r'\1', json_block)
#         result = json.loads(json_block)
#         norm = {}
#         norm['name'] = str(result.get('name', 'N/A')).strip()
#         norm['score'] = int(result.get('score', 0))
#         rfs = result.get('reason_for_selection', [])
#         if isinstance(rfs, str):
#             rfs = [rfs]
#         blacklist = {"hard-working", "hardworking", "dedicated", "team player", "good communication skills"}
#         cleaned_reasons = [r.strip() for r in rfs if r and not any(b in r.lower() for b in blacklist)]
#         if not cleaned_reasons:
#             cleaned_reasons = ["Not Found"]
#         norm['reason_for_selection'] = cleaned_reasons
#         norm['file_name'] = fname
#         with open(fpath, "rb") as f:
#             norm['file_data'] = f.read()
#         return norm
#     except Exception:
#         return None


# # def process_single_resume(fname, fpath, jd_text):
# #     if fpath in _resume_cache:
# #         resume_text = _resume_cache[fpath]
# #     else:
# #         resume_text = get_resume_text(fpath)
# #         _resume_cache[fpath] = resume_text
# #     try:
# #         result_json = score_resume_with_jd(resume_text, jd_text)
# #         if not result_json or not result_json.strip():
# #             return None
# #         return normalize_candidate(fname, fpath, result_json)
# #     except Exception:
# #         return None
# _resume_cache = {}  # { (fpath, jd_text_hash): resume_text }

# import hashlib

# def process_single_resume(fname, fpath, jd_text):
#     jd_hash = hashlib.md5(jd_text.encode()).hexdigest()
#     cache_key = (fpath, jd_hash)

#     if cache_key in _resume_cache:
#         resume_text = _resume_cache[cache_key]
#     else:
#         resume_text = get_resume_text(fpath)
#         _resume_cache[cache_key] = resume_text

#     try:
#         result_json = score_resume_with_jd(resume_text, jd_text)
#         if not result_json or not result_json.strip():
#             return None
#         return normalize_candidate(fname, fpath, result_json)
#     except Exception as e:
#         print(f"Error processing {fname}: {e}")
#         return None



# @app.get("/", response_class=HTMLResponse)
# async def home(request: Request):
#     return templates.TemplateResponse("index.html", {"request": request})


# @app.post("/upload-resumes/")
# async def upload_resumes(files: list[UploadFile] = File(...)):
#     saved_files = []
#     for file in files:
#         if file.filename.endswith((".pdf", ".docx",".doc")):
#             dest_path = os.path.join(UPLOAD_FOLDER, file.filename)
#             if not os.path.exists(dest_path):
#                 with open(dest_path, "wb") as f:
#                     shutil.copyfileobj(file.file, f)
#             saved_files.append({"name": file.filename, "path": dest_path})
#         else:
#             raise HTTPException(status_code=400, detail=f"Unsupported file type: {file.filename}")
#     return {"saved_files": saved_files}


# @app.post("/shortlist/")
# async def shortlist_candidates(jd_text: str = Form(...), number_of_candidates: int = Form(...), file_names: list[str] = Form(...)):
#     uploaded_files = []
#     for fname in file_names:
#         fpath = os.path.join(UPLOAD_FOLDER, fname)
#         if os.path.exists(fpath):
#             uploaded_files.append((fname, fpath))
#     results = []
#     seen_names = set()
#     with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
#         futures = {executor.submit(process_single_resume, fname, fpath, jd_text): fname for fname, fpath in uploaded_files}
#         for future in as_completed(futures):
#             candidate = future.result()
#             if candidate and candidate['name'].lower() not in seen_names:
#                 results.append(candidate)
#                 seen_names.add(candidate['name'].lower())
#     results = sorted(results, key=lambda x: x['score'], reverse=True)[:number_of_candidates]
#     response_results = []
#     for c in results:
#         cr = c.copy()
#         cr.pop('file_data', None)
#         response_results.append(cr)
#     return {"results": response_results}


# @app.get("/download-resume/{filename}")
# async def download_resume(filename: str):
#     fpath = os.path.join(UPLOAD_FOLDER, filename)
#     if not os.path.exists(fpath):
#         raise HTTPException(status_code=404, detail="Resume not found")
#     return StreamingResponse(open(fpath, "rb"), media_type="application/octet-stream", headers={"Content-Disposition": f"attachment; filename={filename}"})


# @app.post("/download-zip/")
# async def download_zip(file_names: list[str] = Form(...)):
#     zip_buffer = io.BytesIO()
#     with zipfile.ZipFile(zip_buffer, "w") as zipf:
#         for fname in file_names:
#             fpath = os.path.join(UPLOAD_FOLDER, fname)
#             if os.path.exists(fpath):
#                 with open(fpath, "rb") as f:
#                     zipf.writestr(fname, f.read())
#     zip_buffer.seek(0)
#     return StreamingResponse(zip_buffer, media_type="application/zip", headers={
#         "Content-Disposition": f"attachment; filename=shortlisted_resumes.zip"
#     })



# @app.post("/reset/")
# async def reset():
#     for f in os.listdir(UPLOAD_FOLDER):
#         os.remove(os.path.join(UPLOAD_FOLDER, f))
#     _resume_cache.clear()  # Clear cached resume text
#     return {"status": "reset successful"}



import os
import re
import io
import json
import zipfile
import shutil
import asyncio
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, Form, Request, HTTPException
from fastapi.responses import JSONResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib

# Load environment variables
load_dotenv()

from utils import get_resume_text
from resume_parser import score_resume_with_jd

app = FastAPI()

# Create folders for uploads and temp
UPLOAD_FOLDER = "resumes"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Templates and static directories
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

_resume_cache = {}
MAX_WORKERS = min(32, (os.cpu_count() or 4) * 2)


def normalize_candidate(fname, fpath, result_json):
    try:
        match = re.search(r'({[\s\S]*?})', result_json) or re.search(r'(\[[\s\S]*?\])', result_json)
        if not match:
            return None
        json_block = match.group(1)
        json_block = json_block.replace("'", '"')
        json_block = re.sub(r',\s*([}\]])', r'\1', json_block)
        result = json.loads(json_block)
        norm = {}
        norm['name'] = str(result.get('name', 'N/A')).strip()
        norm['score'] = int(result.get('score', 0))
        rfs = result.get('reason_for_selection', [])
        if isinstance(rfs, str):
            rfs = [rfs]
        blacklist = {"hard-working", "hardworking", "dedicated", "team player", "good communication skills"}
        cleaned_reasons = [r.strip() for r in rfs if r and not any(b in r.lower() for b in blacklist)]
        if not cleaned_reasons:
            cleaned_reasons = ["Not Found"]
        norm['reason_for_selection'] = cleaned_reasons
        norm['file_name'] = fname
        with open(fpath, "rb") as f:
            norm['file_data'] = f.read()
        return norm
    except Exception:
        return None


def process_single_resume(fname, fpath, jd_text):
    jd_hash = hashlib.md5(jd_text.encode()).hexdigest()
    cache_key = (fpath, jd_hash)

    if cache_key in _resume_cache:
        resume_text = _resume_cache[cache_key]
    else:
        resume_text = get_resume_text(fpath)
        _resume_cache[cache_key] = resume_text

    try:
        result_json = score_resume_with_jd(resume_text, jd_text)
        if not result_json or not result_json.strip():
            return None
        return normalize_candidate(fname, fpath, result_json)
    except Exception as e:
        print(f"Error processing {fname}: {e}")
        return None


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/upload-resumes/")
async def upload_resumes(files: list[UploadFile] = File(...)):
    saved_files = []
    for file in files:
        if file.filename.endswith((".pdf", ".docx", ".doc")):
            dest_path = os.path.join(UPLOAD_FOLDER, file.filename)
            if not os.path.exists(dest_path):
                with open(dest_path, "wb") as f:
                    shutil.copyfileobj(file.file, f)
            saved_files.append({"name": file.filename, "path": dest_path})
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported file type: {file.filename}")
    return {"saved_files": saved_files}


@app.post("/shortlist/")
async def shortlist_candidates(jd_text: str = Form(...), number_of_candidates: int = Form(...), file_names: list[str] = Form(...)):
    uploaded_files = []
    for fname in file_names:
        fpath = os.path.join(UPLOAD_FOLDER, fname)
        if os.path.exists(fpath):
            uploaded_files.append((fname, fpath))
    results = []
    seen_names = set()
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(process_single_resume, fname, fpath, jd_text): fname for fname, fpath in uploaded_files}
        for future in as_completed(futures):
            candidate = future.result()
            if candidate and candidate['name'].lower() not in seen_names:
                results.append(candidate)
                seen_names.add(candidate['name'].lower())
    results = sorted(results, key=lambda x: x['score'], reverse=True)[:number_of_candidates]
    response_results = []
    for c in results:
        cr = c.copy()
        cr.pop('file_data', None)
        response_results.append(cr)
    return {"results": response_results}


@app.get("/download-resume/{filename}")
async def download_resume(filename: str):
    fpath = os.path.join(UPLOAD_FOLDER, filename)
    if not os.path.exists(fpath):
        raise HTTPException(status_code=404, detail="Resume not found")
    return StreamingResponse(open(fpath, "rb"), media_type="application/octet-stream",
                             headers={"Content-Disposition": f"attachment; filename={filename}"})


@app.post("/download-zip/")
async def download_zip(file_names: list[str] = Form(...)):
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as zipf:
        for fname in file_names:
            fpath = os.path.join(UPLOAD_FOLDER, fname)
            if os.path.exists(fpath):
                with open(fpath, "rb") as f:
                    zipf.writestr(fname, f.read())
    zip_buffer.seek(0)
    return StreamingResponse(zip_buffer, media_type="application/zip", headers={
        "Content-Disposition": f"attachment; filename=shortlisted_resumes.zip"
    })


# NEW endpoint for frontend to download all shortlisted / uploaded resumes
@app.get("/download-all-shortlisted/")
async def download_all_shortlisted():
    all_files = [os.path.join(UPLOAD_FOLDER, f) for f in os.listdir(UPLOAD_FOLDER) if os.path.isfile(os.path.join(UPLOAD_FOLDER, f))]
    if not all_files:
        raise HTTPException(status_code=404, detail="No resumes found to download.")

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as zipf:
        for fpath in all_files:
            zipf.write(fpath, arcname=os.path.basename(fpath))
    zip_buffer.seek(0)
    return StreamingResponse(zip_buffer, media_type="application/zip",
                             headers={"Content-Disposition": "attachment; filename=all_shortlisted_resumes.zip"})


@app.post("/reset/")
async def reset():
    for f in os.listdir(UPLOAD_FOLDER):
        os.remove(os.path.join(UPLOAD_FOLDER, f))
    _resume_cache.clear()  # Clear cached resume text
    return {"status": "reset successful"}








# @app.post("/reset/")
# async def reset():
#     for f in os.listdir(UPLOAD_FOLDER):
#         os.remove(os.path.join(UPLOAD_FOLDER, f))
#     return {"status": "reset successful"}


# import os
# import re
# import io
# import json
# import zipfile
# import shutil
# from dotenv import load_dotenv
# from fastapi import FastAPI, UploadFile, File, Form, Request, HTTPException
# from fastapi.responses import JSONResponse, HTMLResponse, StreamingResponse
# from fastapi.staticfiles import StaticFiles
# from fastapi.templating import Jinja2Templates
# from concurrent.futures import ThreadPoolExecutor, as_completed

# from utils import get_resume_text
# from resume_parser import score_resume_with_jd

# # Load environment variables
# load_dotenv()

# app = FastAPI()

# UPLOAD_FOLDER = "resumes"
# os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# templates = Jinja2Templates(directory="templates")
# app.mount("/static", StaticFiles(directory="static"), name="static")

# # Cache keyed by (file_path, jd_text)
# _resume_cache = {}
# MAX_WORKERS = min(32, (os.cpu_count() or 4) * 2)


# def normalize_candidate(fname, fpath, result_json):
#     try:
#         match = re.search(r'({[\s\S]*?})', result_json) or re.search(r'(\[[\s\S]*?\])', result_json)
#         if not match:
#             return None
#         json_block = match.group(1)
#         json_block = json_block.replace("'", '"')
#         json_block = re.sub(r',\s*([}\]])', r'\1', json_block)
#         result = json.loads(json_block)
#         norm = {}
#         norm['name'] = str(result.get('name', 'N/A')).strip()
#         norm['score'] = int(result.get('score', 0))
#         rfs = result.get('reason_for_selection', [])
#         if isinstance(rfs, str):
#             rfs = [rfs]
#         blacklist = {"hard-working", "hardworking", "dedicated", "team player", "good communication skills"}
#         cleaned_reasons = [r.strip() for r in rfs if r and not any(b in r.lower() for b in blacklist)]
#         if not cleaned_reasons:
#             cleaned_reasons = ["Not Found"]
#         # Limit to max 3 concise reasons (4-10 words)
#         cleaned_reasons = cleaned_reasons[:3]
#         norm['reason_for_selection'] = cleaned_reasons
#         norm['file_name'] = fname
#         with open(fpath, "rb") as f:
#             norm['file_data'] = f.read()
#         return norm
#     except Exception:
#         return None


# def process_single_resume(fname, fpath, jd_text):
#     cache_key = (fpath, jd_text)
#     if cache_key in _resume_cache:
#         resume_text = _resume_cache[cache_key]['text']
#         result_json = _resume_cache[cache_key]['result']
#     else:
#         resume_text = get_resume_text(fpath)
#         result_json = score_resume_with_jd(resume_text, jd_text)
#         _resume_cache[cache_key] = {'text': resume_text, 'result': result_json}
#     if not result_json or not result_json.strip():
#         return None
#     return normalize_candidate(fname, fpath, result_json)


# @app.get("/", response_class=HTMLResponse)
# async def home(request: Request):
#     return templates.TemplateResponse("index.html", {"request": request})


# @app.post("/upload-resumes/")
# async def upload_resumes(files: list[UploadFile] = File(...)):
#     saved_files = []
#     for file in files:
#         if file.filename.endswith((".pdf", ".docx", ".doc")):
#             dest_path = os.path.join(UPLOAD_FOLDER, file.filename)
#             if not os.path.exists(dest_path):
#                 with open(dest_path, "wb") as f:
#                     shutil.copyfileobj(file.file, f)
#             saved_files.append({"name": file.filename, "path": dest_path})
#         else:
#             raise HTTPException(status_code=400, detail=f"Unsupported file type: {file.filename}")
#     return {"saved_files": saved_files}


# @app.post("/shortlist/")
# async def shortlist_candidates(jd_text: str = Form(...), number_of_candidates: int = Form(...), file_names: list[str] = Form(...)):
#     uploaded_files = []
#     for fname in file_names:
#         fpath = os.path.join(UPLOAD_FOLDER, fname)
#         if os.path.exists(fpath):
#             uploaded_files.append((fname, fpath))
#     results = []
#     seen_names = set()
#     with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
#         futures = {executor.submit(process_single_resume, fname, fpath, jd_text): fname for fname, fpath in uploaded_files}
#         for future in as_completed(futures):
#             candidate = future.result()
#             if candidate and candidate['name'].lower() not in seen_names:
#                 results.append(candidate)
#                 seen_names.add(candidate['name'].lower())
#     results = sorted(results, key=lambda x: x['score'], reverse=True)[:number_of_candidates]
#     response_results = []
#     for c in results:
#         cr = c.copy()
#         cr.pop('file_data', None)
#         response_results.append(cr)
#     return {"results": response_results}


# @app.get("/download-resume/{filename}")
# async def download_resume(filename: str):
#     fpath = os.path.join(UPLOAD_FOLDER, filename)
#     if not os.path.exists(fpath):
#         raise HTTPException(status_code=404, detail="Resume not found")
#     return StreamingResponse(open(fpath, "rb"), media_type="application/octet-stream", headers={"Content-Disposition": f"attachment; filename={filename}"})


# @app.post("/download-zip/")
# async def download_zip(file_names: list[str] = Form(...)):
#     zip_buffer = io.BytesIO()
#     with zipfile.ZipFile(zip_buffer, "w") as zipf:
#         for fname in file_names:
#             fpath = os.path.join(UPLOAD_FOLDER, fname)
#             if os.path.exists(fpath):
#                 with open(fpath, "rb") as f:
#                     zipf.writestr(fname, f.read())
#     zip_buffer.seek(0)
#     return StreamingResponse(zip_buffer, media_type="application/zip", headers={
#         "Content-Disposition": f"attachment; filename=shortlisted_resumes.zip"
#     })


# @app.post("/reset/")
# async def reset():
#     for f in os.listdir(UPLOAD_FOLDER):
#         os.remove(os.path.join(UPLOAD_FOLDER, f))
#     _resume_cache.clear()
#     return {"status": "reset successful"}
