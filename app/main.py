import os
import asyncio
import re
from collections import Counter

from fastapi import FastAPI, UploadFile, File, HTTPException, status
from fastapi.responses import FileResponse
from aiofiles.os import path
import pandas as pd
import aiofiles
import pymorphy3   
    
app = FastAPI(
    title="API для файлов любого размера.",
)

if not os.path.exists("files"):
    os.makedirs("files")
    
ALLOWED_EXTENSIONS = [".txt"]
ALLOWED_MIME_TYPES = ["text/plain"]

morph = pymorphy3.MorphAnalyzer()


async def analyze_word_forms(file_path: str) -> dict:
    """
    Анализирует файл и возвращает статистику по словоформам.
    """
    line_stats = []
    all_word_forms = []
    
    async with aiofiles.open(file_path, "r", encoding="utf-8") as f:
        content = await f.read()
        
        sentences = content.split('.')
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            clean_sentence = re.sub(r'[^\w\s]', ' ', sentence)
            words = clean_sentence.split()
            
            line_lemmas = []
            for word in words:
                loop = asyncio.get_event_loop()
                parsed = await loop.run_in_executor(None, morph.parse, word)
                if parsed:
                    lemma = parsed[0].normal_form.lower()
                else:
                    lemma = word.lower()
                line_lemmas.append(lemma)
                all_word_forms.append(lemma)
                
            if line_lemmas:
                line_stats.append(dict(Counter(line_lemmas)))
    
    total_stats = dict(Counter(all_word_forms))
    sorted_total = dict(sorted(total_stats.items(), key=lambda x: x[1], reverse=True))
    
    return {
        "word_form": sorted_total,
        "lines": line_stats
    }            


def save_to_excel(data: dict, output_path: str):
    """
    Сохраняет результаты анализа в Excel файл.
    """
    word_forms = list(data["word_form"].keys())
    total_counts = list(data["word_form"].values())
    
    lines_data = []
    for word in word_forms:
        word_counts = []
        for line_stat in data["lines"]:
            count = line_stat.get(word, 0)
            word_counts.append(str(count))
        lines_data.append(",".join(word_counts))
        
    df = pd.DataFrame({
        "Словоформа": word_forms,
        "Кол-во во всем документе": total_counts,
        "Кол-во в каждой строке:": lines_data,
    })
    
    df.to_excel(output_path, index=False)
    


@app.post("/public/report/export")
async def upload_file(file: UploadFile = File(...)):
    """
    Загружает файл с валидациями и возвращает частотную статистику словоформ.
    """
    
    file_location = os.path.join("files", file.filename)
    
    filename_lower = file.filename.lower()
    file_extension = os.path.splitext(filename_lower)[1]
    
    if file_extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension: '{file_extension}'. Only {', '.join(ALLOWED_EXTENSIONS)} are allowed."
        )
    
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type: '{file.content_type}'. Only {', '.join(ALLOWED_MIME_TYPES)} are allowed."
        )
    
    current_size = 0
    chunk_size = 1024 * 1024 # Размер чанка для чтения из файла (1 MB).
    
    excel_filename = file.filename.replace(file.filename, "stats.xlsx")
    excel_location = os.path.join("files", excel_filename)
    
    try:
        async with aiofiles.open(file_location, "wb") as out_file:
            while True:
                content = await file.read(chunk_size)
                if not content:
                    break
                current_size += len(content)
                
                await out_file.write(content)
                
        result = await analyze_word_forms(file_location)
        
        save_to_excel(result, excel_location)
        
        # return result
        return FileResponse(
            path=excel_location,
            filename=excel_filename,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
                
    except Exception as e:
        if os.path.exists(file_location):
            os.remove(file_location)
            
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred during file upload: {e}"
        )


@app.get("/")
async def root() -> dict:
    """
    Корневой эндпоинт.
    """
    return {"Mesage": "Добро пожаловать! Это API для файлов."}

