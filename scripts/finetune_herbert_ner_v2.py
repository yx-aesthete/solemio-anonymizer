#!/usr/bin/env python3
"""
Fine-tune HerBERT (Polish BERT) on V2 PII detection task.
Uses proper tokenization and alignment from generate_training_v4.py
"""

import json
import random
from pathlib import Path
from typing import List, Dict
import numpy as np
import torch
from transformers import (
    AutoTokenizer,
    AutoModelForTokenClassification,
    TrainingArguments,
    Trainer,
    DataCollatorForTokenClassification
)
from datasets import Dataset

# All possible BIO tags for our PII categories
TAGS = ['O']  # Outside

# Add B- and I- tags for each PII type
PII_TYPES = [
    'NAME', 'SURNAME', 'AGE', 'DOB', 'DATE', 'SEX',
    'RELIGION', 'POLITICS', 'ETHNICITY', 'ORIENTATION',
    'HEALTH', 'RELATIVE', 'CITY', 'ADDRESS',
    'EMAIL', 'PHONE', 'PESEL', 'DOC_NUM',
    'COMPANY', 'SCHOOL', 'JOB',
    'BANK_ACC', 'CREDIT_CARD', 'USERNAME', 'SECRET'
]

for pii_type in PII_TYPES:
    TAGS.append(f'B-{pii_type}')
    TAGS.append(f'I-{pii_type}')

tag2id = {tag: idx for idx, tag in enumerate(TAGS)}
id2tag = {idx: tag for tag, idx in tag2id.items()}

print(f"Total tags: {len(TAGS)}")


def load_training_data(file_path: str) -> List[Dict]:
    """Load training data from JSONL file"""
    if not Path(file_path).exists():
        print(f"Error: {file_path} not found!")
        return []
    
    with open(file_path, 'r', encoding='utf-8') as f:
        data = [json.loads(line) for line in f]
    
    return data


def align_labels_with_tokens(examples, tokenizer):
    """
    Data is already tokenized by HerBERT tokenizer in generate_training_v4.py
    We just need to map string tags to IDs.
    """
    tokenized_inputs = tokenizer(
        examples["tokens"],
        truncation=True,
        is_split_into_words=True, # They are already split into subwords, but we treat them as words for this function? No.
        # Wait, generate_training_v4 ALREADY produced subword tokens.
        # So we shouldn't re-tokenize them as words.
        # But tokenizer() expects text or list of words.
        # If we pass list of subwords and is_split_into_words=True, it might re-tokenize subwords?
        # Let's check. HerBERT tokenizer might split 'samo' -> 'samo'.
        # But if we have 'samo</w>', it might get confused.
        # generate_training_v4 produced 'samo</w>' style tokens?
        # Let's look at the output of generate_training_v4.
        # It used tokenizer.convert_ids_to_tokens.
        # We need IDs.
    )
    
    # Actually, since we already have tokens aligned with tags in generate_training_v4,
    # we should just convert tokens to IDs and tags to IDs directly.
    # But we need to handle truncation/padding/special tokens (CLS/SEP) which Trainer expects.
    
    # So we construct input_ids manually?
    # Or we use tokenizer on the original text again?
    # generate_training_v4 saved 'text' as well.
    # Let's rely on tokenizer to re-tokenize the TEXT, and align our pre-computed tags?
    # No, that's redundant and error-prone if tokenization changes slightly.
    
    # Better approach:
    # The 'tokens' in jsonl are subword tokens.
    # We can convert them back to IDs.
    
    input_ids_batch = []
    labels_batch = []
    attention_masks = []
    
    for tokens, tags in zip(examples['tokens'], examples['tags']):
        # Add CLS and SEP
        # HerBERT uses 0 as CLS (<s>) and 2 as SEP (</s>) usually, but let's ask tokenizer
        
        cls_token = tokenizer.cls_token
        sep_token = tokenizer.sep_token
        
        # Convert token strings back to IDs
        # We need to be careful with </w> suffix handling if we use convert_tokens_to_ids
        ids = tokenizer.convert_tokens_to_ids(tokens)
        
        # Truncate if needed (max 512 - 2 for special tokens)
        max_len = 510
        if len(ids) > max_len:
            ids = ids[:max_len]
            tags = tags[:max_len]
            
        # Add special tokens
        input_ids = [tokenizer.cls_token_id] + ids + [tokenizer.sep_token_id]
        
        # Labels: -100 for special tokens
        label_ids = [-100] + [tag2id.get(t, 0) for t in tags] + [-100]
        
        mask = [1] * len(input_ids)
        
        input_ids_batch.append(input_ids)
        labels_batch.append(label_ids)
        attention_masks.append(mask)
        
    # Pad to max length in batch is handled by DataCollator? 
    # But we need to return a dict that looks like what tokenizer() returns
    
    return {
        "input_ids": input_ids_batch,
        "labels": labels_batch,
        "attention_mask": attention_masks
    }


def compute_metrics(eval_pred):
    """Compute accuracy metrics"""
    predictions, labels = eval_pred
    predictions = np.argmax(predictions, axis=2)
    
    # Remove ignored index (special tokens)
    true_predictions = [
        [id2tag[p] for (p, l) in zip(prediction, label) if l != -100]
        for prediction, label in zip(predictions, labels)
    ]
    true_labels = [
        [id2tag[l] for (p, l) in zip(prediction, label) if l != -100]
        for prediction, label in zip(predictions, labels)
    ]
    
    # Calculate accuracy
    all_true = [lab for labels in true_labels for lab in labels]
    all_pred = [pred for preds in true_predictions for pred in preds]
    
    correct = sum([1 for t, p in zip(all_true, all_pred) if t == p])
    total = len(all_true)
    
    accuracy = correct / total if total > 0 else 0
    
    return {"accuracy": accuracy}


def main():
    print("="*80)
    print("FINE-TUNING HERBERT (V2) FOR PII DETECTION")
    print("="*80)
    
    # 1. Load data
    print("\n[1/5] Loading training data...")
    training_data = load_training_data('training_data_v2.jsonl')
    
    if not training_data:
        return
    
    print(f"  Loaded {len(training_data)} examples")
    
    # Split train/val
    random.seed(42)
    random.shuffle(training_data)
    split_idx = int(len(training_data) * 0.9)
    train_data = training_data[:split_idx]
    val_data = training_data[split_idx:]
    
    print(f"  Train: {len(train_data)}, Val: {len(val_data)}")
    
    # 2. Load HerBERT tokenizer and model
    print("\n[2/5] Loading HerBERT model...")
    model_name = "allegro/herbert-base-cased"
    
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForTokenClassification.from_pretrained(
        model_name,
        num_labels=len(tag2id),
        id2label=id2tag,
        label2id=tag2id
    )
    
    print(f"  Model: {model_name}")
    
    # 3. Prepare datasets
    print("\n[3/5] Preparing datasets...")
    
    train_dataset = Dataset.from_dict({
        'tokens': [item['tokens'] for item in train_data],
        'tags': [item['tags'] for item in train_data]
    })
    
    val_dataset = Dataset.from_dict({
        'tokens': [item['tokens'] for item in val_data],
        'tags': [item['tags'] for item in val_data]
    })
    
    # Tokenize/Align
    # Note: We use a custom mapping because our data is ALREADY subword tokenized
    train_tokenized = train_dataset.map(
        lambda x: align_labels_with_tokens(x, tokenizer),
        batched=True,
        remove_columns=train_dataset.column_names
    )
    
    val_tokenized = val_dataset.map(
        lambda x: align_labels_with_tokens(x, tokenizer),
        batched=True,
        remove_columns=val_dataset.column_names
    )
    
    print("  Tokenization complete")
    
    # 4. Train
    print("\n[4/5] Training...")
    
    training_args = TrainingArguments(
        output_dir="./herbert_pii_ner_v2",
        eval_strategy="epoch",
        learning_rate=2e-5,
        per_device_train_batch_size=16,
        per_device_eval_batch_size=16,
        num_train_epochs=10,
        weight_decay=0.01,
        save_strategy="epoch",
        load_best_model_at_end=True,
        push_to_hub=False,
        logging_steps=10,
        save_total_limit=2
    )
    
    data_collator = DataCollatorForTokenClassification(tokenizer)
    
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_tokenized,
        eval_dataset=val_tokenized,
        tokenizer=tokenizer,
        data_collator=data_collator,
        compute_metrics=compute_metrics,
    )
    
    trainer.train()
    
    # 5. Save
    print("\n[5/5] Saving model...")
    
    output_dir = "./herbert_pii_ner/final_v2"
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    model.save_pretrained(output_dir)
    tokenizer.save_pretrained(output_dir)
    
    # Save tag mapping
    with open(f"{output_dir}/tag_map.json", 'w') as f:
        json.dump({'tag2id': tag2id, 'id2tag': id2tag}, f, indent=2)
    
    print(f"\nModel saved to: {output_dir}")
    
    print("\n" + "="*80)
    print("TRAINING COMPLETE!")
    print("="*80)


if __name__ == "__main__":
    main()

