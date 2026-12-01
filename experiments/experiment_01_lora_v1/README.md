# Cultural QA: LoRA v1

Fine-tuning Qwen3-8B-Base for cultural multiple-choice (MCQ) and short-answer (SAQ) question answering.

## Training Configuration

| Parameter | Value |
|---|---|
| Base model | Qwen3-8B-Base |
| Method | LoRA |
| Rank (r) | 32 |
| Alpha | 64 |
| Dropout | 0.05 |
| Learning rate | 1e-4 |
| Epochs | 3 |
| Batch size | 4 |
| Gradient accumulation | 4 |
| Precision | BF16 |
| Loss | Answer-only |

Both MCQ and SAQ tasks were trained jointly using the provided training datasets.

## Computational Resources

Training and inference were performed on an NVIDIA H100 GPU using Modal. The TU Dresden HPC cluster (ZIH) was not used for this experiment.

## Validation Results

| Task | Correct / Total | Accuracy |
|---|---|---|
| MCQ | 114/140 | 81.43% |
| SAQ | 150/252 | 59.52% |
| Overall | | **70.48%** |

## Submission

Test predictions were generated and submitted to Codabench as `submission_lora_v1.zip`, containing:

- `mcq_prediction.tsv` (403 predictions)
- `saq_prediction.tsv` (676 predictions)

## Saved Artifacts

- `lora_training.ipynb`: Training and evaluation notebook.
- `checkpoints/lora_v1/`: Trained LoRA adapter (333.1 MiB).
- `submission_lora_v1.zip`: Codabench submission archive.

All artifacts are stored in the persistent Modal volume `llm-project`.