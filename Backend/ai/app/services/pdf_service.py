
import pymupdf


def extract_pdf_pages(file_path: str):

    pages = []

    try:
        with pymupdf.open(file_path) as doc:

            # Check for password-protected PDF
            if doc.needs_pass:
                raise ValueError(
                    "Password-protected PDFs are not supported"
                )

            if doc.page_count == 0:
                raise ValueError("PDF contains no pages")

            for page_number in range(doc.page_count):

                page = doc.load_page(page_number)

                text = page.get_text(
                    "text",
                    sort=True
                )

                pages.append({
                    "page_number": page_number + 1,
                    "text": text.strip()
                })

        return pages

    except ValueError:
        raise

    except Exception as error:
        raise ValueError(
            "Unable to read this PDF"
        ) from error
