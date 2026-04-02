# AI-Powered CBSE Answer Sheet Evaluator

A RAG-grounded evaluation engine built for Grade 10 Science (aligned with NCERT standards), featuring a "Teacher Mode" for human-in-the-loop review and a feedback flywheel.

## 🚀 Features
- **RAG-Grounded Evaluation**: Uses ChromaDB and NCERT context for accurate, standards-aligned assessment.
- **Teacher Review Panel**: side-by-side comparison with NCERT ideal answers and technical keywords.
- **Manual Score Overrides**: Allows educators to refine AI marks.
- **Dynamic Data Pipeline**: Batch-processing scripts for NCERT content scraping and dataset generation.

## 🛠️ Setup

### Backend (Python)
1. Navigate to `/backend`.
2. Install dependencies: `pip install -r requirements.txt`.
3. Create a `.env` file with your `GOOGLE_API_KEY`.
4. Start the server: `python server.py`.

### Frontend (React)
1. Navigate to `/frontend`.
2. Install dependencies: `npm install`.
3. Start the dev server: `npm run dev`.

## 🏗️ Architecture
The system uses a hybrid evaluation model combining keyword semantic similarity and LLM reasoning grounded in retrieved NCERT chapters.
