from app.services.pdf_service import extract_pdf_pages
from app.services.chunking_service import chunk_pages
from app.services.embedding_service import generate_embeddings

pdf_path = "uploads/930139e91b024cfb9651f05932e490b5.pdf"

pages = extract_pdf_pages(pdf_path)
chunks = chunk_pages(pages)

# Test only the first two chunks initially
test_chunks = chunks[:2]

texts = [chunk["text"] for chunk in test_chunks]

embeddings = generate_embeddings(texts)

for chunk, embedding in zip(test_chunks, embeddings):
    print("\nPage:", chunk["page_number"])
    print("Chunk:", chunk["chunk_index"])
    print("Vector dimensions:", len(embedding))