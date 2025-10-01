"""
AI Models Configuration Module

This module provides centralized configuration and access to AI models
including GPT models, text embeddings, and sentence transformers.
"""


# Model Constants
GPT_MODEL = "gpt-4"
TEXT_EMBEDDINGS_MODEL = "text-embedding-ada-002"
SENTENCE_TRANSFORMER_MODEL = "all-MiniLM-L6-v2"

# Alternative model options (for easy switching)
GPT_MODEL_OPTIONS = {
    "gpt-4": "gpt-4",
    "gpt-4-turbo": "gpt-4-turbo-preview",
    "gpt-3.5": "gpt-3.5-turbo",
    "gpt-3.5-turbo": "gpt-3.5-turbo-16k",
}

TEXT_EMBEDDINGS_OPTIONS = {
    "ada-002": "text-embedding-ada-002",
    "ada-003": "text-embedding-3-small",
    "ada-large": "text-embedding-3-large",
}

SENTENCE_TRANSFORMER_OPTIONS = {
    "mini-lm": "all-MiniLM-L6-v2",
    "mpnet": "all-mpnet-base-v2",
    "roberta": "all-distilroberta-v1",
    "multilingual": "paraphrase-multilingual-MiniLM-L12-v2",
}


def get_gpt_model() -> str:
    """
    Get the configured GPT model name.

    Returns:
        str: The GPT model identifier
    """
    return GPT_MODEL


def get_text_embeddings_model() -> str:
    """
    Get the configured text embeddings model name.

    Returns:
        str: The text embeddings model identifier
    """
    return TEXT_EMBEDDINGS_MODEL


def get_sentence_transformer_model() -> str:
    """
    Get the configured sentence transformer model name.

    Returns:
        str: The sentence transformer model identifier
    """
    return SENTENCE_TRANSFORMER_MODEL


def get_available_gpt_models() -> dict:
    """
    Get all available GPT model options.

    Returns:
        dict: Dictionary of available GPT models
    """
    return GPT_MODEL_OPTIONS.copy()


def get_available_embeddings_models() -> dict:
    """
    Get all available text embeddings model options.

    Returns:
        dict: Dictionary of available embeddings models
    """
    return TEXT_EMBEDDINGS_OPTIONS.copy()


def get_available_sentence_transformer_models() -> dict:
    """
    Get all available sentence transformer model options.

    Returns:
        dict: Dictionary of available sentence transformer models
    """
    return SENTENCE_TRANSFORMER_OPTIONS.copy()


def set_gpt_model(model_key: str) -> bool:
    """
    Set the GPT model using a predefined key.

    Args:
        model_key: Key from GPT_MODEL_OPTIONS

    Returns:
        bool: True if model was set successfully, False otherwise
    """
    if model_key in GPT_MODEL_OPTIONS:
        global GPT_MODEL
        GPT_MODEL = GPT_MODEL_OPTIONS[model_key]
        return True
    return False


def set_text_embeddings_model(model_key: str) -> bool:
    """
    Set the text embeddings model using a predefined key.

    Args:
        model_key: Key from TEXT_EMBEDDINGS_OPTIONS

    Returns:
        bool: True if model was set successfully, False otherwise
    """
    if model_key in TEXT_EMBEDDINGS_OPTIONS:
        global TEXT_EMBEDDINGS_MODEL
        TEXT_EMBEDDINGS_MODEL = TEXT_EMBEDDINGS_OPTIONS[model_key]
        return True
    return False


def set_sentence_transformer_model(model_key: str) -> bool:
    """
    Set the sentence transformer model using a predefined key.

    Args:
        model_key: Key from SENTENCE_TRANSFORMER_OPTIONS

    Returns:
        bool: True if model was set successfully, False otherwise
    """
    if model_key in SENTENCE_TRANSFORMER_OPTIONS:
        global SENTENCE_TRANSFORMER_MODEL
        SENTENCE_TRANSFORMER_MODEL = SENTENCE_TRANSFORMER_OPTIONS[model_key]
        return True
    return False


def get_model_config() -> dict:
    """
    Get the current model configuration.

    Returns:
        dict: Current configuration of all models
    """
    return {
        "gpt_model": get_gpt_model(),
        "text_embeddings_model": get_text_embeddings_model(),
        "sentence_transformer_model": get_sentence_transformer_model(),
    }
