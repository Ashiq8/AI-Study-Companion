import re


class TextCleaner:

    def clean(self, text: str):

        # Replace tabs with spaces
        text = text.replace("\t", " ")

        # Replace multiple spaces with one space
        text = re.sub(r" +", " ", text)

        # Replace multiple blank lines with a single blank line
        text = re.sub(r"\n\s*\n+", "\n\n", text)

        # Remove leading and trailing spaces
        text = text.strip()

        return text