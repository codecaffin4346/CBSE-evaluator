"""
Fine-Tuning Launch Script
=========================
Validates training data and provides step-by-step fine-tuning instructions.
Supports creating subject-specific LoRA adapters.

Usage:
    python finetune.py --data training_data/grade_10_Science.jsonl --adapter-name science_10
    python finetune.py --data training_data/ --all
"""

import os
import argparse
import json


def validate_jsonl(file_path):
    """Validate a JSONL file for training data format."""
    valid = 0
    errors = 0
    with open(file_path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            try:
                data = json.loads(line)
                if "messages" in data:
                    msgs = data["messages"]
                    roles = [m["role"] for m in msgs]
                    if "system" in roles and "user" in roles and "assistant" in roles:
                        valid += 1
                    else:
                        errors += 1
                        print(f"  Line {i}: Missing required roles")
                else:
                    errors += 1
                    print(f"  Line {i}: Missing 'messages' key")
            except json.JSONDecodeError:
                errors += 1
                print(f"  Line {i}: Invalid JSON")
    return valid, errors


def generate_colab_notebook(adapter_name, data_file, num_examples):
    """Generate a ready-to-run Colab notebook as a Python script."""
    notebook_content = {
        "cells": [
            {
                "cell_type": "markdown",
                "source": [f"# Fine-Tune CBSE Evaluator: {adapter_name}\n",
                           f"Training examples: {num_examples}"]
            },
            {
                "cell_type": "code",
                "source": [
                    "# Step 1: Install dependencies\n",
                    "!pip install -q unsloth transformers datasets trl\n",
                ]
            },
            {
                "cell_type": "code",
                "source": [
                    "# Step 2: Load base model with 4-bit quantization\n",
                    "from unsloth import FastLanguageModel\n",
                    "\n",
                    "model, tokenizer = FastLanguageModel.from_pretrained(\n",
                    '    model_name="unsloth/llama-3.1-8b-bnb-4bit",\n',
                    "    max_seq_length=4096,\n",
                    "    load_in_4bit=True,\n",
                    ")\n",
                ]
            },
            {
                "cell_type": "code",
                "source": [
                    "# Step 3: Add LoRA adapters (only trains ~1% of parameters)\n",
                    "model = FastLanguageModel.get_peft_model(\n",
                    "    model,\n",
                    "    r=16,  # LoRA rank - higher = more capacity, slower\n",
                    '    target_modules=["q_proj", "k_proj", "v_proj", "o_proj",\n',
                    '                    "gate_proj", "up_proj", "down_proj"],\n',
                    "    lora_alpha=16,\n",
                    "    lora_dropout=0,\n",
                    '    bias="none",\n',
                    ")\n",
                ]
            },
            {
                "cell_type": "code",
                "source": [
                    "# Step 4: Load your CBSE training data\n",
                    "from datasets import load_dataset\n",
                    "\n",
                    f'# Upload {os.path.basename(data_file)} to Colab first\n',
                    f'dataset = load_dataset("json", data_files="{os.path.basename(data_file)}")\n',
                    "\n",
                    "# Format for chat template\n",
                    "def format_example(example):\n",
                    "    msgs = example['messages']\n",
                    "    text = tokenizer.apply_chat_template(msgs, tokenize=False)\n",
                    "    return {'text': text}\n",
                    "\n",
                    "dataset = dataset['train'].map(format_example)\n",
                    "print(f'Training examples: {len(dataset)}')\n",
                ]
            },
            {
                "cell_type": "code",
                "source": [
                    "# Step 5: Train!\n",
                    "from trl import SFTTrainer\n",
                    "from transformers import TrainingArguments\n",
                    "\n",
                    "trainer = SFTTrainer(\n",
                    "    model=model,\n",
                    "    tokenizer=tokenizer,\n",
                    "    train_dataset=dataset,\n",
                    '    dataset_text_field="text",\n',
                    "    max_seq_length=4096,\n",
                    "    args=TrainingArguments(\n",
                    f'        output_dir="./adapters/{adapter_name}",\n',
                    "        num_train_epochs=3,\n",
                    "        per_device_train_batch_size=4,\n",
                    "        gradient_accumulation_steps=4,\n",
                    "        learning_rate=2e-4,\n",
                    '        lr_scheduler_type="cosine",\n',
                    "        warmup_steps=10,\n",
                    "        logging_steps=10,\n",
                    "        save_steps=100,\n",
                    "        fp16=True,\n",
                    "    ),\n",
                    ")\n",
                    "\n",
                    "trainer.train()\n",
                ]
            },
            {
                "cell_type": "code",
                "source": [
                    "# Step 6: Save the adapter (small file, ~50-100MB)\n",
                    f'model.save_pretrained("adapters/{adapter_name}")\n',
                    f'tokenizer.save_pretrained("adapters/{adapter_name}")\n',
                    f'print("Adapter saved to adapters/{adapter_name}")\n',
                ]
            },
            {
                "cell_type": "code",
                "source": [
                    "# Step 7: Test the fine-tuned model\n",
                    "test_prompt = '''You are a CBSE Grade 10 Science examiner.\n",
                    "Question: What is photosynthesis? (3 marks)\n",
                    "Student Answer: Photosynthesis is when plants make food using sunlight.\n",
                    "Evaluate strictly per CBSE guidelines.'''\n",
                    "\n",
                    "inputs = tokenizer(test_prompt, return_tensors='pt').to('cuda')\n",
                    "outputs = model.generate(**inputs, max_new_tokens=512)\n",
                    "print(tokenizer.decode(outputs[0], skip_special_tokens=True))\n",
                ]
            },
        ],
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.10.0"},
            "accelerator": "GPU",
            "gpuClass": "standard",
        },
        "nbformat": 4,
        "nbformat_minor": 4,
    }
    return notebook_content


def main():
    parser = argparse.ArgumentParser(description="Fine-Tuning Launcher")
    parser.add_argument("--data", required=True, help="Path to JSONL file or directory")
    parser.add_argument("--adapter-name", default=None, help="Name for the LoRA adapter")
    parser.add_argument("--all", action="store_true", help="Process all JSONL files in directory")
    parser.add_argument("--output-notebooks", default="notebooks", help="Directory for generated notebooks")
    args = parser.parse_args()

    os.makedirs(args.output_notebooks, exist_ok=True)

    files_to_process = []
    if os.path.isdir(args.data):
        for f in sorted(os.listdir(args.data)):
            if f.endswith(".jsonl"):
                files_to_process.append(os.path.join(args.data, f))
    elif os.path.isfile(args.data):
        files_to_process.append(args.data)
    else:
        print(f"[!] Path not found: {args.data}")
        return

    print(f"{'='*60}")
    print(f"  CBSE Fine-Tuning Launcher")
    print(f"  Files to process: {len(files_to_process)}")
    print(f"{'='*60}\n")

    for data_file in files_to_process:
        basename = os.path.splitext(os.path.basename(data_file))[0]
        adapter_name = args.adapter_name or basename

        print(f"📘 {basename}")
        print(f"   Validating data...")

        valid, errors = validate_jsonl(data_file)
        print(f"   ✅ Valid examples: {valid}")
        if errors:
            print(f"   ❌ Errors: {errors}")

        if valid < 10:
            print(f"   [!] Too few examples ({valid}). Need at least 50 for good results.")
            continue

        # Generate Colab notebook
        notebook = generate_colab_notebook(adapter_name, data_file, valid)
        notebook_path = os.path.join(args.output_notebooks, f"finetune_{adapter_name}.ipynb")
        with open(notebook_path, "w", encoding="utf-8") as f:
            json.dump(notebook, f, indent=2)

        print(f"   📓 Notebook generated: {notebook_path}")
        print(f"   → Upload to Google Colab and run with GPU runtime\n")

    print(f"\n{'='*60}")
    print(f"  Next Steps:")
    print(f"  1. Upload .jsonl files + notebooks to Google Colab")
    print(f"  2. Enable GPU runtime (T4 free, A100 for Pro)")
    print(f"  3. Run all cells in order")
    print(f"  4. Download the adapter folder from Colab")
    print(f"  5. Place adapter in backend/adapters/")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
