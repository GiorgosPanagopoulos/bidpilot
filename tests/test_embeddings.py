from app.vectorstore.embeddings import FastEmbedder, cosine, model_slug


def test_model_slug():
    assert (
        model_slug("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
        == "paraphrase-multilingual-minilm-l12-v2"
    )
    assert model_slug("org/Model v1 (int8)") == "model-v1--int8"


def test_fastembedder_loads_model_lazily():
    assert FastEmbedder("some/model")._model is None


def test_cosine_handles_zero_vectors_and_empty_input():
    sims = cosine([[1.0, 0.0], [0.0, 0.0]], [1.0, 0.0])
    assert sims.tolist() == [1.0, 0.0]
    assert cosine([], [1.0]).size == 0
