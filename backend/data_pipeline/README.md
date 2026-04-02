# NCERT Dataset Pipeline

End-to-end pipeline to go from NCERT textbooks → Fine-tuned CBSE evaluator model.

## Pipeline Steps

```
Step 1              Step 2              Step 3                  Step 4
ncert_scraper.py → pdf_parser.py → generate_training_data.py → finetune.py
(Download PDFs)    (Extract text)   (Create Q+A pairs JSONL)   (Train LoRA)
```

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Download NCERT textbooks (all grades 6-12)
python ncert_scraper.py --grades 6 7 8 9 10 11 12

# 3. Parse PDFs into structured JSON
python pdf_parser.py --input ncert_raw/ --output ncert_parsed/

# 4. Generate training data (needs GOOGLE_API_KEY in .env)
python generate_training_data.py --input ncert_parsed/ --output training_data/

# 5. Validate data and generate Colab notebooks for fine-tuning
python finetune.py --data training_data/ --all
```

## Output Structure
```
data_pipeline/
├── ncert_raw/           # Downloaded PDFs
│   ├── grade_6/Science/
│   ├── grade_10/Science/
│   ├── grade_11/Physics_Part_1/
│   └── grade_12/Chemistry_Part_2/
├── ncert_parsed/        # Structured JSON
│   ├── grade_6/Science.json
│   └── grade_12/Physics_Part_1.json
├── training_data/       # Fine-tuning JSONL
│   ├── grade_10_Science.jsonl
│   └── grade_12_Physics.jsonl
└── notebooks/           # Ready-to-run Colab notebooks
    ├── finetune_grade_10_Science.ipynb
    └── finetune_grade_12_Physics.ipynb
```

## Grade 11-12 Streams Covered
| Stream | Subjects |
|--------|----------|
| Science | Physics (1+2), Chemistry (1+2), Biology, Maths |
| Commerce | Accountancy (1+2), Economics, Business Studies |
| Humanities | History (1+2), Political Science (1+2) |
