from vecx.vectorx import VectorX
import json
from google.oauth2 import service_account
import vertexai
from vertexai.language_models import TextEmbeddingModel
import time
vx = VectorX(token="c24nnhui:0rvYe10p7JIGdayIKx55BJtdLfb4zydw:iw1")

PROJECT_ID = 'rag-launchx'
REGION = 'us-central1'
MODEL_ID = 'gemini-embedding-001'

vertexai.init(project=PROJECT_ID, location=REGION)

# Initialize the embedding model
embedding_model = TextEmbeddingModel.from_pretrained(MODEL_ID)