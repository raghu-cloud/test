from google.oauth2 import service_account
import vertexai
from vertexai.language_models import TextEmbeddingModel
import time
import glob
import os
from database_manager import DatabaseManager
from sentence_transformers import SentenceTransformer
import torch
from vecx.vectorx import VectorX
import json
vx = VectorX(token="c24nnhui:0rvYe10p7JIGdayIKx55BJtdLfb4zydw:iw1")
print(vx.list_indexes())
vx.delete_index("my_index")
vx.create_index(
    name="qwen_short_list",
    dimension=1024,  # Custom embedding dimension as requested
    space_type="cosine",
        M=32,             # Graph connectivity parameter (default = 16)
    ef_con=256,       # Construction-time parameter (default = 128)
    use_fp16=False  
      # Distance metric (cosine, l2, ip)
)
# vx.create_index(
#     name="qwen_8b",
#     dimension=4096,
#     space_type="cosine",
#     M=32,             # Graph connectivity parameter (default = 16)
#     ef_con=256,       # Construction-time parameter (default = 128)
#     use_fp16=False     # Use half-precision for storage optimization (default = True)
# )