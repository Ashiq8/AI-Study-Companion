import fitz


class PDFLoader:

    def __init__(self, pdf_path):
        self.pdf_path = pdf_path

    def extract_text(self):

        document = fitz.open(self.pdf_path)

        full_text = ""

        for page in document:
            full_text += page.get_text()

        document.close()

        return full_text