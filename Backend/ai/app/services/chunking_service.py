import tiktoken

# Load the tokenizer
encoding = tiktoken.get_encoding("cl100k_base")


def chunk_pages(pages, chunk_size=500, overlap=75):

    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size")

    chunks = []

    step_size = chunk_size - overlap

    for page in pages:

        page_number = page["page_number"]
        text = page["text"]

        if not text.strip():
            continue

        # Convert text into tokens
        tokens = encoding.encode(text)

        chunk_index = 1

        # Split tokens into chunks
        for start in range(0, len(tokens), step_size):

            end = start + chunk_size

            chunk_tokens = tokens[start:end]

            # Convert tokens back into readable text
            chunk_text = encoding.decode(chunk_tokens)

            chunks.append({
                "page_number": page_number,
                "chunk_index": chunk_index,
                "text": chunk_text,
                "token_count": len(chunk_tokens)
            })

            chunk_index += 1

            if end >= len(tokens):
                break

    return chunks