import unittest
from unittest.mock import Mock, patch

from data_loader import EmbeddingUnavailable, embed_texts
from vector_db import QdrantStorage


class TestRAGComponents(unittest.TestCase):
    def test_embedding_generation(self):
        sample_texts = ["Attendance policy requires 75% minimum attendance.", "CE363 is Machine Learning."]
        model = Mock()
        model.embed.return_value = [Mock(tolist=lambda: [1.0] * 384) for _ in sample_texts]
        with patch("data_loader.get_embedding_model", return_value=model):
            vectors = embed_texts(sample_texts)
        self.assertEqual(len(vectors), 2)
        self.assertEqual(len(vectors[0]), 384)

    def test_embedding_failure_is_explicit(self):
        with patch("data_loader.get_embedding_model", side_effect=EmbeddingUnavailable):
            with self.assertRaises(EmbeddingUnavailable):
                embed_texts(["Read this"])

    def test_qdrant_storage_and_search(self):
        storage = QdrantStorage(db_path="./test_qdrant_db")
        sample_texts = ["Students must submit assignments before the deadline.", "Late submissions incur a 10% penalty."]
        vectors = [[1., 0.] + [0.] * 382, [0., 1.] + [0.] * 382]
        storage.upsert_chunks(source_id="test_policy", chunks=sample_texts, vectors=vectors)

        query_vec = vectors[1]
        results = storage.search(query_vec, top_k=2)

        self.assertIn("test_policy", results["sources"])
        self.assertTrue(len(results["contexts"]) > 0)
        self.assertTrue(any("penalty" in c for c in results["contexts"]))

if __name__ == "__main__":
    unittest.main()
