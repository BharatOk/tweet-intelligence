"""CPU inference for the unchanged MiniLM model without the PyTorch runtime."""
import threading
from pathlib import Path
import numpy as np
from huggingface_hub.constants import HF_HUB_CACHE
from tokenizers import Tokenizer

MODEL_REPO = 'sentence-transformers/all-MiniLM-L6-v2'
MODEL_REVISION = '1110a243fdf4706b3f48f1d95db1a4f5529b4d41'


def model_file(filename):
    cached = Path(HF_HUB_CACHE) / ('models--' + MODEL_REPO.replace('/', '--')) / 'snapshots' / MODEL_REVISION / filename
    if cached.is_file():
        return str(cached)
    from huggingface_hub import hf_hub_download
    from huggingface_hub.errors import LocalEntryNotFoundError
    try:
        return hf_hub_download(MODEL_REPO, filename, revision=MODEL_REVISION, local_files_only=True)
    except LocalEntryNotFoundError:
        return hf_hub_download(MODEL_REPO, filename, revision=MODEL_REVISION)


class OffsetTokenizer:
    def __init__(self, filename):
        self.tokenizer = Tokenizer.from_file(filename)
        self.tokenizer.no_truncation()
        self.tokenizer.no_padding()

    def __call__(self, text, return_offsets_mapping=True, add_special_tokens=False):
        encoded = self.tokenizer.encode(text, add_special_tokens=add_special_tokens)
        return {'input_ids': encoded.ids, 'offset_mapping': encoded.offsets}


class MiniLM:
    def __init__(self):
        import onnxruntime as ort
        tokenizer_file = model_file('tokenizer.json')
        self.tokenizer = OffsetTokenizer(tokenizer_file)
        self.encoder_tokenizer = Tokenizer.from_file(tokenizer_file)
        self.encoder_tokenizer.enable_truncation(max_length=256)
        self.encoder_tokenizer.enable_padding(pad_id=0, pad_token='[PAD]')
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        options.enable_cpu_mem_arena = False
        options.enable_mem_pattern = False
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
        self.session = ort.InferenceSession(model_file('onnx/model.onnx'), options, providers=['CPUExecutionProvider'])
        self.input_names = {item.name for item in self.session.get_inputs()}
        self.lock = threading.Lock()

    def encode(self, texts, normalize_embeddings=True, show_progress_bar=False):
        vectors = []
        # Tokenizer padding is mutable; serialize calls, with small bounded batches.
        with self.lock:
            for start in range(0, len(texts), 8):
                encoded = self.encoder_tokenizer.encode_batch([text.strip() for text in texts[start:start + 8]])
                inputs = {
                    'input_ids': np.asarray([item.ids for item in encoded], dtype=np.int64),
                    'attention_mask': np.asarray([item.attention_mask for item in encoded], dtype=np.int64),
                    'token_type_ids': np.asarray([item.type_ids for item in encoded], dtype=np.int64),
                }
                tokens = self.session.run(None, {key: value for key, value in inputs.items() if key in self.input_names})[0]
                mask = inputs['attention_mask'][..., None].astype(np.float32)
                pooled = (tokens * mask).sum(axis=1) / np.maximum(mask.sum(axis=1), 1e-9)
                if normalize_embeddings:
                    pooled /= np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)
                vectors.extend(pooled)
        return np.asarray(vectors, dtype=np.float32).reshape((-1, 384))
