from app.vectorstore.embeddings import FastEmbedFunction, collection_suffix


def test_collection_suffix_is_chroma_safe():
    assert (
        collection_suffix("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
        == "paraphrase-multilingual-minilm-l12-v2"
    )
    assert collection_suffix("org/Model v1 (int8)") == "model-v1--int8"


def test_fastembed_function_loads_model_lazily():
    ef = FastEmbedFunction("some/model")
    assert ef._model is None
    assert ef.get_config() == {"model_name": "some/model"}
