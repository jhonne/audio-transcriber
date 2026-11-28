"""
Segmentação de transcrições longas para Map-Reduce.
Divide texto em chunks com overlap contextual para preservar continuidade.
"""

from typing import List, Tuple


CHUNK_SIZE = 24_000  # caracteres por chunk
OVERLAP = 2_000     # caracteres de overlap entre chunks


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = OVERLAP) -> List[Tuple[int, str]]:
    """
    Segmenta texto em chunks com overlap.

    Args:
        text: Texto completo a segmentar
        chunk_size: Tamanho máximo de cada chunk em caracteres
        overlap: Quantidade de caracteres sobrepostos entre chunks

    Returns:
        Lista de tuples (índice, texto_chunk)
    """
    if len(text) <= chunk_size:
        return [(0, text)]

    chunks = []
    start = 0
    chunk_index = 0

    while start < len(text):
        end = start + chunk_size

        # Se não é o último chunk, ajustar para não cortar palavras
        if end < len(text):
            # Tentar cortar em espaço ou pontuação
            cut_point = find_word_boundary(text, end)
            chunk_text = text[start:cut_point]
        else:
            chunk_text = text[start:]

        chunks.append((chunk_index, chunk_text))
        chunk_index += 1

        # Avançar com overlap
        start = start + chunk_size - overlap

    return chunks


def find_word_boundary(text: str, position: int) -> int:
    """
    Encontra limite de palavra mais próximo antes da posição.
    Evita cortar palavras no meio.
    """
    # Procurar espaço em branco a partir da posição
    for i in range(position, max(0, position - 500), -1):
        if text[i] in ' \t\n.,;:!?':
            return i

    # Se não encontrou, procurar qualquer limite de palavra
    for i in range(position, max(0, position - 200), -1):
        if text[i] in ' \t\n' or (i > 0 and text[i-1].isalnum() and not text[i].isalnum()):
            return i

    return position


def merge_chunks_summaries(summaries: List[str]) -> str:
    """
    Funde resumos parciais de chunks em síntese final.
    Utiliza sobreposição semântica simples.
    """
    if len(summaries) == 1:
        return summaries[0]

    # Concatenar resumos com separador
    combined = "\n\n---\n\n".join(summaries)

    # A síntese final será gerada pelo LLM com prompt de fusão
    return combined


if __name__ == '__main__':
    # Teste
    test = "A" * 50000  # texto de 50k chars
    chunks = chunk_text(test)
    print(f"Total chunks: {len(chunks)}")
    for i, (idx, chunk) in enumerate(chunks):
        print(f"Chunk {i}: {len(chunk)} chars")