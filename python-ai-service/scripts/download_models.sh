#!/bin/bash

echo "Downloading AI models..."

mkdir -p /app/models

python << EOF
from sentence_transformers import SentenceTransformer
import os

model_path = os.environ.get('MODEL_PATH', '/app/models')
model_name = os.environ.get('EMBEDDING_MODEL', 'sentence-transformers/all-MiniLM-L6-v2')

print(f"Downloading {model_name}...")
model = SentenceTransformer(model_name, cache_folder=model_path)
print("Model downloaded successfully!")

test_embedding = model.encode("Test sentence")
print(f"Embedding dimension: {len(test_embedding)}")
EOF

echo "Model download complete!"