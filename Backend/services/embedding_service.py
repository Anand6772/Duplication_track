
import os
from functools import lru_cache

import numpy as np
from sentence_transformers import SentenceTransformer

from config import BATCH_SIZE, DEVICE, EMBEDDING_MODEL


class EmbeddingService:

    def __init__(self):

        self.model_name = EMBEDDING_MODEL

        self.model = None
        self.keyword_cache = {}
        self.text_cache = {}

    def load_model(self):

        model = self.model

        if model is None:

            print(
                f"Loading multilingual embedding model: "
                f"{self.model_name} on {DEVICE}"
            )

            model = SentenceTransformer(
                self.model_name,
                device=DEVICE
            )
            self.model = model

            print("Multilingual embedding model loaded.")

        return model

    def generate_embeddings(self, texts):

        model = self.load_model()

        uncached_texts = list(dict.fromkeys(
            text for text in texts
            if text not in self.text_cache
        ))

        if uncached_texts:
            embeddings = model.encode(
                uncached_texts,
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
                batch_size=BATCH_SIZE
            )

            for text, embedding in zip(uncached_texts, embeddings):
                self.text_cache[text] = embedding

        return np.array([
            self.text_cache[text]
            for text in texts
        ])

    def get_keyword_embeddings(self, keywords):

        model_key = self.model_name

        if model_key not in self.keyword_cache:

            embeddings = self.generate_embeddings(
                keywords
            )

            self.keyword_cache[model_key] = {
                keyword: embedding
                for keyword, embedding
                in zip(keywords, embeddings)
            }

        cached = self.keyword_cache[model_key]

        missing_keywords = [
            keyword
            for keyword in keywords
            if keyword not in cached
        ]

        if missing_keywords:

            embeddings = self.generate_embeddings(
                missing_keywords
            )

            for keyword, embedding in zip(
                missing_keywords,
                embeddings
            ):

                cached[keyword] = embedding

        return np.array([
            cached[keyword]
            for keyword in keywords
        ])


@lru_cache(maxsize=1)
def get_embedding_service():

    return EmbeddingService()

