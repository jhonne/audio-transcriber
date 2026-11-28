"""
Limpeza de disfluências em transcrições de áudio.
Remove fillers, repetições, falsos começos e marcadores de discurso.
"""

import re


def clean_transcript(text: str) -> str:
    """
    Remove disfluências de uma transcrição bruta.

    Args:
        text: Texto da transcrição com possíveis disfluências

    Returns:
        Texto limpo保留了 voz do locutor e conteúdo factual
    """
    if not text:
        return text

    # 1. Remover fillers sem valor semântico
    text = remove_fillers(text)

    # 2. Remover repetições de palavras (ex: "o, o relatório" → "o relatório")
    text = remove_repetitions(text)

    # 3. Processar falsos começos (ex: "Eu ia—eu decidi" → "Eu decidi")
    text = fix_false_starts(text)

    # 4. Remover pausas filled (hm, hmm, etc)
    text = remove_pause_fillers(text)

    # 5. Normalizar espaços
    text = normalize_whitespace(text)

    return text.strip()


def remove_fillers(text: str) -> str:
    """Remove fillers comuns da língua portuguesa."""
    filler_patterns = [
        r'\buh+\b',
        r'\bum+\b',
        r'\bah+\b',
        r'\bhm+\b',
        r'\bhmm+\b',
        r'\bé+\b',
        r'\b岗+\b',  # "né" com acento
        r'\bsabe+\b',
        r'\btipo+\b',
        r'\bquer dizer+\b',
        r'\bbom+\b',
        r'\bentão+\b',
        r'\bcerto+\b',
    ]
    for pattern in filler_patterns:
        text = re.sub(pattern, ' ', text, flags=re.IGNORECASE)
    return text


def remove_repetitions(text: str) -> str:
    """
    Remove repetições de palavras consecutivas.
    "o, o relatório" → "o relatório"
    """
    # Padrão: palavra repetida com vírgula ou espaço entre
    pattern = r'\b(\w+)[,\s]+\1\b'
    result = re.sub(pattern, r'\1', text, flags=re.IGNORECASE)
    # Repetir até não haver mais matches
    while result != text:
        text = result
        result = re.sub(pattern, r'\1', text, flags=re.IGNORECASE)
    return result


def fix_false_starts(text: str) -> str:
    """
    Processa falsos começos com travessão.
    "Eu ia—eu decidi" → "Eu decidi"
    """
    # Falso começo: [palavras]—[mesmas palavras]
    pattern = r'\b([A-Za-zÀ-ÖØ-öø-ÿ]+(?:\s+[A-Za-zÀ-ÖØ-öø-ÿ]+)*)\s*[—–-]\s*\1\b'
    return re.sub(pattern, r'\1', text, flags=re.IGNORECASE)


def remove_pause_fillers(text: str) -> str:
    """Remove marcadores de pausa filled."""
    # "..." ou "." repetidos
    text = re.sub(r'\.{3,}', ' ', text)
    # "hm hm" ou similar
    text = re.sub(r'\b(hm|hmm|ah|eh|oh)\s+\1\b', ' ', text, flags=re.IGNORECASE)
    return text


def normalize_whitespace(text: str) -> str:
    """Normaliza espaços múltiplos."""
    # Múltiplos espaços → single space
    text = re.sub(r'\s{2,}', ' ', text)
    # Espaços no início/fim
    return text.strip()


def count_entities(text: str) -> float:
    """
    Estima densidade de entidades no texto.
    Retorna número de entidades por token (aproximado).
    """
    words = text.split()
    # Entidades: palavras capitalizadas, datas, números, termos técnicos
    entities = re.findall(r'\b[A-Z][a-zÀ-ÖØ-öø-ÿ]+\b|\b\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,}\b|\b[R$€$]\s*\d+', text)
    if len(words) == 0:
        return 0.0
    return len(entities) / len(words)


if __name__ == '__main__':
    # Teste
    test = "tipo, eu ia—eu decidi fazer o, o relatório, uh, sabe? hm hm ah"
    print(f"Original: {test}")
    print(f"Limpo: {clean_transcript(test)}")