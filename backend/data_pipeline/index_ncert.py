import os
import json
from rag_manager import RAGManager
from extract_and_generate import extract_chapter_text

def index_all_ncert(input_dir):
    rag = RAGManager()
    
    for grade_dir in sorted(os.listdir(input_dir)):
        grade_path = os.path.join(input_dir, grade_dir)
        if not os.path.isdir(grade_path): continue
        grade = grade_dir.replace("grade_", "")
        
        for subject_dir in sorted(os.listdir(grade_path)):
            subject_path = os.path.join(grade_path, subject_dir)
            if not os.path.isdir(subject_path): continue
            subject = subject_dir.replace("_", " ")
            
            print(f"\n[INDEXING] Grade {grade} {subject}")
            
            for pdf_file in sorted(os.listdir(subject_path)):
                if not pdf_file.endswith(".pdf"): continue
                
                pdf_path = os.path.join(subject_path, pdf_file)
                chapter_name = os.path.splitext(pdf_file)[0]
                
                print(f"  --> {chapter_name}")
                text = extract_chapter_text(pdf_path)
                if text:
                    rag.add_chapter_content(grade, subject, chapter_name, text)

if __name__ == "__main__":
    raw_dir = os.path.join(os.path.dirname(__file__), "ncert_raw")
    index_all_ncert(raw_dir)
